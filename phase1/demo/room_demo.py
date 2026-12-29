#!/usr/bin/env python3
"""Room + motion demo (new site): a web page that turns green with "MOTION DETECTED"
and names the room the motion is in. Made for a blind test: start it, walk into
one room after a delay, and see whether the page names it.

Needs the RX running firmware 0.3.x (three TXs, serial_format=3; D-023 to D-026),
console at 1.5 Mbaud. Each TX stands beside a room's door (D-024): TX1 = Room C,
TX2 = Room B, TX3 = Room A; the RX is in the entrance. Doors closed (D-024).

How it names a place (details: docs/demo_room.md):
  * every TX link gets a motion score (the Phase 0 variation metric on a 1 s
    window) and its own threshold from a still calibration at the start;
  * "nearest door" (until rooms are taught): the room of the link that is
    furthest above its own threshold; all three links up and similar means
    "Hallway / entrance";
  * "taught" (after Teach rooms): walk about 15 s in each place once; the pattern
    of scores across the three links is compared with the taught patterns and the
    closest place is named. Teaching is kept in phase1/demo/rooms.json.
Only motion is seen: someone keeping still fades out, and the page then shows
where motion was last seen.

Every run records the raw serial stream to phase1/data/<time>_room_test.csi.txt
(each line prefixed with the Mac's receive time; '#' lines mark events and log
messages) and a JSON sidecar next to it (firmware banner, git commit, door state,
calibration, taught places, every event and note), so a blind test can be
re-analysed later even if the live rule got it wrong. No internet is needed.

    ~/.venvs/csi-wifi/bin/python phase1/demo/room_demo.py           # http://localhost:8791
    ~/.venvs/csi-wifi/bin/python phase1/demo/room_demo.py --lan     # also from a phone on this Wi-Fi

Self-contained: pyserial, numpy and the Python standard library (web server).
"""
from __future__ import annotations

import argparse
import base64
import binascii
import glob
import json
import math
import os
import socket
import subprocess
import threading
import time
from collections import Counter, deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import serial

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PLACES_FILE = HERE / "rooms.json"
LOG_DIR = HERE.parent / "logs"
DATA_DIR = HERE.parent / "data"
BAUD = 1_500_000           # RX console speed (docs/DECISIONS.md D-009)
MIN_PER_LINK = 10          # packets a link needs in the window to get a score (50 Hz x 1 s = ~48; moving
                           # people cause loss bursts, down to ~17/s seen on 2026-12-19, so keep this low)
CALIB_SPREAD = 3.0         # warn if a link's still 95th percentile is over 3 x its median: someone moved
OFF_FACTOR = 0.7           # a link counts as quiet again below 0.7 x its threshold (hysteresis)
HOLD_S = 0.8               # motion ends after this long with every link quiet
SIMILAR = 0.6              # "Hallway / entrance": every link above threshold and within 60 % of the top one
VOTES = 20                 # place smoothing: majority over the last 2 s of estimates (10 per second)
SWITCH_SHARE = 0.6         # the shown place changes only when a new place holds 60 % of those votes
HALL = "Hallway / entrance"
DEFAULT_ROOMS = "1=Room C,2=Room B,3=Room A"  # D-024: the TX beside each room's door
DEFAULT_BOARDS = "1=orange,2=white,3=yellow"  # environment.md: colour label of each TX board
TEACH_ORDER = ["Room A", "Room B", "Room C", "Hallway"]

# CSI line fields (firmware/README.md). serial_format 3 puts tx_id first: CSI,tx_id,seq,...
CSI_KEYS = ("seq", "rx_us", "rssi", "noise_floor", "rate", "sig_mode", "mcs", "cwb", "stbc",
            "channel", "secondary_channel", "rx_state", "first_word_invalid", "len")
# The 51 usable LLTF subcarriers: -26..-1 and +2..+26 (k = +1 is garbage on this hardware, D-017).
LLTF_K = [k for k in range(-26, 27) if k not in (0, 1)]
LLTF_IDX = np.array([k if k >= 0 else 64 + k for k in LLTF_K])  # entries are stored as k = 0..31, -32..-1
COMPACT_USABLE = np.r_[0:26, 27:52]  # compact lines: LLTF k=-26..-1 (0-25), k=+1 (26, dropped), +2..+26


# ---------------------------------------------------------------- parsing

def check_crc(line: str) -> tuple[str, bool]:
    """Strip the "*XXXX" CRC-16 suffix. Returns (text, checksum_ok)."""
    body, sep, crc = line.rpartition("*")
    try:
        ok = bool(sep) and len(crc) == 4 and \
            int(crc, 16) == binascii.crc_hqx(body.encode("ascii", "replace"), 0xFFFF)
    except ValueError:
        ok = False
    return body, ok


def parse_csi(text: str) -> tuple[int, np.ndarray] | None:
    """A CSI line (checksum removed) -> (tx_id, |H| on the 51 usable LLTF subcarriers), or None."""
    parts = text.split(",")
    if parts[0] == "C":  # serial_format 4 (firmware 0.4.0): C,tx,seq,rx_us,rssi,nf,flags,b64 of 216 bytes
        if len(parts) != 8:
            return None
        try:
            tx = int(parts[1])
            raw = base64.b64decode(parts[7], validate=True)
        except (ValueError, binascii.Error):
            return None
        if len(raw) != 216:
            return None
        iq = np.frombuffer(raw[:104], dtype=np.int8).astype(np.float32).reshape(52, 2)  # LLTF k=-26..-1, +1..+26
        return tx, np.abs(iq[COMPACT_USABLE, 1] + 1j * iq[COMPACT_USABLE, 0])
    if len(parts) == len(CSI_KEYS) + 3:    # serial_format 3: CSI,tx_id,seq,...
        keys = ("tx_id",) + CSI_KEYS
    elif len(parts) == len(CSI_KEYS) + 2:  # serial_format 2: one TX, no rooms to tell apart
        keys = CSI_KEYS
    else:
        return None
    try:
        rec = dict(zip(keys, (int(x) for x in parts[1:-1])))
        raw = base64.b64decode(parts[-1], validate=True)
    except (ValueError, binascii.Error):
        return None
    if len(raw) != rec["len"] or rec["len"] < 128:
        return None
    iq = np.frombuffer(raw[:128], dtype=np.int8).astype(np.float32).reshape(64, 2)
    return rec.get("tx_id", 1), np.abs(iq[LLTF_IDX, 1] + 1j * iq[LLTF_IDX, 0])  # entries are (imag, real)


def parse_rooms(spec: str) -> dict[int, str]:
    """ "1=Room C,2=Room B,3=Room A" -> {1: "Room C", 2: "Room B", 3: "Room A"} """
    rooms = {}
    for item in spec.split(","):
        tx, _, name = item.partition("=")
        rooms[int(tx)] = name.strip()
    return rooms


def pattern(scores: dict[int, float]) -> dict[int, float]:
    """Shape of the scores across links: log score minus the mean log score. It ignores how
    hard someone moves (scales every link) and keeps which links move most."""
    logs = {tx: math.log(max(s, 1e-4)) for tx, s in scores.items()}
    mean = sum(logs.values()) / len(logs)
    return {tx: v - mean for tx, v in logs.items()}


# ---------------------------------------------------------------- run log and taught places

class RunLog:
    """Prints to the console, appends to phase1/logs/room_demo_<date>_<time>.log, and marks the raw file."""

    def __init__(self, log_dir: Path, stamp: str, recorder: "Recorder | None" = None):
        log_dir.mkdir(parents=True, exist_ok=True)
        self.path = log_dir / f"room_demo_{stamp}.log"
        self.file = open(self.path, "a", buffering=1, encoding="utf-8")
        self.lock = threading.Lock()
        self.recorder = recorder

    def __call__(self, msg: str) -> None:
        line = f"{datetime.now():%H:%M:%S}  {msg}"
        with self.lock:
            print(line, flush=True)
            self.file.write(line + "\n")
        if self.recorder:
            self.recorder.mark("LOG", msg)


class Recorder:
    """Raw serial lines to <stamp>_room_test.csi.txt: '<unix time> <line as received>'.
    Lines starting with '#' are marks: '# <unix time> <KIND> <text>'."""

    def __init__(self, data_dir: Path, stamp: str):
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / f"{stamp}_room_test.csi.txt"
        self.sidecar = self.path.with_name(f"{stamp}_room_test.json")
        self.file = open(self.path, "a", encoding="ascii", errors="replace")
        self.lock = threading.Lock()
        self.lines = 0
        self.file.write(f"# {time.time():.3f} START room_demo raw serial stream; format: '<unix time> <line>', "
                        "lines as received from the RX (checksum included)\n")

    def line(self, t: float, text: str) -> None:
        with self.lock:
            self.file.write(f"{t:.3f} {text}\n")
            self.lines += 1

    def mark(self, kind: str, text: str) -> None:
        with self.lock:
            self.file.write(f"# {time.time():.3f} {kind} {text}\n")

    def flush(self) -> None:
        with self.lock:
            self.file.flush()


def git_state() -> dict:
    """Commit hash and whether the working tree had changes (D-019), or None outside git."""
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                                text=True, timeout=5).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True,
                               text=True, timeout=5).stdout.strip()
        return {"commit": commit or None, "dirty": bool(dirty)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}


def load_places(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))["places"]
    except (OSError, ValueError, KeyError):
        return {}


def save_places(path: Path, places: dict) -> None:
    data = {"description": "Room demo: places taught on the new site. 'pattern' is the mean of "
                           "(log link score - mean log score) per TX while walking there (docs/demo_room.md).",
            "places": places}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------- detector

class Detector:
    """Per-link motion scores, per-link thresholds, motion state with hysteresis, and the place."""

    def __init__(self, rooms: dict[int, str], args, places: dict, places_file: Path | None,
                 boards: dict[int, str] | None = None):
        self.lock = threading.Lock()
        self.rooms = rooms
        self.boards = boards or {}
        self.last_line = -1e9      # monotonic time of the last line of any kind from the RX
        self.all_events: list[dict] = []
        self.calibration: dict = {}
        self.calib_warning = ""
        self.tests: list[str] = []
        self.window_s, self.k, self.floor = args.window, args.k, args.floor
        self.calib_s, self.teach_s, self.delay_s, self.test_delay_s = (
            args.calib, args.teach_seconds, args.delay, args.test_delay)
        self.places, self.places_file = places, places_file
        self.board: dict[str, str] = {}
        self.windows: dict[int, deque] = {}
        self.arrivals: dict[int, deque] = {}
        self.link_last: dict[int, float] = {}
        self.scores: dict[int, float] = {}
        self.thr: dict[int, float] = {}
        self.still: dict[int, float] = {}
        self.z: dict[int, float] = {}
        self.bad_lines = 0
        # modes: calib_wait -> calibrating -> running; teach_wait -> teach_rec -> (next place | running)
        self.mode, self.phase_end = "calib_wait", time.monotonic() + 3.0
        self.calib_scores: dict[int, list[float]] = {}
        self.teach_queue: list[str] = []
        self.teach_place: str | None = None
        self.teach_frames: list[tuple[dict[int, float], float]] = []
        self.motion, self.last_active = False, 0.0
        self.votes: deque[str] = deque(maxlen=VOTES)
        self.place: str | None = None
        self.episode: dict | None = None
        self.last_seen: dict | None = None
        self.events: deque[dict] = deque(maxlen=40)
        self.test_at: float | None = None
        self.test_since: str | None = None
        self.teach_after_calibration = args.teach

    # ---- input (serial thread)

    def add_packet(self, tx: int, amp_norm: np.ndarray) -> None:
        now = time.monotonic()
        with self.lock:
            w = self.windows.setdefault(tx, deque())
            w.append((now, amp_norm))
            while now - w[0][0] > self.window_s:
                w.popleft()
            self.arrivals.setdefault(tx, deque()).append(now)
            self.link_last[tx] = now

    def add_bad_line(self) -> None:
        with self.lock:
            self.bad_lines += 1

    def saw_line(self) -> None:
        with self.lock:
            self.last_line = time.monotonic()

    def add_note(self, text: str) -> str:
        text = " ".join(text.split())[:300]
        with self.lock:
            entry = {"time": datetime.now().strftime("%H:%M:%S"), "kind": "note", "text": text}
            self.events.appendleft(entry)
            self.all_events.append(entry)
        return f"NOTE: {text}"

    def describe(self, tx: int) -> str:
        """'TX3 (yellow, Room A)'."""
        bits = [b for b in (self.boards.get(tx), self.rooms.get(tx)) if b]
        return f"TX{tx}" + (f" ({', '.join(bits)})" if bits else "")

    # ---- requests (web page)

    def request_calibration(self) -> str:
        with self.lock:
            self._end_episode(time.monotonic())
            self.mode, self.phase_end = "calib_wait", time.monotonic() + self.delay_s
            self.motion, self.teach_queue, self.teach_place = False, [], None
        return f"recalibrating in {self.delay_s:g} s: then everyone keep still for {self.calib_s:g} s"

    def request_teach(self, places: list[str]) -> str:
        with self.lock:
            if not self.thr:
                return "calibrate first"
            self._end_episode(time.monotonic())
            self.teach_queue = list(places[1:])
            self.teach_place = places[0]
            self.mode, self.phase_end = "teach_wait", time.monotonic() + self.delay_s
        return f"teaching {', '.join(places)}: go to {places[0]} ({self.delay_s:g} s)"

    def request_test(self) -> str:
        with self.lock:
            self.test_at, self.test_since = time.monotonic() + self.test_delay_s, None
        return f"blind test: starts in {self.test_delay_s:g} s, go into a room"

    def forget_teaching(self) -> str:
        with self.lock:
            self.places = {}
            if self.places_file:
                save_places(self.places_file, self.places)
        return "taught places forgotten: back to nearest door"

    def clear_events(self) -> str:
        with self.lock:
            self.events.clear()
            self.last_seen = None
        return "event list cleared (the full list stays in the sidecar file)"

    # ---- the 10 Hz update (detector thread)

    def update(self) -> list[str]:
        """Recompute scores and states. Returns messages for the run log."""
        msgs: list[str] = []
        with self.lock:
            now = time.monotonic()
            self._scores(now)
            if self.mode == "calib_wait" and now >= self.phase_end:
                self.mode, self.phase_end, self.calib_scores = "calibrating", now + self.calib_s, {}
                msgs.append(f"calibrating {self.calib_s:g} s: everyone keep still")
            if self.mode == "calibrating":
                msgs += self._calibrate(now)
            if self.mode == "teach_wait" and now >= self.phase_end:
                self.mode, self.phase_end, self.teach_frames = "teach_rec", now + self.teach_s, []
                msgs.append(f"teaching {self.teach_place}: walk around there for {self.teach_s:g} s")
            if self.test_at is not None and now >= self.test_at:
                self.test_at, self.test_since = None, datetime.now().strftime("%H:%M:%S")
                msgs += self._end_episode(now)
                self.motion = False  # a motion still going on restarts as a test episode
                entry = {"time": self.test_since, "kind": "test", "text": "blind test started"}
                self.events.appendleft(entry)
                self.all_events.append(entry)
                self.tests.append(self.test_since)
                msgs.append("BLIND TEST started: motion episodes from now on are test decisions")
            msgs += self._motion(now)
            if self.mode == "teach_rec":
                if self.z and len(self.z) == len(self.thr) >= 2:
                    self.teach_frames.append((dict(self.scores), max(self.z.values())))
                if now >= self.phase_end:
                    msgs += self._finish_teach(now)
        return msgs

    def _scores(self, now: float) -> None:
        self.scores = {}
        for tx, w in self.windows.items():
            while w and now - w[0][0] > self.window_s:
                w.popleft()
            if now - self.link_last.get(tx, -1e9) < 1.5 and len(w) >= MIN_PER_LINK:
                amps = np.array([v for _, v in w])
                self.scores[tx] = float(np.median(amps.std(axis=0) / amps.mean(axis=0)))
        self.z = {tx: s / self.thr[tx] for tx, s in self.scores.items() if tx in self.thr}

    def _calibrate(self, now: float) -> list[str]:
        if not self.scores:  # no data yet (RX booting): start counting once it flows
            self.phase_end, self.calib_scores = now + self.calib_s, {}
            return []
        for tx, s in self.scores.items():
            self.calib_scores.setdefault(tx, []).append(s)
        if now < self.phase_end:
            return []
        good = {tx: v for tx, v in self.calib_scores.items() if len(v) >= 5 * self.calib_s}
        if not good:
            self.phase_end, self.calib_scores = now + self.calib_s, {}
            return ["calibration: too little data, starting again"]
        self.thr = {tx: max(self.k * float(np.percentile(v, 95)), self.floor) for tx, v in good.items()}
        self.still = {tx: float(np.median(v)) for tx, v in good.items()}
        self.calibration = {"time": datetime.now().isoformat(timespec="seconds"), "k": self.k, "floor": self.floor,
                            "links": {str(tx): {"still_median": round(self.still[tx], 4),
                                                "p95": round(float(np.percentile(good[tx], 95)), 4),
                                                "threshold": round(self.thr[tx], 4), "scores": len(good[tx])}
                                      for tx in sorted(good)}}
        self.mode, self.motion = "running", False
        moved = [tx for tx in sorted(good) if float(np.percentile(good[tx], 95)) > CALIB_SPREAD * max(self.still[tx], 1e-6)]
        self.calib_warning = ("Movement during calibration on " + ", ".join(self.describe(t) for t in moved)
                              + ": press Recalibrate and keep still") if moved else ""
        self.calibration["movement_warning"] = self.calib_warning or None
        msgs = ["calibrated: " + "; ".join(
            f"TX{tx} ({self.rooms.get(tx, '?')}) still median {self.still[tx]:.3f}, "
            f"95th pct {float(np.percentile(good[tx], 95)):.3f} -> threshold {self.thr[tx]:.3f}"
            for tx in sorted(good))]
        if self.calib_warning:
            msgs.append("warning: " + self.calib_warning + " (thresholds came out high, so motion is harder to detect)")
        missing = sorted(set(self.rooms) - set(good))
        if missing:
            msgs.append("warning: no data from " + ", ".join(f"TX{t}" for t in missing)
                        + " during calibration: those links are ignored until you recalibrate")
        if self.teach_after_calibration:
            self.teach_after_calibration = False
            self.teach_queue, self.teach_place = TEACH_ORDER[1:], TEACH_ORDER[0]
            self.mode, self.phase_end = "teach_wait", now + self.delay_s
            msgs.append(f"teaching {', '.join(TEACH_ORDER)}: go to {TEACH_ORDER[0]} ({self.delay_s:g} s)")
        return msgs

    def _estimate(self) -> tuple[str, str]:
        """(place, method) for the current scores."""
        if len(self.places) >= 2 and len(self.scores) >= 2:
            p = pattern(self.scores)
            best = []
            for name, info in self.places.items():
                c = {int(tx): v for tx, v in info["pattern"].items()}
                if set(c) == set(p):
                    best.append((math.dist([p[t] for t in sorted(c)], [c[t] for t in sorted(c)]), name))
            if best:
                return min(best)[1], "taught"
        z = self.z
        top = max(z, key=z.get)
        if len(z) >= 3 and min(z.values()) >= 1.0 and min(z.values()) >= SIMILAR * z[top]:
            return HALL, "nearest door"
        return self.rooms.get(top, f"TX{top}"), "nearest door"

    def _motion(self, now: float) -> list[str]:
        msgs: list[str] = []
        active_mode = self.mode in ("running", "teach_wait", "teach_rec")
        if not active_mode or not self.z:
            if self.motion:
                self.motion = False
                msgs += self._end_episode(now)
            return msgs
        zmax = max(self.z.values())
        if zmax >= OFF_FACTOR:
            self.last_active = now
        if not self.motion and zmax > 1.0:
            self.motion, self.place = True, None
            self.votes.clear()
            if self.mode == "running":
                self.episode = {"t0": now, "start": datetime.now(), "votes": Counter(), "path": [],
                                "peak": zmax, "test": self.test_since is not None}
        elif self.motion and now - self.last_active > HOLD_S:
            self.motion = False
            return self._end_episode(now)
        if not self.motion:
            return msgs
        est, _ = self._estimate()
        self.votes.append(est)
        name, n = Counter(self.votes).most_common(1)[0]
        if self.place is None or (name != self.place and n / len(self.votes) >= SWITCH_SHARE):
            self.place = name
            if self.episode is not None and (not self.episode["path"] or self.episode["path"][-1] != name):
                self.episode["path"].append(name)
        if self.episode is not None:
            self.episode["votes"][est] += 1
            self.episode["peak"] = max(self.episode["peak"], zmax)
        return msgs

    def _end_episode(self, now: float) -> list[str]:
        ep, self.episode = self.episode, None
        if ep is None:
            return []
        duration = now - ep["t0"]
        total = sum(ep["votes"].values())
        if total == 0:
            return []
        final = ep["path"][-1] if ep["path"] else "?"
        major, n = ep["votes"].most_common(1)[0]
        path = " > ".join(ep["path"])
        stamp = ep["start"].strftime("%H:%M:%S")
        self.last_seen = {"place": final, "time": datetime.now().strftime("%H:%M:%S")}
        entry = {"time": stamp, "kind": "test" if ep["test"] else "motion", "place": final, "path": path,
                 "duration": round(duration, 1), "most_votes": major, "share": round(n / total, 2),
                 "peak": round(ep["peak"], 2), "method": "taught" if len(self.places) >= 2 else "nearest door"}
        self.events.appendleft(entry)
        self.all_events.append(entry)
        return [f"{'TEST ' if ep['test'] else ''}motion from {stamp}, {duration:.1f} s: last seen in {final}"
                f" (path {path}; most votes {major}, {100 * n / total:.0f} %), peak {ep['peak']:.2f} x threshold"]

    def _finish_teach(self, now: float) -> list[str]:
        place, frames = self.teach_place, self.teach_frames
        above = [s for s, zmax in frames if zmax >= 1.0]
        use = above if len(above) >= 20 else [s for s, _ in frames]
        msgs = []
        if len(use) < 30:
            msgs.append(f"teaching {place} failed: only {len(use)} usable frames with every link present")
        else:
            pats = [pattern(s) for s in use]
            txs = sorted(pats[0])
            centroid = {tx: float(np.mean([p[tx] for p in pats])) for tx in txs}
            spread = float(np.mean([math.dist([p[t] for t in txs], [centroid[t] for t in txs]) for p in pats]))
            self.places[place] = {
                "pattern": {str(tx): round(v, 4) for tx, v in centroid.items()},
                "frames": len(use), "frames_total": len(frames), "frames_above_threshold": len(above),
                "spread": round(spread, 3), "taught_at": datetime.now().isoformat(timespec="seconds"),
                "rx_board_mac": self.board.get("board_mac"), "rx_fw": self.board.get("ver"),
                "channel": self.board.get("channel"),
            }
            if self.places_file:
                save_places(self.places_file, self.places)
            msgs.append(f"taught {place}: {len(use)} frames ({len(above)} of {len(frames)} above threshold), "
                        "pattern " + ", ".join(f"TX{t} {centroid[t]:+.2f}" for t in txs) + f", spread {spread:.2f}")
            if len(above) < 20:
                msgs.append(f"warning: little motion seen while teaching {place} ({len(above)} of {len(frames)} "
                            "frames above threshold): that place may be hard to see from the boards")
        if self.teach_queue:
            self.teach_place = self.teach_queue.pop(0)
            self.mode, self.phase_end = "teach_wait", now + self.delay_s
            msgs.append(f"next: go to {self.teach_place} ({self.delay_s:g} s)")
        else:
            self.mode, self.teach_place = "running", None
            msgs.append("teaching done: places " + ", ".join(sorted(self.places)))
        return msgs

    # ---- state for the page and the console

    def snapshot(self) -> dict:
        with self.lock:
            now = time.monotonic()
            for q in self.arrivals.values():
                while q and now - q[0] > 2.0:
                    q.popleft()
            fresh = bool(self.scores)
            mode = self.mode if (fresh or self.mode in ("calib_wait", "teach_wait")) else "nodata"
            if self.mode == "calibrating" and not fresh:
                mode = "nodata"
            countdown = max(0.0, self.phase_end - now) if self.mode != "running" else 0.0
            txs = sorted(set(self.rooms) | set(self.windows))
            links = [{"tx": tx, "room": self.rooms.get(tx, f"TX{tx}"),
                      "score": round(self.scores[tx], 3) if tx in self.scores else None,
                      "thr": round(self.thr[tx], 3) if tx in self.thr else None,
                      "z": round(self.z[tx], 2) if tx in self.z else None,
                      "rate": round(len(self.arrivals.get(tx, ())) / 2.0, 1)} for tx in txs]
            taught = len(self.places) >= 2
            rx_alive = now - self.last_line < 3.0
            missing = [self.describe(tx) for tx in sorted(self.rooms) if tx not in self.scores]
            uncalibrated = [self.describe(tx) for tx in sorted(self.scores) if self.thr and tx not in self.thr]
            return {
                "rx_alive": rx_alive, "missing": missing, "uncalibrated": uncalibrated,
                "calib_warning": self.calib_warning if self.mode == "running" else "",
                "mode": mode, "countdown": round(countdown, 1), "teach_place": self.teach_place,
                "motion": mode in ("running", "teach_wait", "teach_rec") and self.motion,
                "place": self.place if self.motion else None,
                "method": "taught" if taught else "nearest door",
                "taught": sorted(self.places), "last_seen": self.last_seen,
                "links": links, "events": list(self.events)[:15], "bad_lines": self.bad_lines,
                "test": {"countdown": round(max(0.0, self.test_at - now), 1) if self.test_at else None,
                         "since": self.test_since},
                "rooms": {str(tx): name for tx, name in self.rooms.items()},
            }

    def sidecar(self) -> dict:
        with self.lock:
            return {"board_banner": dict(self.board), "calibration": self.calibration,
                    "method": "taught" if len(self.places) >= 2 else "nearest door",
                    "taught_places": self.places, "tests": list(self.tests), "events": list(self.all_events)}


# ---------------------------------------------------------------- serial input

def find_ports() -> list[str]:
    return sorted(glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.wchusbserial*"))


def serial_reader(port_arg: str | None, det: Detector, log: RunLog, reset: bool, rec: Recorder | None) -> None:
    """Read CSI lines forever: wait for the RX, reconnect if it goes away."""
    first, waiting = True, ""
    while True:
        ports = [port_arg] if port_arg else find_ports()
        if len(ports) != 1 or not os.path.exists(ports[0]):
            msg = ("waiting for the RX to be plugged in" if not ports or not os.path.exists(ports[0])
                   else f"several USB serial ports {ports}: restart with --port")
            if msg != waiting:
                log(msg)
                waiting = msg
            time.sleep(2)
            continue
        waiting, port = "", ports[0]
        try:
            ser = serial.Serial()
            ser.port, ser.baudrate, ser.timeout = port, BAUD, 0.2
            ser.dtr = ser.rts = False  # don't hold the board in reset
            ser.open()
            if reset and first:  # reboot once so the boot banner (board, firmware, channel) gets logged
                ser.rts = True
                time.sleep(0.1)
                ser.rts = False
                log("RX rebooted to log its boot banner; CSI starts in ~4 s")
            first = False
            log(f"serial: reading {port} at {BAUD} baud")
            pending = b""
            while True:
                chunk = ser.read(max(1, ser.in_waiting))
                if not chunk:
                    continue
                *lines, pending = (pending + chunk).split(b"\n")
                t = time.time()
                for raw in lines:
                    line = raw.decode("ascii", errors="replace").strip()
                    if not line:
                        continue
                    if rec:
                        rec.line(t, line)
                    det.saw_line()
                    if line.startswith(("CSI,", "C,")):
                        text, ok = check_crc(line)
                        parsed = parse_csi(text) if ok else None
                        if parsed is None or parsed[1].mean() <= 0:
                            det.add_bad_line()
                            continue
                        tx, amp = parsed
                        det.add_packet(tx, amp / amp.mean())  # per-packet normalisation removes AGC changes
                    elif line.startswith("INFO,fw="):
                        text, ok = check_crc(line)
                        if ok:
                            info = dict(p.split("=", 1) for p in text.split(",")[1:] if "=" in p)
                            with det.lock:
                                det.board.update(info)
                            log(f"RX boot banner: {text}")
                            if info.get("serial_format") not in ("3", None) or info.get("n_tx") is None:
                                log("warning: this RX firmware has one TX link only; rooms can't be told apart")
        except (serial.SerialException, OSError) as e:
            log(f"serial: {e}; retrying in 2 s")
            time.sleep(2)


def detector_loop(det: Detector, log: RunLog, write_sidecar) -> None:
    last_print, last_side, was_motion = 0.0, 0.0, False
    while True:
        msgs = det.update()
        for msg in msgs:
            log(msg)
        if msgs or time.monotonic() - last_side > 10:
            write_sidecar()
            last_side = time.monotonic()
        s = det.snapshot()
        now = time.monotonic()
        if s["motion"] and not was_motion and s["mode"] == "running":
            log(f"MOTION START{' (test)' if s['test']['since'] else ''}")
        was_motion = s["motion"]
        if now - last_print >= 1.0:
            links = "  ".join(
                f"TX{l['tx']} {('%.3f' % l['score']) if l['score'] is not None else '  -  '}"
                f"/{('%.3f' % l['thr']) if l['thr'] is not None else '  -  '} {l['rate']:4.1f}/s" for l in s["links"])
            place = s["place"] or "-"
            log(f"{s['mode']:<11} motion {'YES' if s['motion'] else 'no '}  place {place:<18}  [{links}]"
                f"  bad lines {s['bad_lines']}")
            last_print = now
        time.sleep(0.1)


# ---------------------------------------------------------------- web page

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSI Room + Motion</title>
<style>
  :root { color-scheme: dark; --hi: #00e05a; }
  html, body { margin: 0; height: 100%; }
  body { background: #000; color: #9a9a9a; overflow: hidden;
         font: 14px/1.4 -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif;
         transition: background-color 120ms linear; }
  body.motion { background: var(--hi); color: #003d18; }
  #layout { display: flex; flex-direction: column; height: 100vh; box-sizing: border-box; padding: 2vh 16px 10px; }
  #top { flex: none; text-align: center; }
  #word { font-size: clamp(24px, 5vw, 72px); font-weight: 800; color: #001a09; visibility: hidden; line-height: 1.1; }
  body.motion #word { visibility: visible; }
  #place { font-size: clamp(36px, 9vw, 130px); font-weight: 800; letter-spacing: -0.01em; color: #e8e8e8;
           line-height: 1.05; }
  body.motion #place { color: #001a09; }
  #sub { font-size: clamp(14px, 1.8vw, 20px); min-height: 1.4em; }
  #notice { font-size: clamp(16px, 2.4vw, 26px); color: #fff; min-height: 1.3em; }
  body.motion #notice { color: #001a09; }
  #middle { flex: 1 1 auto; min-height: 0; display: flex; gap: 20px; justify-content: center; padding: 8px 0; }
  #plan { flex: 1 1 auto; max-width: 560px; height: 100%; min-height: 0; }
  #plan rect.space { fill: #111; stroke: #555; stroke-width: 1.5; }
  #plan rect.space.seen { fill: #0d3a1f; }
  #plan rect.space.now { fill: var(--hi); }
  body.motion #plan rect.space { fill: #0b9e43; stroke: #003d18; }
  body.motion #plan rect.space.now { fill: #001a09; }
  #plan text { fill: #888; font-size: 11px; }
  body.motion #plan text { fill: #003d18; }
  body.motion #plan rect.space.now + text { fill: var(--hi); }
  #plan circle { fill: #ffd400; stroke: #000; }
  #plan text.board { fill: #ccc; font-size: 9px; }
  #events { flex: 0 0 250px; overflow: hidden; font-size: 12px; font-variant-numeric: tabular-nums; }
  #events h3 { margin: 0 0 4px; font-size: 12px; font-weight: 600; }
  #events div.test { color: #fff; }
  body.motion #events div.test { color: #001a09; font-weight: 700; }
  @media (max-width: 760px) { #middle { flex-direction: column; } #events { flex: none; max-height: 28vh; } }
  #status { flex: none; font-size: 12px; font-variant-numeric: tabular-nums; margin-bottom: 6px; }
  #controls { flex: none; display: flex; gap: 8px; flex-wrap: wrap; }
  button, input { background: transparent; color: inherit; border: 1px solid currentColor; border-radius: 6px;
                  padding: 4px 10px; font: inherit; font-size: 12px; }
  button { cursor: pointer; opacity: .85; }
</style>
</head>
<body>
<div id="layout">
<div id="top"><div id="word">MOTION DETECTED</div><div id="place">Starting</div>
  <div id="sub">Connecting…</div><div id="notice"></div></div>
<div id="middle">
<svg id="plan" viewBox="0 0 300 250" aria-label="floor plan">
  <rect class="space" id="sp-Room C" x="10" y="10" width="110" height="100"/><text x="65" y="60" text-anchor="middle">Room C</text>
  <rect class="space" id="sp-Room B" x="10" y="110" width="110" height="90"/><text x="65" y="158" text-anchor="middle">Room B</text>
  <rect class="space" id="sp-Hallway" x="120" y="80" width="60" height="120"/><text x="150" y="140" text-anchor="middle">Hallway</text>
  <rect class="space" id="sp-Room A" x="180" y="80" width="110" height="120"/><text x="235" y="140" text-anchor="middle">Room A</text>
  <rect class="space" id="sp-Entrance" x="10" y="200" width="170" height="40"/><text x="80" y="224" text-anchor="middle">Entrance</text>
  <circle cx="126" cy="96" r="4"/><text class="board" x="132" y="99">TX1</text>
  <circle cx="126" cy="186" r="4"/><text class="board" x="132" y="189">TX2</text>
  <circle cx="174" cy="186" r="4"/><text class="board" x="184" y="189">TX3</text>
  <circle cx="166" cy="208" r="4"/><text class="board" x="140" y="220">RX</text>
</svg>
<div id="events"><h3>Events</h3><div id="ev"></div></div>
</div>
<div id="status"></div>
<div id="controls">
  <button id="b-test" type="button">Start blind test</button>
  <button id="b-teach" type="button">Teach rooms</button>
  <button id="b-cal" type="button">Recalibrate</button>
  <button id="b-clear" type="button">Clear list</button>
  <button id="b-forget" type="button">Forget teaching</button>
  <input id="note" type="text" placeholder="note, e.g. 'went to Room B, door closed'" size="34">
  <button id="b-note" type="button">Add note</button>
</div>
</div>
<script>
const $ = id => document.getElementById(id);
const body = document.body;
const SPACES = ['Room A', 'Room B', 'Room C', 'Hallway', 'Entrance'];
const fmt = v => (v === null || v === undefined) ? '–' : v.toFixed(2);

function spacesOf(place) {
  if (!place) return [];
  if (place.startsWith('Hallway / entrance')) return ['Hallway', 'Entrance'];
  return SPACES.filter(s => place === s);
}

function show(s) {
  body.classList.toggle('motion', s.motion);
  const now = spacesOf(s.place), seen = s.last_seen ? spacesOf(s.last_seen.place) : [];
  for (const sp of SPACES) {
    const el = document.getElementById('sp-' + sp);
    el.classList.toggle('now', now.includes(sp));
    el.classList.toggle('seen', !s.motion && seen.includes(sp));
  }
  let place = '', sub = '', notice = '';
  if (!s.rx_alive) { place = 'No data'; sub = 'No data from the RX: is the pink board plugged into the Mac?'; }
  else if (s.mode === 'nodata') { place = 'No data'; sub = 'No CSI from ' + s.missing.join(', ') + '. Are their cells connected?'; }
  else if (s.mode === 'calib_wait') { notice = `Calibration in ${Math.ceil(s.countdown)} s: then everyone keep still`; }
  else if (s.mode === 'calibrating') { notice = `Calibrating: everyone keep still (${Math.ceil(s.countdown)} s)`; }
  else if (s.mode === 'teach_wait') { notice = `Go to ${s.teach_place} (${Math.ceil(s.countdown)} s)`; }
  else if (s.mode === 'teach_rec') { notice = `Walk around in ${s.teach_place} (${Math.ceil(s.countdown)} s)`; }
  if (s.motion) { place = s.place || '?'; sub = `room by ${s.method}`; }
  else if (s.mode !== 'nodata') {
    place = 'Still';
    sub = s.last_seen ? `last motion: ${s.last_seen.place} at ${s.last_seen.time}` : 'no motion yet';
  }
  if (s.test.countdown !== null) notice = `Blind test starts in ${Math.ceil(s.test.countdown)} s: go into a room`;
  if (s.rx_alive && s.mode !== 'nodata' && s.missing.length) sub += ` · missing: ${s.missing.join(', ')}`;
  if (s.uncalibrated.length && !notice) notice = `${s.uncalibrated.join(', ')} started after calibration: press Recalibrate`;
  if (s.calib_warning && !notice && !s.motion) notice = s.calib_warning;
  $('place').textContent = place; $('sub').textContent = sub; $('notice').textContent = notice;
  const links = s.links.map(l => `TX${l.tx} (${l.room}) ${fmt(l.z)}× thr · ${Math.round(l.rate)}/s`).join('   ');
  const test = s.test.since ? ` · test since ${s.test.since}` : '';
  const taught = s.taught.length ? ` (${s.taught.join(', ')})` : '';
  $('status').textContent = `${links} · room by ${s.method}${taught}${test}`;
  $('ev').innerHTML = s.events.map(e => {
    const text = !e.place ? (e.kind === 'note' ? '✎ ' : '') + e.text : `${e.place} · ${e.duration} s` + (e.path && e.path !== e.place ? ` (${e.path})` : '');
    return `<div class="${e.kind}">${e.time}  ${e.kind === 'test' && e.place ? 'TEST ' : ''}${text}</div>`;
  }).join('');
}

const events = new EventSource('/events');
events.onmessage = e => show(JSON.parse(e.data));
events.onerror = () => { body.classList.remove('motion'); $('sub').textContent = 'Demo server not reachable.'; };
const post = path => fetch(path, { method: 'POST' });
$('b-test').onclick = () => post('/test');
$('b-teach').onclick = () => post('/teach');
$('b-cal').onclick = () => post('/calibrate');
$('b-clear').onclick = () => post('/clear');
$('b-forget').onclick = () => { if (confirm('Forget the taught rooms?')) post('/forget'); };
$('b-note').onclick = () => {
  const t = $('note').value.trim();
  if (t) fetch('/note', { method: 'POST', body: t }).then(() => { $('note').value = ''; });
};
$('note').onkeydown = e => { if (e.key === 'Enter') $('b-note').click(); };
</script>
</body>
</html>
"""


def make_handler(det: Detector, log: RunLog):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep the console for detector status
            pass

        def do_GET(self):
            if self.path == "/":
                page = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            elif self.path == "/events":  # Server-Sent Events: 10 state updates per second
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                try:
                    while True:
                        self.wfile.write(f"data: {json.dumps(det.snapshot())}\n\n".encode())
                        self.wfile.flush()
                        time.sleep(0.1)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

        def do_POST(self):
            url = urlparse(self.path)
            query = parse_qs(url.query)
            if url.path == "/calibrate":
                msg = det.request_calibration()
            elif url.path == "/teach":
                places = [p for p in query.get("place", []) if p in TEACH_ORDER + ["Entrance"]] or TEACH_ORDER
                msg = det.request_teach(places)
            elif url.path == "/test":
                msg = det.request_test()
            elif url.path == "/clear":
                msg = det.clear_events()
            elif url.path == "/forget":
                msg = det.forget_teaching()
            elif url.path == "/note":
                length = min(int(self.headers.get("Content-Length") or 0), 2000)
                text = self.rfile.read(length).decode("utf-8", errors="replace").strip()
                if not text:
                    self.send_response(204)
                    self.end_headers()
                    return
                msg = det.add_note(text)
            else:
                self.send_error(404)
                return
            log(msg)
            self.send_response(204)
            self.end_headers()

    return Handler


def lan_address() -> str | None:
    """This Mac's address on the local network (no packet is sent: UDP connect only picks a route)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="RX serial port (default: the only /dev/cu.usbserial* port)")
    ap.add_argument("--http-port", type=int, default=int(os.environ.get("PORT", 8791)),
                    help="web server port (default: $PORT, else 8791)")
    ap.add_argument("--lan", action="store_true",
                    help="serve on every network interface, so a phone on the same Wi-Fi can open the page")
    ap.add_argument("--window", type=float, default=1.0, help="seconds of CSI per score (default 1.0)")
    ap.add_argument("--calib", type=float, default=10.0, help="seconds of stillness for calibration (default 10)")
    ap.add_argument("--k", type=float, default=2.0,
                    help="threshold = k x the 95th percentile of a link's still scores (default 2)")
    ap.add_argument("--floor", type=float, default=0.02, help="lowest allowed threshold per link (default 0.02)")
    ap.add_argument("--delay", type=float, default=10.0,
                    help="seconds to get into place before recalibrating or teaching a room (default 10)")
    ap.add_argument("--teach-seconds", type=float, default=15.0, help="seconds of walking per taught place (default 15)")
    ap.add_argument("--test-delay", type=float, default=20.0, help="blind test start delay in seconds (default 20)")
    ap.add_argument("--teach", action="store_true", help="teach the places (A, B, C, hallway) right after calibrating")
    ap.add_argument("--forget", action="store_true", help=f"ignore places taught earlier ({PLACES_FILE.name})")
    ap.add_argument("--rooms", default=DEFAULT_ROOMS, help=f"TX id = room beside it (default \"{DEFAULT_ROOMS}\")")
    ap.add_argument("--boards", default=DEFAULT_BOARDS, help=f"TX id = board colour (default \"{DEFAULT_BOARDS}\")")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR, help=f"where raw recordings go (default {DATA_DIR})")
    ap.add_argument("--no-record", action="store_true", help="don't record the raw serial stream")
    ap.add_argument("--doors", default="closed", help="door state, written to the log (default closed, D-024)")
    ap.add_argument("--no-reset", action="store_true", help="don't reboot the RX at start")
    ap.add_argument("--log-dir", type=Path, default=LOG_DIR, help=f"where run logs go (default {LOG_DIR})")
    args = ap.parse_args()

    stamp = f"{datetime.now():%Y-%m-%d_%H%M%S}"
    rec = None if args.no_record else Recorder(args.data_dir, stamp)
    log = RunLog(args.log_dir, stamp, rec)
    rooms = parse_rooms(args.rooms)
    boards = parse_rooms(args.boards)
    places = {} if args.forget else load_places(PLACES_FILE)
    det = Detector(rooms, args, places, PLACES_FILE, boards)
    started = datetime.now().isoformat(timespec="seconds")
    git = git_state()
    settings = {k: getattr(args, k) for k in ("window", "calib", "k", "floor", "delay", "teach_seconds", "test_delay")}

    side_lock = threading.Lock()

    def write_sidecar(stopped: bool = False) -> None:
        if rec is None:
            return
        with side_lock:
            _write_sidecar(stopped)

    def _write_sidecar(stopped: bool) -> None:
        rec.flush()
        data = {"description": "Room demo run (docs/demo_room.md). The raw stream is the .csi.txt file "
                               "of the same name: '<unix time> <line>', '#' lines are marks.",
                "started": started, "updated": datetime.now().isoformat(timespec="seconds"),
                "stopped": datetime.now().isoformat(timespec="seconds") if stopped else None,
                "raw_file": rec.path.name, "raw_lines": rec.lines, "run_log": log.path.name, "git": git,
                "doors": args.doors, "rooms": {str(t): r for t, r in rooms.items()},
                "boards": {str(t): b for t, b in boards.items()}, "settings": settings, **det.sidecar()}
        tmp = rec.sidecar.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(rec.sidecar)

    log(f"room demo: rooms {', '.join(f'TX{t}={r}' for t, r in sorted(rooms.items()))}; doors {args.doors}; "
        f"window {args.window} s, threshold {args.k:g} x p95 (floor {args.floor:g}); log {log.path.name}")
    if len(places) >= 2:
        log("taught places loaded: " + ", ".join(f"{p} ({v.get('taught_at', '?')})" for p, v in sorted(places.items())))
    else:
        log("no taught places: naming rooms by nearest door (use Teach rooms to teach them)")
    log("calibration in 3 s: everyone keep still")
    log(f"recording the raw stream to {rec.path}" if rec else "not recording the raw stream (--no-record)")
    log(f"code version: commit {git['commit'] or '?'}{' with uncommitted changes' if git['dirty'] else ''}")
    write_sidecar()

    threading.Thread(target=serial_reader, args=(args.port, det, log, not args.no_reset, rec), daemon=True).start()
    threading.Thread(target=detector_loop, args=(det, log, write_sidecar), daemon=True).start()
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    server = ThreadingHTTPServer((host, args.http_port), make_handler(det, log))
    log(f"open http://localhost:{args.http_port}")
    if args.lan:
        addr = lan_address()
        log(f"from a phone on the same Wi-Fi: http://{addr}:{args.http_port}" if addr
            else "LAN address not found; check System Settings > Network")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("stopped")
        write_sidecar(stopped=True)
        if rec:
            log(f"saved: {rec.path.name} ({rec.lines} lines) and {rec.sidecar.name} in {rec.path.parent}")


if __name__ == "__main__":
    main()
