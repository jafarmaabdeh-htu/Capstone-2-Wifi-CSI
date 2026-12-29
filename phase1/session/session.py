#!/usr/bin/env python3
"""CSI session page: record labelled segments, train a small model on them, watch the house live,
and run scored blind tests.

Made to work alone (D-031): press START, walk to the place while the start delay counts down; the
recording starts with a sound, stops by itself after the chosen time ("Record for", default 2 min)
with another sound, and only then do you walk back. STOP still works at any time, and "manual"
turns the timer off. Steps:
  * Baseline: everyone still (or the house empty); gives each link its still level, its motion
    threshold and its reference amplitude profile. Record one first, and again whenever a board
    moves (the page warns when RSSI shifts).
  * Teach: someone in a place (Room A/B/C, hallway, entrance) doing an activity (walking, standing,
    sitting, lying), with the number of people, an optional floor mark and a note. These are the
    labelled data (D-020 label schema).
  * Train: fits a small model (numpy only) on the taught segments and checks it on whole held-out
    segments, never on windows of a segment it trained on.
  * Blind test: the person goes somewhere; afterwards you enter where they really were; a running
    score table shows how often the page was right.

Every segment can be trimmed afterwards: its first / last N seconds are then ignored for training,
for the baseline and for scores. The page suggests a trim when it sees someone walk in at the start
or back out at the end. A past session can be opened again from its recording (--review) to trim,
restore deleted segments and train; the recording and its sidecar are never changed (the edits go
to a separate file next to them).

Reads firmware 0.4.0 (compact "C" lines) and 0.3.x/0.2.0 ("CSI" lines). Records the raw stream and
a JSON sidecar to phase1/data/. Works offline. Details: docs/session.md; step-by-step guide:
docs/test_day_session.md.

    ~/.venvs/csi-wifi/bin/python phase1/session/session.py                  # http://localhost:8792
    ~/.venvs/csi-wifi/bin/python phase1/session/session.py --review phase1/data/STAMP_session.json
    ~/.venvs/csi-wifi/bin/python phase1/session/session.py --replay FILE.csi.txt --speed 4
"""
from __future__ import annotations

import argparse
import base64
import binascii
import glob
import hashlib
import json
import math
import os
import socket
import subprocess
import sys
import threading
import time
import warnings
from collections import Counter, deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import serial

import metrics as M

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MODEL_FILE = HERE / "model.json"
LOG_DIR = HERE.parent / "logs"
DATA_DIR = HERE.parent / "data"
SITES_DIR = HERE.parent / "sites"      # one description per place (D-035): layout, materials, board positions
DEFAULT_SITE, DEFAULT_PERSON = "home-downstairs", "P1"   # "Home, Down Stairs"
SITE_ALIASES = {"site-1": "home-downstairs"}   # its first name, 2026-12-20
BAUD = 1_500_000
PLACES = ["Room A", "Room B", "Room C", "Hallway", "Entrance"]
ACTIVITIES = ["walking", "standing", "sitting", "lying", "empty"]
PEOPLE = ["0", "1", "2", "3+"]
ROOMS = {1: "Room C", 2: "Room B", 3: "Room A"}       # D-024: the TX beside each room's door
BOARDS = {1: "orange", 2: "white", 3: "yellow"}        # environment.md
STEP_S = 0.5            # model-feature update period (data time)
SHORT_S, LONG_S = 1.0, 5.0
# How fast the page reacts (D-030): update period, motion window, hold before STILL, and how long
# room evidence is pooled. The model's own features keep their fixed 1 s / 5 s windows.
RESPONSE = {
    "fast": {"tick": 0.1, "win": 0.5, "hold": 0.4, "smooth": 0.6},
    "balanced": {"tick": 0.2, "win": 0.75, "hold": 0.6, "smooth": 1.2},
    "steady": {"tick": 0.25, "win": 1.0, "hold": 1.0, "smooth": 2.0},
}
WINDOWS = sorted({r["win"] for r in RESPONSE.values()})
# Motion detector (D-032): the lag-1 autocorrelation of each subcarrier's amplitude from packet to packet,
# averaged over subcarriers, per link. Noise alone gives about 0; a person moving makes the channel change
# smoothly, so it rises even when the amplitude spread barely does (walking in Room A behind a closed door,
# 2026-12-20: spread 1.4 x, autocorrelation 0 -> 0.5). Per Response setting: the window of the
# autocorrelation and how long its median is taken. The threshold comes from the baseline alone.
ACF = {"fast": {"win": 1.0, "smooth": 1.0}, "balanced": {"win": 2.0, "smooth": 2.0}, "steady": {"win": 5.0, "smooth": 5.0}}
ACF_WINDOWS = sorted({v["win"] for v in ACF.values()})
DETECTORS = {"acf": "autocorrelation + rule", "rule": "rule only (amplitude spread)"}
# Place model (D-034): each link's slow variation (spread of 0.5 s block means over 5 s), as log ratio to the
# baseline's own still level, averaged over the last 5 s. Drift-free across rounds (2026-12-20: 88 % on
# held-out walks against 37 % for the 63 baseline-relative features), and usable after a new baseline.
PLACE_FEATURES = "slow3"
# Interference guard (D-036): a link losing more than LOSS_ON of its packets over the last LOSS_WIN seconds is
# left out of the motion decision, and no room is named (the room model needs every link) until it is back
# under LOSS_OFF; with two or more such links everything pauses. 2026-12-20: 2.4 GHz interference (up to 50
# lost packets/s on orange and white, no other Wi-Fi on channel 6) made two empty-house blind tests name a room.
LOSS_WIN, LOSS_ON, LOSS_OFF, LOSS_HOLD = 3.0, 0.10, 0.06, 3.0
PLACE_SMOOTH = 10        # steps of STEP_S averaged (5 s)
PLACE_ACTIVITIES = {"walking"}   # the room model learns rooms from moving steps only: still postures look alike
PROX_BINS = ((1.0, "very close"), (2.5, "close"), (float("inf"), "far"))   # Q12: < 1 m, 1 to 2.5 m, > 2.5 m
BOARD_NAMES = ("TX1", "TX2", "TX3", "RX")
K_THR, FLOOR = 2.0, 0.02
MIN_SHORT, MIN_LONG = 10, 40   # packets a link needs in the short / long window
# Recording alone (D-031)
RECORD_FOR = 120.0      # default "Record for" (s) on the page: the segment stops by itself; 0 = manual
START_DELAY = 20.0      # default start delay (s): time to walk to the place and close the door
CUE_MODES = ("loud", "voice", "off")
SOUNDS = {"start": "/System/Library/Sounds/Submarine.aiff", "end": "/System/Library/Sounds/Hero.aiff"}
# The step guide (2026-12-24, tools/session.sh --guide): a step plan made from the sheet (phase1/session/guide_plan.py)
# fills the page in for each step. Its timed actions are called out with a tone unlike the START and END sounds, then
# the action's words. --trial rehearses the steps with short recordings saved in phase1/trial, never in phase1/data.
CUE_TONE = "/System/Library/Sounds/Tink.aiff"
PLANS_DIR = HERE.parent / "plans"
TRIAL_DIR = HERE.parent / "trial"
TRIAL_LEN, TRIAL_DELAY = 10.0, 5.0      # --trial: a step records 10 s (a step with timed actions: its first two) after 5 s
TRIAL_FIRST_CUE = 8.0                   # --trial: the first timed action, once the START sound and its words are over
CUE_WORDS_AFTER = 0.45                  # the words follow the tone's start by this much (s)
SILENT = os.environ.get("CSI_SILENT_PLAYER")   # tests only: this file is played instead of every sound and every voice
PRE_S = 12.0            # motion history kept from before a segment's start, to see a walk-in
REVIEW_TICK = 0.2       # update period when a past session is rebuilt (the Balanced setting)
# Someone walking in at the start or back out at the end of a segment (find_walks): one link above
# max(4 x its still level, 1.25 x its 99th percentile in the segment's middle), or two links above
# max(3 x still, 1.1 x P99) at once. Tonight's walk-backs (2026-12-20) reached 6 to 15 x still; the
# middles of the same segments never passed 4.1 x.
WALK_ONE, WALK_ONE_REL = 4.0, 1.25
WALK_TWO, WALK_TWO_REL = 3.0, 1.1
WALK_GAP = 3.0          # s: bursts closer than this are one walk
WALK_END_WITHIN = 12.0  # a walk-back must reach this close to the stop
WALK_PRE = 1.5          # s cut before a walk-back's first strong second (getting up, opening the door)

# subcarrier layout of the 107-value amplitude vector: LLTF usable (51) then HT-LTF (56)
K_LL = [k for k in range(-26, 27) if k not in (0, 1)]
K_HT = [k for k in range(-28, 29) if k != 0]
HW_LL = np.array([64 + k if k < 0 else k for k in K_LL])           # entries in a 64-entry hardware block
HW_HT = np.array([64 + k if k < 0 else k for k in K_HT])
CP_LL = np.r_[0:26, 27:52]                                         # compact line: LLTF without k = +1
CP_HT = np.r_[52:108]
GROUPS = [np.r_[0:13], np.r_[13:26], np.r_[26:38], np.r_[38:51],    # LLTF k -26..-14, -13..-1, 2..13, 14..26
          51 + np.r_[0:14], 51 + np.r_[14:28], 51 + np.r_[28:42], 51 + np.r_[42:56]]  # HT-LTF quarters
NF = 21  # features per link
# Baseline-free ingredients of one link's features (stored per window, so a trimmed baseline can be
# applied afterwards): 1 s motion, 8 band CVs, 107-bin 5 s profile (dB), 5 s RSSI, slow variation.
NR = 1 + 8 + 107 + 1 + 1


# ---------------------------------------------------------------- parsing

def check_crc(line: str) -> tuple[str, bool]:
    body, sep, crc = line.rpartition("*")
    try:
        ok = bool(sep) and len(crc) == 4 and int(crc, 16) == binascii.crc_hqx(body.encode("ascii", "replace"), 0xFFFF)
    except ValueError:
        ok = False
    return body, ok


def parse_record(text: str) -> tuple[int, int, int, np.ndarray] | None:
    """A CSI line without checksum -> (tx, seq, rssi, 107 amplitudes, each LTF block normalised), or None."""
    p = text.split(",")
    try:
        if p[0] == "C" and len(p) == 8:                       # serial_format 4
            tx, seq, rssi = int(p[1]), int(p[2]), int(p[4])
            raw = base64.b64decode(p[7], validate=True)
            if len(raw) != 216:
                return None
            iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32).reshape(108, 2)
            h = iq[:, 1] + 1j * iq[:, 0]
            ll, ht = np.abs(h[CP_LL]), np.abs(h[CP_HT])
        elif p[0] == "CSI" and len(p) in (16, 17):            # serial_format 3 (with tx_id) or 2
            off = 1 if len(p) == 17 else 0
            tx = int(p[1]) if off else 1
            seq, rssi, n = int(p[1 + off]), int(p[3 + off]), int(p[14 + off])
            raw = base64.b64decode(p[-1], validate=True)
            if n != 256 or len(raw) != 256:
                return None
            iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32).reshape(128, 2)
            h = iq[:, 1] + 1j * iq[:, 0]
            ll, ht = np.abs(h[:64][HW_LL]), np.abs(h[64:][HW_HT])
        else:
            return None
    except (ValueError, binascii.Error, IndexError):
        return None
    if ll.mean() <= 0 or ht.mean() <= 0:
        return None
    return tx, seq, rssi, np.concatenate([ll / ll.mean(), ht / ht.mean()]).astype(np.float32)


# ---------------------------------------------------------------- links and features

class Link:
    """Recent packets of one TX link."""

    def __init__(self):
        self.t: deque[float] = deque()
        self.amp: deque[np.ndarray] = deque()
        self.rssi: deque[int] = deque()
        self.seq: deque[int] = deque()

    def add(self, t, seq, rssi, amp):
        self.t.append(t); self.seq.append(seq); self.rssi.append(rssi); self.amp.append(amp)
        while self.t and t - self.t[0] > LONG_S + 0.5:
            self.t.popleft(); self.seq.popleft(); self.rssi.popleft(); self.amp.popleft()

    def health(self, now: float) -> dict:
        t = np.array(self.t)
        m = t > now - 2.0
        n = int(m.sum())
        seqs = np.array(self.seq)[m]
        if n >= 2 and seqs[-1] >= seqs[0]:
            span = seqs[-1] - seqs[0] + 1
            loss = 1 - n / span
        else:
            loss = 0.0
        rssi = float(np.median(np.array(self.rssi)[m])) if n else None
        return {"rate": n / 2.0, "loss": loss, "rssi": rssi}


def link_loss(link: Link, now: float, win: float = LOSS_WIN) -> float | None:
    """Share of one link's packets lost over the last win seconds, from its sequence numbers."""
    if not link.t or link.t[0] > now - win:      # less than win seconds of history: not known yet
        return None
    seqs = [q for tt, q in zip(link.t, link.seq) if tt > now - win]
    if len(seqs) < 2:
        return 1.0                               # it was sending before, and nothing (or one packet) now
    span = seqs[-1] - seqs[0] + 1
    if span <= 0:                       # the TX restarted inside the window
        return None
    return max(0.0, 1 - len(seqs) / span)


def link_raw(link: Link, now: float) -> tuple[np.ndarray | None, float | None, float | None]:
    """(baseline-free ingredients of the features or None, 1 s motion score, RSSI) of one link at time now."""
    t = np.array(link.t)
    if len(t) == 0:
        return None, None, None
    short = t > now - SHORT_S
    long_ = t > now - LONG_S
    if short.sum() < MIN_SHORT:
        return None, None, None
    amp = np.stack(link.amp)
    a1 = amp[short]
    m1 = a1.mean(0)
    cv1 = a1.std(0) / np.maximum(m1, 1e-6)
    motion = float(np.median(cv1))
    rssi = float(np.mean(np.array(link.rssi)[long_]))
    if long_.sum() < MIN_LONG:
        return None, motion, rssi
    a5 = amp[long_]
    prof = 20 * np.log10(np.maximum(a5.mean(0), 1e-6))
    # slow variation: spread of 0.5 s block means over the long window
    tb = t[long_]
    blocks = [a5[(tb >= now - LONG_S + i * 0.5) & (tb < now - LONG_S + (i + 1) * 0.5)] for i in range(int(LONG_S / 0.5))]
    means = np.stack([b.mean(0) for b in blocks if len(b) >= 3]) if sum(len(b) >= 3 for b in blocks) >= 4 else None
    slow = float(np.median(means.std(0) / np.maximum(means.mean(0), 1e-6))) if means is not None else 0.0
    raw = np.empty(NR)
    raw[0] = motion
    raw[1:9] = [float(cv1[g].mean()) for g in GROUPS]
    raw[9:116] = prof
    raw[116] = rssi
    raw[117] = slow
    return raw, motion, rssi


def features(raw: np.ndarray, b: dict) -> np.ndarray:
    """The NF model features of one link from its ingredients and its baseline."""
    lm = math.log(max(float(raw[0]), 1e-4))
    dev = raw[9:116] - b["profile"]
    f = [lm] + [math.log(max(float(c), 1e-4)) for c in raw[1:9]]
    f += [float(dev[g].mean()) for g in GROUPS]
    f += [float(np.sqrt(np.mean(dev ** 2))), float(raw[116]) - b["rssi"], math.log(max(float(raw[117]), 1e-4)),
          lm - math.log(max(b["still_median"], 1e-4))]
    return np.array(f, dtype=np.float64)


def place_vector(raws: dict, base: dict) -> np.ndarray | None:
    """The place model's input at one step (D-034): per link, log slow variation minus the baseline's."""
    txs = sorted(base)
    if any(tx not in raws or base[tx].get("slow_med") is None for tx in txs):
        return None
    return np.array([math.log(max(float(raws[tx][117]), 1e-6)) - base[tx]["slow_med"] for tx in txs])


def link_features(link: Link, now: float, base: dict | None) -> tuple[np.ndarray | None, float | None, float | None]:
    """(feature vector, motion score, rssi) of one link at time now; features need a baseline."""
    raw, motion, rssi = link_raw(link, now)
    return (features(raw, base) if raw is not None and base is not None else None), motion, rssi


def fast_score(link: Link, now: float, win: float) -> float | None:
    """Motion score of one link over the last win seconds (median over subcarriers of std/mean)."""
    n = 0
    for tt in reversed(link.t):
        if tt <= now - win:
            break
        n += 1
    if n < 8:
        return None
    a = np.stack(list(link.amp)[-n:])
    return float(np.median(a.std(0) / np.maximum(a.mean(0), 1e-6)))


def link_acf(link: Link, now: float, win: float) -> float | None:
    """Lag-1 autocorrelation of each subcarrier's amplitude over the last win seconds, from pairs of
    consecutive sequence numbers only (lost packets are skipped), after removing each subcarrier's mean
    and linear trend; averaged over the 107 subcarriers."""
    n = 0
    for tt in reversed(link.t):
        if tt <= now - win:
            break
        n += 1
    if n < max(20, int(30 * win)):
        return None
    a = np.stack(list(link.amp)[-n:]).astype(np.float64)
    seq = np.fromiter(list(link.seq)[-n:], dtype=np.int64, count=n)
    if np.any(np.diff(seq) <= 0):                      # a TX reboot or a repeat: keep the increasing tail
        k = int(np.where(np.diff(seq) <= 0)[0][-1]) + 1
        a, seq = a[k:], seq[k:]
        if len(seq) < 20:
            return None
    x = a - a.mean(0)
    tt = (seq - seq.mean()).astype(np.float64)
    den = float(tt @ tt)
    if den > 0:
        x -= np.outer(tt, (tt @ x) / den)
    i = np.where(np.diff(seq) == 1)[0]
    if len(i) < 10:
        return None
    var = (x ** 2).mean(0)
    return float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12)))


def rolling_median(x: np.ndarray, n: int) -> np.ndarray:
    """Causal median over the last n values (at least half of them present)."""
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        w = x[max(0, i - n + 1):i + 1]
        w = w[~np.isnan(w)]
        if len(w) >= max(1, n // 2):
            out[i] = np.median(w)
    return out


def robust_threshold(x: np.ndarray) -> float | None:
    """A level the baseline itself almost never reaches: the highest of its 99.7th percentile, its median
    plus 4 robust standard deviations, and its median plus 0.03."""
    x = x[~np.isnan(x)]
    if len(x) < 20:
        return None
    med = float(np.median(x))
    mad = 1.4826 * float(np.median(np.abs(x - med)))
    return max(float(np.percentile(x, 99.7)), med + 4 * mad, med + 0.03)


def find_walks(times, R, t0: float, t1: float) -> dict | None:
    """Someone walking in at the start or back out at the end of the segment [t0, t1].

    times: the 0.5 s steps (may begin up to PRE_S before t0); R: steps x links, each link's 1 s
    motion score in units of its still level (NaN where missing). Returns {"start": s, "end": s,
    "why": text} with the seconds to ignore at each end, or None when nothing is seen."""
    T = np.asarray(times, dtype=float)
    R = np.asarray(R, dtype=float)
    if len(T) == 0 or R.ndim != 2 or R.shape[1] == 0:
        return None
    inside = (T > t0) & (T <= t1)
    mid = inside & (T > t0 + 10) & (T < t1 - 30)
    if mid.sum() < 20:
        mid = inside & (T > t0 + 5) & (T < t1 - 15)
    if mid.sum() < 10:
        return None                      # too short to tell walking in or out from the segment itself
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # a link with no data in the middle
        p99 = np.nanpercentile(R[mid], 99, axis=0)
    p99 = np.where(np.isnan(p99), 1.0, p99)
    Rz = np.nan_to_num(R, nan=0.0)
    burst = (Rz > np.maximum(WALK_ONE, WALK_ONE_REL * p99)).any(1) | \
            ((Rz > np.maximum(WALK_TWO, WALK_TWO_REL * p99)).sum(1) >= 2)
    idx = np.where(burst)[0]
    if not len(idx):
        return None
    clusters, first, last = [], idx[0], idx[0]          # runs of bursts with gaps of at most WALK_GAP
    for i in idx[1:]:
        if T[i] - T[last] <= WALK_GAP:
            last = i
        else:
            clusters.append((first, last)); first = last = i
    clusters.append((first, last))
    start = end = 0
    why = []
    walk_in = [c for c in clusters if T[c[0]] < t0 + 3]  # already there when the recording began
    if walk_in:
        e = max(T[c[1]] for c in walk_in)
        if e + LONG_S > t0:                              # its seconds are still inside the 5 s features
            start = int(math.ceil(e + LONG_S - t0))
            why.append(f"walking until {max(0.0, e - t0):.0f} s after the start")
    f, l = clusters[-1]
    n_in = int((burst & inside & (T >= T[f]) & (T <= T[l])).sum())
    if T[l] > t1 - WALK_END_WITHIN and T[l] > t0 and n_in >= 2 and not (walk_in and clusters[-1] in walk_in):
        walk_from = max(t0, T[f] - SHORT_S - WALK_PRE)
        end = int(math.ceil(t1 - walk_from))
        why.append(f"walking in the last {t1 - max(t0, T[f] - SHORT_S):.0f} s")
    if not (start or end):
        return None
    return {"start": start, "end": end, "why": "; ".join(why)}


# ---------------------------------------------------------------- model (numpy only)

class LDA:
    """Shrunk linear discriminant: standardised features, pooled covariance pulled toward its diagonal."""

    def fit(self, X: np.ndarray, y: list[str], shrink: float = 0.5) -> "LDA":
        self.classes = sorted(set(y))
        y = np.array(y)
        self.mu_x, self.sd_x = X.mean(0), X.std(0) + 1e-6
        Z = (X - self.mu_x) / self.sd_x
        self.means = np.stack([Z[y == c].mean(0) for c in self.classes])
        R = np.concatenate([Z[y == c] - self.means[i] for i, c in enumerate(self.classes)])
        S = np.cov(R, rowvar=False) if len(R) > 1 else np.eye(Z.shape[1])
        S = (1 - shrink) * S + shrink * np.diag(np.diag(S)) + 1e-3 * np.eye(len(S))
        self.P = np.linalg.pinv(S)
        d = [self._maha(Z[y == c], i) for i, c in enumerate(self.classes)]
        self.d99 = float(np.percentile(np.concatenate(d), 99)) if d else 1e9
        return self

    def _maha(self, Z, i):
        D = Z - self.means[i]
        return np.sqrt(np.einsum("ij,jk,ik->i", D, self.P, D))

    def proba(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(class probabilities, Mahalanobis distance to the most likely class)."""
        Z = (np.atleast_2d(X) - self.mu_x) / self.sd_x
        A = Z @ self.P @ self.means.T - 0.5 * np.einsum("ij,jk,ik->i", self.means, self.P, self.means)
        A -= A.max(1, keepdims=True)
        p = np.exp(A); p /= p.sum(1, keepdims=True)
        best = p.argmax(1)
        dist = np.array([self._maha(Z[i:i + 1], b)[0] for i, b in enumerate(best)])
        return p, dist

    def to_json(self) -> dict:
        return {"classes": self.classes, "mu_x": self.mu_x.tolist(), "sd_x": self.sd_x.tolist(),
                "means": self.means.tolist(), "P": self.P.tolist(), "d99": self.d99}

    @classmethod
    def from_json(cls, d: dict) -> "LDA":
        m = cls()
        m.classes, m.d99 = d["classes"], d["d99"]
        m.mu_x, m.sd_x, m.means, m.P = (np.array(d[k]) for k in ("mu_x", "sd_x", "means", "P"))
        return m


def evaluate(windows: list[tuple[np.ndarray, str, int]]) -> dict:
    """Leave-one-segment-out where every class has 2+ segments; otherwise a time split inside
    each segment (first 60 % train, last 40 % test), reported as optimistic."""
    by_class: dict[str, set] = {}
    for _, lab, seg in windows:
        by_class.setdefault(lab, set()).add(seg)
    classes = sorted(by_class)
    if len(classes) < 2:
        return {"method": "none", "note": "need at least two different labels"}
    honest = all(len(s) >= 2 for s in by_class.values())
    pairs = []  # (true, predicted)
    walks = []  # (true, majority of its windows): one answer per held-out segment
    if honest:
        for seg in sorted({s for _, _, s in windows}):
            tr = [(x, l) for x, l, s in windows if s != seg]
            te = [(x, l) for x, l, s in windows if s == seg]
            if len({l for _, l in tr}) < 2:
                continue
            m = LDA().fit(np.stack([x for x, _ in tr]), [l for _, l in tr])
            p, _ = m.proba(np.stack([x for x, _ in te]))
            got = [(l, m.classes[i]) for (_, l), i in zip(te, p.argmax(1))]
            pairs += got
            walks.append((got[0][0], Counter(b for _, b in got).most_common(1)[0][0]))
        method = "leave one segment out"
    else:
        tr, te = [], []
        for seg in sorted({s for _, _, s in windows}):
            w = [(x, l) for x, l, s in windows if s == seg]
            cut = int(len(w) * 0.6)
            tr += w[:cut]; te += w[cut:]
        m = LDA().fit(np.stack([x for x, _ in tr]), [l for _, l in tr])
        p, _ = m.proba(np.stack([x for x, _ in te]))
        pairs = [(l, m.classes[i]) for (_, l), i in zip(te, p.argmax(1))]
        method = "time split inside segments (optimistic: record 2+ segments per label for an honest check)"
    acc = float(np.mean([a == b for a, b in pairs])) if pairs else float("nan")
    recall = {c: float(np.mean([b == c for a, b in pairs if a == c])) for c in classes if any(a == c for a, _ in pairs)}
    confusion = {c: dict(Counter(b for a, b in pairs if a == c)) for c in classes}
    out = {"method": method, "accuracy": round(acc, 4), "windows": len(pairs),
           "recall": {c: round(v, 3) for c, v in recall.items()}, "confusion": confusion,
           "pairs_summary": M.from_pairs(pairs, classes)}
    if walks:
        out["segments_summary"] = M.from_pairs(walks, classes)
        out["segments_right"] = [sum(1 for a, b in walks if a == b), len(walks)]
    return out


# ---------------------------------------------------------------- small helpers

def now_hms() -> str:
    return datetime.now().strftime("%H:%M:%S")


def fmt_dur(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d} min" if s >= 60 else f"{s} s"


def spoken_dur(s: float) -> str:
    s = int(round(s))
    if s >= 60 and s % 60 == 0:
        m = s // 60
        return f"{m} minute" + ("s" if m != 1 else "")
    return f"{s} seconds"


def mark_proximity(dist: dict) -> tuple[str | None, str | None]:
    """(nearest board, far / close / very close) from a mark's distances to the boards (D-021, Q12)."""
    d = {b: float(v) for b, v in (dist or {}).items() if v not in (None, "")}
    if not d:
        return None, None
    near = min(d, key=d.get)
    return near, next(name for limit, name in PROX_BINS if d[near] < limit)


def load_site(site: str) -> dict:
    """The place's description from phase1/sites/<site>.json, or a stub."""
    try:
        return json.loads((SITES_DIR / f"{site}.json").read_text())
    except (OSError, ValueError):
        return {"id": site, "name": site, "description": f"no description yet: add phase1/sites/{site}.json"}


def mac_volume() -> dict | None:
    """The Mac's output volume (0-100) and mute state, or None (not a Mac, or no answer)."""
    if sys.platform != "darwin":
        return None
    try:
        out = subprocess.run(["osascript", "-e", "get volume settings"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    d = dict(p.strip().split(":", 1) for p in out.strip().split(",") if ":" in p)
    try:
        return {"level": int(d.get("output volume", "")), "muted": d.get("output muted", "").strip() == "true"}
    except ValueError:
        return None


# ---------------------------------------------------------------- session state

class Session:
    def __init__(self, args, log, recorder):
        self.lock = threading.RLock()
        self.args, self.log, self.rec = args, log, recorder
        self.links: dict[int, Link] = {}
        self.data_time = 0.0          # time stamp of the newest packet (wall time, or replay time)
        self.last_line = -1e9
        self.board: dict[str, str] = {}
        self.bad_lines = 0
        self.base: dict[int, dict] | None = None   # per link: thr, thr_w, still_median, profile, rssi
        self.base_id = 0
        self.base_seg: int | None = None            # the baseline segment in use
        self.base_info: dict = {}
        self.segments: list[dict] = []
        self.active: dict | None = None
        self.pending: dict | None = None            # a segment waiting for its start delay
        self.acc: dict = {}                          # baseline: amplitude sum, count, RSSI sum of the current 0.5 s
        self.hist: deque[tuple[float, dict]] = deque()   # (time, {tx: 1 s motion}) over the last PRE_S
        self.motion, self.last_active = False, 0.0
        self.motion_place: str | None = None
        self.last_seen: dict | None = None
        self.response = args.response if getattr(args, "response", None) in RESPONSE else "balanced"
        self.detector = getattr(args, "detector", None) if getattr(args, "detector", None) in DETECTORS else "acf"
        self.base_acf: dict = {}                    # per Response setting: autocorrelation thresholds (D-032)
        self.acf_hist: deque[tuple[float, dict]] = deque()   # (time, {tx: autocorrelation - its still median})
        self.slow_hist: deque[np.ndarray] = deque(maxlen=PLACE_SMOOTH)   # place features of the last 5 s
        self.last_train: str | None = None          # Train's last answer when it made no model
        self.loss_guard = not getattr(args, "no_loss_guard", False)   # D-036
        self.lossy: dict[int, float] = {}            # links losing too many packets right now: tx -> loss
        self.lossy_until: dict[int, float] = {}      # ... and kept out until this data time (LOSS_HOLD)
        self._interf_on, self._clear_since = False, None
        self._interference_note = self._interference_text = None
        self.last_seq: dict[int, int] = {}           # per link: the last sequence number (a reset = the TX restarted)
        self.restarts: dict[int, list[str]] = {}
        self.rssi_min: dict[int, dict[int, list]] = {}   # per link: minute -> RSSI values (battery watch)
        self.votes: deque[tuple[float, str, float]] = deque()      # (time, place, margin) during motion
        self.place_probs: deque[tuple[float, np.ndarray]] = deque()
        self.act_probs: deque[tuple[float, np.ndarray]] = deque()
        self.next_feat_t = 0.0
        self.raws: dict[int, np.ndarray] = {}
        self.feats: dict[int, np.ndarray] = {}
        self.model_live: dict = {}
        self.transitions: list[tuple[float, str, object]] = []      # (data time, what, value): for latency tests
        self.live: dict = {}
        self.events: deque[dict] = deque(maxlen=60)
        self.warnings: dict[str, str] = {}
        self.moved_since: dict[int, float] = {}
        self.model: dict | None = None
        self.next_id = 1
        self.mute = bool(getattr(args, "mute", False))
        self.wall_fallback = not getattr(args, "replay", None)   # live: stop on the wall clock if data stall
        self.review: dict | None = None             # set when a past session is reviewed (--review)
        self.volume: dict | None = None
        self.cue_lock = threading.Lock()
        self.guide = getattr(args, "guide_plan", None)     # the step guide's plan (--guide), or None
        self.trial = bool(getattr(args, "trial", False))
        self.cue_words: dict[str, str] = {}               # a timed action's words -> its speech file, made at start
        self._t_stop = None
        self.site = SITE_ALIASES.get(getattr(args, "site", None), getattr(args, "site", None)) or DEFAULT_SITE
        self.person = getattr(args, "person", None) or DEFAULT_PERSON
        self.site_info = load_site(self.site)
        self.model_file = args.model_file
        if self.model_file.exists() and not getattr(args, "no_model", False):
            try:
                d = json.loads(self.model_file.read_text())
                self.model = {"place": LDA.from_json(d["place"]) if d.get("place") else None,
                              "activity": LDA.from_json(d["activity"]) if d.get("activity") else None,
                              "info": d.get("info", {}), "stale": True}
                if d.get("info", {}).get("place_features") != PLACE_FEATURES:
                    self.model["place"] = None          # an older place model (63 drifting features): not used
                ms = d.get("info", {}).get("site") or DEFAULT_SITE   # older models: all from home-downstairs
                self.model["site"] = SITE_ALIASES.get(ms, ms)
                if self.model["site"] != self.site:
                    self.warnings["model_site"] = (
                        f"The room model was trained at {self.model['site']}, not here ({self.site}): its rooms are "
                        f"{self.model['site']}'s. Keep it only for a cross-site test; otherwise press Clear model and "
                        "teach here (two walks per place, mixed order).")
                self.event("model", f"loaded the model trained {d.get('info', {}).get('trained_at', '?')}"
                                    + (f" on {d['info']['reviewed']}" if d.get("info", {}).get("reviewed") else "")
                                    + ": its place part is used after a baseline; check it with blind tests")
            except (OSError, ValueError, KeyError):
                self.model = None

    # ---- input
    def add_line(self, t: float, line: str) -> None:
        with self.lock:
            self.last_line = time.monotonic()
            if line.startswith(("C,", "CSI,")):
                text, ok = check_crc(line)
                r = parse_record(text) if ok else None
                if r is None:
                    self.bad_lines += 1
                    return
                tx, seq, rssi, amp = r
                last = self.last_seq.get(tx)
                if last is not None and seq < last - 1000:    # the counter started again: the TX restarted
                    self.restarts.setdefault(tx, []).append(datetime.fromtimestamp(t).strftime("%H:%M:%S"))
                    self.warnings[f"restart{tx}"] = (
                        f"TX{tx} ({BOARDS.get(tx, '')}) restarted {len(self.restarts[tx])}x (last at {self.restarts[tx][-1]}): "
                        "check its cell (charged? firmly in the holder?) and its wires. Restarts are the first sign of a weak cell.")
                self.last_seq[tx] = seq
                self.rssi_min.setdefault(tx, {}).setdefault(int(t // 60), []).append(rssi)
                self.links.setdefault(tx, Link()).add(t, seq, rssi, amp)
                self.data_time = max(self.data_time, t)
                seg = self.active
                if seg:  # packets and sequence span per link, for the segment's quality check
                    c = seg["rates"].setdefault(tx, [0, seq, seq])
                    c[0] += 1
                    c[2] = seq
                    if seg["kind"] == "baseline":
                        a = self.acc.setdefault(tx, [np.zeros(107), 0, 0.0])
                        a[0] += amp; a[1] += 1; a[2] += rssi
            elif line.startswith("INFO,fw="):
                text, ok = check_crc(line)
                if ok:
                    self.board.update(p.split("=", 1) for p in text.split(",")[1:] if "=" in p)
                    self.log(f"RX boot banner: {text}")

    def event(self, kind: str, text: str, **extra) -> None:
        e = {"time": now_hms(), "kind": kind, "text": text, **extra}
        self.events.appendleft(e)
        self.log(f"{kind.upper()}: {text}")
        if self.rec:
            self.rec.mark("EVENT", json.dumps(e))

    # ---- sound cues (offline: macOS system sounds and the built-in voice)
    def cue(self, kind: str, text: str, seg: dict | None) -> None:
        """kind: wait (start delay begins), start, end_auto (timer ran out), end, cancel."""
        mode = (seg or {}).get("cues") or "off"
        if mode == "off" or self.mute or self.review:
            return
        sound = None
        if mode == "loud" and kind in ("start", "end_auto"):
            sound = SOUNDS["start" if kind == "start" else "end"]
        threading.Thread(target=self._play, args=(sound, 2 if kind == "start" else 1, text), daemon=True).start()

    def _play(self, sound: str | None, times: int, text: str | None) -> None:
        with self.cue_lock:
            try:
                if sound and os.path.exists(sound):
                    for _ in range(times):
                        subprocess.run(["afplay", SILENT or sound], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                if text:
                    subprocess.run(["afplay", SILENT] if SILENT else ["say", text], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=30)
            except (OSError, subprocess.SubprocessError):
                pass

    def test_sound(self, mode: str) -> str:
        if mode not in CUE_MODES or mode == "off":
            return "sound cues are off"
        if self.mute:
            return "sounds are muted (--mute)"

        def run():
            self._play(SOUNDS["start"] if mode == "loud" else None, 2, "This is the start sound.")
            self._play(SOUNDS["end"] if mode == "loud" else None, 1, "And this is the finish sound. You can come back.")
        threading.Thread(target=run, daemon=True).start()
        v = self.volume
        if v and (v["muted"] or v["level"] < 60):
            return f"playing the cues, but the Mac's volume is {'MUTED' if v['muted'] else str(v['level']) + ' %'}: turn it up"
        return "playing the start and the finish cue" + (f" (Mac volume {v['level']} %)" if v else "")

    # ---- the step guide's timed actions (2026-12-24)
    @staticmethod
    def _timed_from(v, record_for) -> list:
        """[[seconds from the recording's start, words], ...] from the page, kept 5 s clear of the start and the end."""
        out = []
        for c in (v if isinstance(v, list) else [])[:40]:
            try:
                at, words = float(c[0]), " ".join(str(c[1]).split())[:60]
            except (TypeError, ValueError, IndexError, KeyError):
                continue
            if math.isfinite(at) and words and 5.0 <= at <= (record_for or 3600.0) - 5.0:
                out.append([round(at, 2), words])
        return sorted(out)

    def _cue_sound(self, mode: str, words: str) -> None:
        """One timed action: the tone at once, then (mode "words") the action's words; waits until both are done."""
        procs = []
        try:
            procs.append(subprocess.Popen(["afplay", SILENT or CUE_TONE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            if mode == "words" and words:
                time.sleep(CUE_WORDS_AFTER)
                f = self.cue_words.get(words)
                cmd = ["afplay", SILENT] if SILENT else (["afplay", f] if f else ["say", words])
                procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except OSError:
            pass
        for pr in procs:
            try:
                pr.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pr.kill()

    def _timed_cues(self, seg: dict) -> None:
        """At each timed action's time from the recording's start: the tone and the words, so that a person behind a
        closed door needs no stopwatch. Each cue's actual time (the raw stream's clock) and its lateness against the
        plan are saved with the segment (timed_cues_played) and written to the run log."""
        t0m, t0 = seg["start_mono"], seg["t_start"]
        mode = seg.get("timed_cue_mode") or "words"
        for at, words in seg.get("timed_cues") or []:
            target = t0m + at
            while True:
                if self.active is not seg:
                    return
                left = target - time.monotonic()
                if left <= 0:
                    break
                time.sleep(min(left, 0.01))
            late, wall = time.monotonic() - target, time.time()
            sound = not (self.mute or self.review or (seg.get("cues") or "off") == "off")
            played = {"at": at, "words": words, "t": round(wall, 3), "offset": round(wall - t0, 3),
                      "late_ms": round(1000.0 * late, 1), "sound": mode if sound else "none"}
            with self.lock:
                seg["timed_cues_played"] = list(seg.get("timed_cues_played") or []) + [played]
            if sound:
                threading.Thread(target=self._cue_sound, args=(mode, words), daemon=True).start()
            self.log(f"timed action {at:g} s ({words}): {1000.0 * late:.0f} ms after the planned time"
                     + ("" if sound else ", no sound (cues off or muted)"))

    def prepare_cue_words(self, words: list[str]) -> None:
        """Speech for the timed actions, made once at start with macOS's built-in voice (offline, nothing installed),
        so that the words follow the tone without the voice's start-up time; words not ready are spoken live."""
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="csi-cue-words-"))
        todo = sorted(set(w for w in words if w))
        for k, w in enumerate(todo):
            f = d / f"w{k:02d}.aiff"
            try:
                subprocess.run(["say", "-o", str(f), w], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            except (OSError, subprocess.SubprocessError):
                continue
            if f.exists() and f.stat().st_size > 1000:
                self.cue_words[w] = str(f)
        self.log(f"step guide: {len(self.cue_words)} of {len(todo)} action words ready (macOS voice, offline)")

    def cue_test(self, req: dict) -> str:
        """The guide's sound check: every timed action's tone and words once, a few seconds apart, after a delay to walk
        into a room and close the door."""
        if self.review:
            return "this page is reviewing a recorded session"
        if self.active or self.pending:
            return "a step is running: try the sound check between steps"
        if self.mute:
            return "sounds are muted (--mute)"
        words = [" ".join(str(w).split())[:60] for w in (req.get("words") if isinstance(req.get("words"), list) else [])[:30]]
        words = [w for w in words if w]
        if not words:
            return "no action words to play"
        delay, gap = self._secs(req.get("delay"), 60.0), min(max(self._secs(req.get("gap"), 10.0), 2.0), 10.0)
        mode = "tone" if req.get("mode") == "tone" else "words"

        def run():
            time.sleep(delay)
            for w in words:
                if self.active or self.pending:
                    return
                self._cue_sound(mode, w)
                time.sleep(max(0.0, gap - 2.0))
        threading.Thread(target=run, daemon=True).start()
        return f"sound check: {len(words)} actions{' (tone only)' if mode == 'tone' else ''}, about {gap:g} s apart, starting in {delay:g} s"

    # ---- segments
    def _seg(self, seg_id: int) -> dict | None:
        return next((s for s in self.segments if s["id"] == seg_id), None)

    @staticmethod
    def _secs(v, hi: float = 3600.0) -> float:
        try:
            x = float(v or 0)
        except (TypeError, ValueError):
            return 0.0
        return 0.0 if not math.isfinite(x) or x <= 0 else min(x, hi)

    def start(self, req: dict) -> str:
        with self.lock:
            if self.review:
                return "this page is reviewing a recorded session: nothing can be recorded here"
            if self.active or self.pending:
                return "a segment is already running: stop it first"
            kind = req.get("kind")
            if kind not in ("baseline", "teach", "test"):
                return "unknown kind"
            if kind != "baseline" and self.base is None:
                return "record a baseline first"
            place = req.get("place") if req.get("place") in PLACES else None
            act = req.get("activity") if req.get("activity") in ACTIVITIES else None
            people = req.get("people") if req.get("people") in PEOPLE else None
            if kind == "teach" and not (place or act == "empty"):
                return "choose a place for a teach segment"
            record_for = self._secs(req.get("record_for"))
            record_for = max(10.0, record_for) if record_for else None
            cues = req.get("cues") if req.get("cues") in CUE_MODES else ("voice" if req.get("say") else "off")
            trim = [self._secs(req.get("trim_start"), 600), self._secs(req.get("trim_end"), 600)]
            plan_step = " ".join(str(req.get("plan_step") or "").split())[:30] if self.guide else ""
            timed = self._timed_from(req.get("timed_cues"), record_for) if self.guide else []
            if self.trial:       # a rehearsal: short steps; a step with timed actions plays its first two, the first at 8 s
                if timed:        # (after the START sound and its words), the second at its usual gap after it
                    shift = timed[0][0] - TRIAL_FIRST_CUE
                    timed = [[round(a - shift, 2), w] for a, w in timed if a - shift <= TRIAL_FIRST_CUE + 25.0][:2]
                record_for = max(TRIAL_LEN, timed[-1][0] + 6.0) if timed else TRIAL_LEN
                trim = [0.0, 0.0]
            if record_for and trim[0] + trim[1] > record_for - 5:
                return "the parts to ignore are longer than the recording"
            seg = {"id": self.next_id, "kind": kind, "place": place if kind == "teach" else None,
                   "activity": act if kind == "teach" else ("empty" if req.get("empty") else None),
                   "people": people if kind == "teach" else ("0" if req.get("empty") else None),
                   "mark": str(req.get("mark") or "")[:20], "note": str(req.get("note") or "")[:200],
                   "doors": self.args.doors, "cues": cues, "record_for": record_for, "trim": trim,
                   "person": " ".join(str(req.get("person") or self.person).split())[:30] or self.person,
                   "mark_dist": dict(((self.site_info.get("marks") or {}).get(str(req.get("mark") or "")[:20]) or {}).get("dist_m") or {}),
                   "model_site": (self.model or {}).get("site") if kind == "test" else None,
                   "deleted": False, "baseline_id": self.base_id, "windows": [], "preds": [], "truth": None}
            if kind == "baseline":
                seg["activity"] = "empty" if req.get("empty") else "still"
            seg["nearest_board"], seg["proximity"] = mark_proximity(seg["mark_dist"])
            if plan_step:                 # the step guide: the sheet's step this recording was started for
                seg["plan_step"] = plan_step
            if timed:                     # ... and its timed actions: [seconds from the start, words]; what was played
                seg["timed_cues"] = timed
                seg["timed_cue_mode"] = "tone" if req.get("timed_cue_mode") == "tone" else "words"
                seg["timed_cues_played"] = []
            self.next_id += 1
            delay = self._secs(req.get("delay"), 300.0)
            if self.trial:
                delay = min(delay, TRIAL_DELAY)
            seg["start_at"] = time.monotonic() + delay
            seg["delay"] = delay
            self.pending = seg
        what = self.describe(seg)
        timer = f", records for {fmt_dur(record_for)} and stops by itself" if record_for else ", stop it with STOP"
        if delay:
            self.cue("wait", f"{self.spoken(seg)}. Recording starts in {spoken_dur(delay)}.", seg)
            return f"{what}: starts in {delay:g} s{timer}"
        self.tick()
        return f"{what}: started{timer}"

    def spoken(self, seg: dict) -> str:
        if seg["kind"] == "baseline":
            return "Baseline. Leave the house" if seg["activity"] == "empty" else "Baseline. Keep still"
        if seg["kind"] == "test":
            return "Blind test"
        if seg["place"] and seg["activity"] != "empty":
            return f"Go to {seg['place']}, {seg['activity']}"
        return "Teach"

    def describe(self, seg: dict) -> str:
        if seg["kind"] == "baseline":
            return f"#{seg['id']} baseline ({'house empty' if seg['activity'] == 'empty' else 'everyone still'})"
        if seg["kind"] == "test":
            return f"#{seg['id']} blind test"
        bits = [seg["place"] or "", seg["activity"] or "", f"{seg['people']} people" if seg["people"] else ""]
        return f"#{seg['id']} teach: " + ", ".join(b for b in bits if b)

    def _begin(self, seg: dict, t_start: float | None = None) -> None:
        seg["t_start"] = self.data_time if t_start is None else t_start
        if t_start is None:
            seg["start_wall"] = now_hms()
        seg["start_mono"] = time.monotonic()
        seg.update(rates={}, motions={}, motions_w={}, acfs={}, slows={}, blocks=[], trace=[], pre=list(self.hist))
        self.active = seg
        self.acc = {}

    def stop(self, by: str = "manual", t_stop: float | None = None) -> str:
        """by: manual (STOP), auto (the timer ran out), or what a reviewed segment recorded."""
        with self.lock:
            if self.review and t_stop is None:
                return "this page is reviewing a recorded session: nothing is running"
            if self.pending and not self.active:
                seg, self.pending = self.pending, None
                cancelled = True
            elif not self.active:
                return "nothing is running"
            else:
                cancelled = False
                seg, self.active = self.active, None
                seg["t_stop"] = self.data_time if t_stop is None else t_stop
                if t_stop is None:
                    seg["stop_wall"] = now_hms()
                seg["stopped_by"] = by
                seg["duration"] = round(seg["t_stop"] - seg["t_start"], 1)
                msg = self._finish(seg)
                self.segments.append(seg)
        if cancelled:
            self.cue("cancel", "Cancelled.", seg)
            return f"{self.describe(seg)}: cancelled before it started"
        if by == "auto":
            self.cue("end_auto", "Finished. You can come back.", seg)
        else:
            self.cue("end", "Stopped.", seg)
        done = "finished after" if by == "auto" else "stopped after"
        self.event("segment", f"{self.describe(seg)} {done} {seg['duration']} s. {msg}", segment=seg["id"])
        return msg

    def _finish(self, seg: dict) -> str:
        q = []
        rates = seg.get("rates", {})
        expected = float(self.board.get("tx_rate_hz") or 100)
        seg["links"] = {}
        for tx in sorted(rates):
            n, first, last = rates[tx]
            span = last - first + 1 if last >= first else n
            r = n / seg["duration"] if seg["duration"] > 0 else 0
            loss = 1 - n / span if span > 0 else 0
            seg["links"][str(tx)] = {"packets": n, "rate": round(r, 1), "loss": round(100 * loss, 1)}
            if 0 < r < 0.8 * expected:
                hint = " (still on firmware 0.3.x?)" if 0.4 * expected < r < 0.6 * expected else ""
                q.append(f"TX{tx} {r:.0f}/s, expected {expected:.0f}{hint}")
            if loss > 0.05:
                q.append(f"TX{tx} lost {100 * loss:.0f} % of packets")
        missing = [tx for tx in ROOMS if tx not in rates]
        if missing:
            q.append("no data from " + ", ".join(f"TX{t}" for t in missing))
        seg["link_checks"] = q
        seg["trim_suggested"] = self._suggest(seg)
        msg = self._evaluate(seg, install=True)
        sug = seg["trim_suggested"]
        if sug and (seg["trim"][0] < sug["start"] or seg["trim"][1] < sug["end"]):
            msg += (f". Someone seems to walk at the edges ({sug['why']}): suggested to ignore the first "
                    f"{sug['start']} s and the last {sug['end']} s (Segments table: use)")
        return msg

    def _span(self, seg: dict) -> tuple[float, float]:
        a, b = seg.get("trim") or [0, 0]
        return seg["t_start"] + a, seg["t_stop"] - b

    def _windows(self, seg: dict) -> list[dict]:
        lo, hi = self._span(seg)
        return [w for w in seg["windows"] if lo <= w["t"] <= hi]

    def _evaluate(self, seg: dict, install: bool = False) -> str:
        """The segment's results on the part that is used (its trim): baseline numbers, teach checks
        or the test's answer. Run when the segment ends and again whenever its trim changes."""
        q = list(seg.get("link_checks", []))
        lo, hi = self._span(seg)
        seg["used"] = round(max(0.0, hi - lo), 1)
        if seg["kind"] == "baseline":
            msg = self._make_baseline(seg, q, lo, hi, install)
        elif seg["kind"] == "test":
            preds = [p for t, p in seg["preds"] if lo <= t <= hi and p]
            seg["pred_counts"] = dict(Counter(preds))
            seg["updates"] = sum(1 for t, p in seg["preds"] if lo <= t <= hi)
            seg["paused_updates"] = sum(1 for t in seg.get("paused_t", []) if lo <= t <= hi)
            if seg["updates"] and seg["paused_updates"] / seg["updates"] > 0.05:
                q.append(f"radio interference: rooms paused {100 * seg['paused_updates'] / seg['updates']:.0f} % of the time")
            top = Counter(preds).most_common(1)
            seg["predicted"] = top[0][0] if top else None
            seg["predicted_share"] = round(top[0][1] / len(preds), 2) if top else 0
            msg = (f"the page said {seg['predicted']} ({100 * seg['predicted_share']:.0f} % of the time): "
                   "now tell it where the person really was") if top else "no motion seen during the test"
        else:
            win = self._windows(seg)
            if len(win) < 10:
                q.append(f"only {len(win)} windows with every link")
            moving = float(np.mean([w["motion_any"] for w in win])) if win else 0.0
            seg["moving_share"] = round(moving, 2)
            if seg["activity"] == "walking" and moving < 0.3:
                q.append(f"motion seen only {100 * moving:.0f} % of the time: this place may be hard to see")
            q += self._link_similarity(seg, win)
            msg = f"{len(win)} windows, motion seen {100 * moving:.0f} % of the time"
        seg["quality"] = q
        return msg + (". Check: " + "; ".join(q) if q else "")

    def _suggest(self, seg: dict) -> dict | None:
        """A trim suggestion when someone seems to walk in at the start or back out at the end."""
        tr = seg.get("pre", []) + seg.get("trace", [])
        if not tr or seg.get("t_stop") is None:
            return None
        txs = sorted({tx for _, d in tr for tx in d})
        if seg["kind"] == "baseline" or not self.base:   # a baseline: its own still level
            still = {}
            for tx in txs:
                v = [d[tx] for t, d in seg.get("trace", []) if tx in d]
                still[tx] = float(np.median(v)) if v else 0.0
        else:
            still = {tx: self.base[tx]["still_median"] for tx in txs if tx in self.base}
        txs = [tx for tx in txs if still.get(tx, 0) > 0]
        if not txs:
            return None
        R = [[d.get(tx, np.nan) / still[tx] for tx in txs] for _, d in tr]
        return find_walks([t for t, _ in tr], R, seg["t_start"], seg["t_stop"])

    def _link_similarity(self, seg: dict, win: list[dict]) -> list[str]:
        """Per segment: how strongly each link reacted (median motion score / its still level) and how
        alike the links' score series were. Across segments: warn when two links react the same way
        in every taught place (they add little: move them apart). TX1 and TX2 1 m apart, 2026-12-19."""
        win = win[2:-1]  # skip the first second and the last window: every link ramps at the edges
        if not self.base or len(win) < 6 or any(tx not in w["raw"] for w in win for tx in self.base):
            return []
        txs = sorted(self.base)
        logm = {tx: np.array([math.log(max(float(w["raw"][tx][0]), 1e-4)) for w in win]) for tx in txs}
        seg["reaction"] = {str(tx): round(float(np.exp(np.median(logm[tx])) / self.base[tx]["still_median"]), 2)
                           for tx in txs}
        notes = []
        for a in range(len(txs)):
            for b in range(a + 1, len(txs)):
                i, j = txs[a], txs[b]
                c = float(np.corrcoef(logm[i], logm[j])[0, 1]) if logm[i].std() > 0 and logm[j].std() > 0 else 0.0
                ri, rj = seg["reaction"][str(i)], seg["reaction"][str(j)]
                if c > 0.9 and abs(math.log(ri / rj)) < math.log(1.25) and max(ri, rj) > 1.2:
                    notes.append(f"TX{i} and TX{j} reacted almost identically here (correlation {c:.2f})")
        # across places taught with this baseline
        by_place: dict[str, list[dict]] = {}
        for s2 in self.segments + ([] if any(x is seg for x in self.segments) else [seg]):
            if s2["kind"] == "teach" and not s2["deleted"] and s2.get("reaction") and s2["baseline_id"] == self.base_id \
                    and s2["activity"] != "empty" and s2["place"]:
                by_place.setdefault(s2["place"], []).append(s2["reaction"])
        similar = []
        for a in range(len(txs)):
            for b in range(a + 1, len(txs)):
                i, j = str(txs[a]), str(txs[b])
                rs_all = [rs for rs in by_place.values() if all(i in r and j in r for r in rs)]
                diffs = [abs(np.mean([math.log(r[i]) for r in rs]) - np.mean([math.log(r[j]) for r in rs])) for rs in rs_all]
                seen = [max(np.mean([r[i] for r in rs]), np.mean([r[j] for r in rs])) > 1.2 for rs in rs_all]
                if len(diffs) >= 2 and all(d < math.log(1.25) for d in diffs) and any(seen):
                    similar.append(f"TX{i} ({BOARDS.get(int(i), '')}) and TX{j} ({BOARDS.get(int(j), '')})")
        if similar:
            self.warnings["similar"] = (" and ".join(similar) + " react the same way in every taught place, so they "
                                        "can't tell those places apart: move them further apart (about 3 m or more).")
        else:
            self.warnings.pop("similar", None)
        return notes

    def _make_baseline(self, seg: dict, q: list, lo: float, hi: float, install: bool) -> str:
        acc: dict[int, list] = {}
        for t, d in seg.get("blocks", []):
            if lo < t <= hi + 1e-6:
                for tx, (sm, n, rs) in d.items():
                    a = acc.setdefault(tx, [np.zeros(107), 0, 0.0])
                    a[0] += sm; a[1] += n; a[2] += rs
        motions = {tx: [m for t, m in v if lo < t <= hi + 1e-6] for tx, v in seg.get("motions", {}).items()}
        motions_w = {w: {tx: [m for t, m in v if lo < t <= hi + 1e-6] for tx, v in d.items()}
                     for w, d in seg.get("motions_w", {}).items()}
        base, info = {}, {}
        for tx, (sm, n, rs) in acc.items():
            ms = motions.get(tx, [])
            if n < 50 or len(ms) < 5:
                continue
            prof = 20 * np.log10(np.maximum(sm / n, 1e-6))
            p95, med = float(np.percentile(ms, 95)), float(np.median(ms))
            thr_w = {}
            for w in WINDOWS:
                v = motions_w.get(w, {}).get(tx, [])
                thr_w[w] = max(K_THR * float(np.percentile(v, 95)), FLOOR) if len(v) >= 5 else max(K_THR * p95, FLOOR)
            base[tx] = {"profile": prof, "rssi": rs / n, "still_median": med,
                        "thr": max(K_THR * p95, FLOOR), "thr_w": thr_w}
            info[str(tx)] = {"still_median": round(med, 4), "p95": round(p95, 4), "threshold": round(base[tx]["thr"], 4),
                             "thresholds_by_window": {str(w): round(v, 4) for w, v in thr_w.items()},
                             "rssi": round(base[tx]["rssi"], 1), "packets": n}
            if p95 > 3 * med:
                q.append(f"movement during the baseline on TX{tx} ({BOARDS.get(tx, '')}): redo it, or trim the moving part")
        if not base:
            q.append("too little data: the baseline was not used")
            return "baseline not usable"
        for tx in base:   # the place model's reference: each link's still slow variation (D-034)
            v = [math.log(max(sv, 1e-6)) for t, sv in seg.get("slows", {}).get(tx, []) if lo < t <= hi + 1e-6]
            base[tx]["slow_med"] = float(np.median(v)) if len(v) >= 20 else None
        base_acf = self._acf_calibration(seg, base, lo, hi)
        seg["acf_thresholds"] = {m: round(c["thr"], 4) for m, c in base_acf.items()}
        if not base_acf:
            q.append("autocorrelation detector not calibrated (baseline too short): the spread rule is used")
        seg["baseline"] = info
        nums = "; ".join(f"TX{t} threshold {v['threshold']}" for t, v in sorted(info.items()))
        if install:   # a new baseline: it is used from now on
            self.base, self.base_id, self.base_seg = base, self.base_id + 1, seg["id"]
            self.base_acf = base_acf
            self.acf_hist.clear()
            seg["baseline_id"] = self.base_id
            self.base_info = {"id": self.base_id, "segment": seg["id"], "time": now_hms(), "links": info,
                              "acf_thresholds": seg["acf_thresholds"]}
            self.warnings.pop("moved", None)
            self.moved_since.clear()
            self.slow_hist.clear()
            if self.model:
                self.model["stale"] = self.model.get("info", {}).get("baseline_id") != self.base_id
            return "baseline in use: " + nums
        if self.base_seg == seg["id"]:   # the baseline in use, trimmed: same id, new numbers
            self.base, self.base_acf = base, base_acf
            self.acf_hist.clear()
            self.base_info = {"id": self.base_id, "segment": seg["id"], "time": now_hms(), "links": info,
                              "acf_thresholds": seg["acf_thresholds"], "trim": seg.get("trim")}
            if self.model and self.model.get("info", {}).get("baseline_id") == self.base_id:
                self.model["stale"] = True
            return "baseline in use updated: " + nums
        return "older baseline (not in use) updated: " + nums

    def _acf_calibration(self, seg: dict, base: dict, lo: float, hi: float) -> dict:
        """Autocorrelation thresholds from the baseline's own 0.5 s steps (D-032): per link its still median
        (stored in base[tx]["acf_med"]), and per Response setting the level that the median-smoothed
        score (the largest link) and each link's own smoothed value almost never reach."""
        out = {}
        txs = sorted(base)
        for w in ACF_WINDOWS:
            for tx in txs:
                v = [a for t, a in seg.get("acfs", {}).get(w, {}).get(tx, []) if lo < t <= hi + 1e-6]
                base[tx].setdefault("acf_med", {})[w] = float(np.median(v)) if len(v) >= 20 else None
        for mode, p in ACF.items():
            w, n = p["win"], max(1, int(round(p["smooth"] / STEP_S)))
            if any(base[tx]["acf_med"].get(w) is None for tx in txs):
                continue
            per = {tx: dict(seg["acfs"][w][tx]) for tx in txs}
            times = sorted(t for t in set().union(*per.values()) if lo < t <= hi + 1e-6)
            D = np.array([[per[tx].get(t, np.nan) - base[tx]["acf_med"][w] for tx in txs] for t in times])
            if len(D) < 20:
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                thr = robust_threshold(rolling_median(np.nanmax(D, 1), n))
                link_thr = {tx: robust_threshold(rolling_median(D[:, i], n)) for i, tx in enumerate(txs)}
            if thr is None or any(v is None for v in link_thr.values()):
                continue
            out[mode] = {"thr": thr, "link_thr": link_thr}
        return out

    def set_trim(self, seg_id: int, start, end) -> str:
        with self.lock:
            s = self._seg(seg_id)
            if s is None:
                return "no such segment"
            a, b = self._secs(start, 3600), self._secs(end, 3600)
            if a + b > (s.get("duration") or 0) - 5:
                return f"that would leave less than 5 s of the {s.get('duration')} s"
            s["trim"] = [round(a, 1), round(b, 1)]
            msg = self._evaluate(s)
            text = f"{self.describe(s)}: ignoring the first {s['trim'][0]:g} s and the last {s['trim'][1]:g} s, " \
                   f"{s['used']:g} of {s['duration']:g} s used. {msg}"
            self._save_edits()
        self.event("segment", text, segment=seg_id)
        return msg

    def use_suggested(self, seg_id: int) -> str:
        s = self._seg(seg_id)
        if s is None or not s.get("trim_suggested"):
            return "no suggestion for that segment"
        sug = s["trim_suggested"]
        return self.set_trim(seg_id, max(sug["start"], s["trim"][0]), max(sug["end"], s["trim"][1]))

    def delete(self, seg_id: int) -> str:
        with self.lock:
            s = self._seg(seg_id)
            if s is None or s["deleted"]:
                return "no such segment"
            s["deleted"] = True
            self._save_edits()
        self.event("segment", f"{self.describe(s)} deleted (kept in the raw file, ignored for training; restore brings it back)")
        return "deleted"

    def restore(self, seg_id: int) -> str:
        with self.lock:
            s = self._seg(seg_id)
            if s is None or not s["deleted"]:
                return "no such deleted segment"
            s["deleted"] = False
            self._save_edits()
        self.event("segment", f"{self.describe(s)} restored")
        return "restored"

    def set_truth(self, seg_id: int, place: str) -> str:
        if place not in PLACES + ["Empty"]:
            return "unknown place"
        with self.lock:
            s = self._seg(seg_id)
            if s is None or s["kind"] != "test":
                return "no such test"
            s["truth"] = place
            ok = s.get("predicted") == place
            self._save_edits()
        self.event("test", f"{self.describe(s)}: truly in {place}; the page said {s.get('predicted')}: "
                           f"{'RIGHT' if ok else 'wrong'}", segment=s["id"])
        return "saved"

    def note(self, text: str) -> str:
        if self.review is not None:
            with self.lock:
                self.review.setdefault("notes", []).append({"time": now_hms(), "text": text})
                self._save_edits()
        self.event("note", text)
        return "noted"

    def _save_edits(self) -> None:
        """Review mode: trims, deletions, restores, truths and notes go to <stamp>_session.edits.json."""
        if not self.review:
            return
        data = {"description": "Edits made while reviewing a recorded session (session.py --review). The "
                               "recording and its sidecar are unchanged; these apply on top of them.",
                "session": self.review["file"], "updated": datetime.now().isoformat(timespec="seconds"),
                "segments": {str(s["id"]): {"trim": s["trim"], "deleted": s["deleted"], "truth": s.get("truth")}
                             for s in self.segments},
                "notes": self.review.get("notes", [])}
        p = self.review["edits_path"]
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n")
        tmp.replace(p)

    # ---- model
    def train(self) -> str:
        with self.lock:
            if self.review and not self.review.get("done"):
                return f"still reading the recording ({100 * self.review.get('progress', 0):.0f} %)"
            if not self.base:
                self.last_train = "not trained: record a baseline first"
                return self.last_train
            txs = sorted(self.base)
            segs = [s for s in self.segments if s["kind"] == "teach" and not s["deleted"]
                    and s["baseline_id"] == self.base_id]
            place_w, act_w = [], []
            for s in segs:
                recent: deque[np.ndarray] = deque(maxlen=PLACE_SMOOTH)
                for w in self._windows(s):
                    if any(tx not in w["raw"] for tx in txs):
                        continue
                    x = np.concatenate([features(w["raw"][tx], self.base[tx]) for tx in txs])
                    pv = place_vector(w["raw"], self.base)
                    if pv is not None:
                        recent.append(pv)
                    if s["place"] and s["activity"] in PLACE_ACTIVITIES and pv is not None and len(recent) >= PLACE_SMOOTH // 2:
                        place_w.append((np.mean(recent, 0), s["place"], s["id"]))
                    if s["activity"]:
                        act_w.append((x, s["activity"], s["id"]))
            out = {"trained_at": datetime.now().isoformat(timespec="seconds"), "baseline_id": self.base_id,
                   "site": self.site, "persons": sorted({s.get("person") or self.person for s in segs}),
                   "place_features": PLACE_FEATURES, "segments": [s["id"] for s in segs],
                   "place_segments": sorted({sid for _, _, sid in place_w}),
                   "activity_segments": sorted({sid for _, _, sid in act_w}),
                   "trims": {str(s["id"]): s["trim"] for s in segs if any(s["trim"])}}
            if self.review:
                out["reviewed"] = self.review["file"]
            model = {"info": out, "stale": False}
            for name, w in (("place", place_w), ("activity", act_w)):
                labels = Counter(l for _, l, _ in w)
                keep = {l for l, n in labels.items() if n >= 10}
                w = [t for t in w if t[1] in keep]
                if len(keep) >= 2:
                    X = np.stack([x for x, _, _ in w])
                    model[name] = LDA().fit(X, [l for _, l, _ in w])
                    out[name] = {"labels": dict(Counter(l for _, l, _ in w)), "check": evaluate(w)}
                elif name == "place" and self.model and self.model.get("place") is not None \
                        and (self.model.get("site") or DEFAULT_SITE) == self.site:
                    # no walking steps to learn rooms from (e.g. only postures taught): keep the room model we have
                    old = self.model.get("info", {})
                    model[name] = self.model["place"]
                    out[name] = {**(old.get("place") or {}), "kept_from": old.get("trained_at"),
                                 "kept_note": f"kept: too few walking steps here to retrain rooms ({dict(labels) or 'none'})"}
                    for k in ("reviewed",):
                        if old.get(k) and not out.get(k):
                            out["place_" + k] = old[k]
                else:
                    model[name] = None
                    out[name] = {"labels": dict(labels), "check": {"method": "none",
                                 "note": "need 2+ labels with 10+ windows each"}}
            if model["place"] is None and model["activity"] is None:
                n_teach = len(segs)
                why = (f"not trained: {n_teach} usable teach segment{'s' if n_teach != 1 else ''} with this baseline "
                       f"({', '.join(f'{k} {v}' for k, v in Counter(l for _, l, _ in place_w).items()) or 'no windows'}); "
                       "teach at least two places (or activities), 10+ s each. Deleted segments and segments from "
                       "an older baseline don't count")
                self.last_train = why
                return why
            self.model = model
            self.model["site"] = self.site
            self.warnings.pop("model_site", None)
            self.last_train = None
            self.model_file.write_text(json.dumps({"info": out,
                                              "place": model["place"].to_json() if model["place"] else None,
                                              "activity": model["activity"].to_json() if model["activity"] else None}))
        summary = []
        for name in ("place", "activity"):
            c = out[name]["check"]
            if out[name].get("kept_from"):
                summary.append(f"{name}: kept from {out[name]['kept_from']} (no walking steps here to retrain it)")
            elif c.get("method") != "none":
                summary.append(f"{name}: {100 * c['accuracy']:.0f} % on held-out data ({c['method']})")
        self.event("model", "trained. " + "; ".join(summary) + f" (saved to {self.model_file.name})")
        return "trained: " + "; ".join(summary)

    def heatmap(self, since: float) -> dict:
        """The live heatmap's new columns: per link, every 4th packet after `since` (about 25 per second at
        100 Hz, at most 10 s), its 107 amplitudes relative to the packet's mean, scaled to 0..255."""
        out = {}
        with self.lock:
            for tx, link in sorted(self.links.items()):
                ts = list(link.t)
                start = max(since, self.data_time - 10.0)
                idx = [i for i, t in enumerate(ts) if t > start and link.seq[i] % 4 == 0]
                amps = list(link.amp)
                out[str(tx)] = {"label": f"{BOARDS.get(tx, '')}, {ROOMS.get(tx, '')}'s door",
                                "a": [np.clip(np.rint(amps[i] * 100), 0, 255).astype(int).tolist() for i in idx]}
            return {"now": self.data_time, "links": out}

    def metrics_report(self) -> tuple[str, list[list]]:
        """Markdown and CSV rows: blind tests (per test and per step) and the room model's honest check."""
        with self.lock:
            side = {"raw_file": (self.rec.path.name if self.rec else (self.review or {}).get("file", "session")),
                    "site": self.site,
                    "segments": [{k: s.get(k) for k in ("id", "kind", "deleted", "truth", "predicted", "pred_counts",
                                                        "predicted_share", "model_site", "person", "start_wall",
                                                        "duration", "quality", "updates", "paused_updates")}
                                 for s in self.segments]}
            info = self.model["info"] if self.model else None
        return M.session_report(side, info)

    def metrics_summary(self) -> dict:
        tests = [s for s in self.segments if s["kind"] == "test" and not s["deleted"] and s.get("truth")]
        pt = M.from_pairs([(s["truth"], s.get("predicted") or "nothing") for s in tests]) if tests else None
        chk = ((self.model or {}).get("info", {}).get("place") or {}).get("check") or {}
        hs = chk.get("pairs_summary") or {}
        return {"tests": None if not pt else {"n": pt["n"], "accuracy": pt["accuracy"], "macro_f1": pt["macro_f1"],
                                               "per_class": pt["per_class"]},
                "honest": None if not hs else {"method": chk.get("method"), "accuracy": hs.get("accuracy"),
                                               "macro_f1": hs.get("macro_f1"), "walks_right": chk.get("segments_right"),
                                               "per_class": hs.get("per_class")}}

    def use_model_live(self) -> str:
        """Review: copy the model trained here to the live page's model file (the old one is kept as .prev)."""
        if not self.review:
            return "only from a review"
        if not self.model or not self.model_file.exists():
            return "train a model here first"
        if MODEL_FILE.exists():
            MODEL_FILE.replace(MODEL_FILE.with_name("model.prev.json"))
        MODEL_FILE.write_text(self.model_file.read_text())
        self.event("model", f"copied to {MODEL_FILE.name}: restart the live page, record a baseline, and it names rooms")
        return "copied: restart the live page (Ctrl+C, tools/session.sh), record a baseline, then it names rooms"

    def clear_model(self) -> str:
        with self.lock:
            self.model = None
            self.warnings.pop("model_site", None)
            try:
                self.model_file.unlink()
            except OSError:
                pass
        self.event("model", "model cleared: rooms named by nearest door again")
        return "cleared"

    # ---- the update, every RESPONSE[...]["tick"] seconds of data time
    def set_response(self, mode: str) -> str:
        if mode not in RESPONSE:
            return "unknown response setting"
        with self.lock:
            self.response = mode
            self.votes.clear(); self.place_probs.clear(); self.act_probs.clear(); self.acf_hist.clear()
        self.event("settings", f"response set to {mode}: motion window {RESPONSE[mode]['win']} s, "
                               f"room evidence pooled over {RESPONSE[mode]['smooth']} s")
        return f"response: {mode}"

    def _battery_watch(self, minute: int) -> None:
        """Warn when a link's RSSI slides down gradually over 20 minutes (per-minute medians: at least 6 dB
        lower, no jump bigger than 4 dB between minutes, mostly falling): a running-down cell, not a
        person or a door, which change it in steps."""
        for tx, mins in self.rssi_min.items():
            for m in [m for m in mins if m < minute - 40]:
                del mins[m]
            seq = [float(np.median(mins[m])) for m in range(minute - 20, minute) if m in mins and len(mins[m]) > 100]
            key = f"slide{tx}"
            if len(seq) < 18:
                continue
            d = np.diff(seq)
            drop = float(np.median(seq[:5]) - np.median(seq[-5:]))
            if drop >= 6 and np.max(np.abs(d)) <= 4 and np.mean(d <= 0) >= 0.7:
                self.warnings[key] = (f"TX{tx} ({BOARDS.get(tx, '')})'s signal slid slowly from {seq[0]:.0f} to {seq[-1]:.0f} dBm "
                                      "over 20 min: its cell may be running down. Swap in a charged cell, then record a new baseline.")
            elif drop < 3:
                self.warnings.pop(key, None)

    def save_mark(self, req: dict) -> str:
        """A floor mark of this site with its measured distances (m) to each board, kept in
        phase1/sites/<site>.json so later sessions and the export use it."""
        name = " ".join(str(req.get("name") or "").split())[:20]
        if not name:
            return "give the mark a name, e.g. A-door"
        dist = {}
        for b in BOARD_NAMES:
            v = (req.get("dist") or {}).get(b)
            if v in (None, ""):
                continue
            try:
                x = float(v)
            except (TypeError, ValueError):
                return f"distance to {b} is not a number"
            if not 0 <= x <= 50:
                return f"distance to {b} should be in metres (0 to 50)"
            dist[b] = round(x, 2)
        if not dist:
            return "enter the distance to at least one board"
        room = req.get("room") if req.get("room") in PLACES else None
        with self.lock:
            marks = self.site_info.setdefault("marks", {})
            marks[name] = {"room": room, "dist_m": dist, "saved": datetime.now().isoformat(timespec="seconds")}
            if not self.review:
                path = SITES_DIR / f"{self.site}.json"
                try:
                    data = json.loads(path.read_text()) if path.exists() else {"id": self.site}
                except (OSError, ValueError):
                    data = {"id": self.site}
                data.setdefault("marks", {})[name] = marks[name]
                path.write_text(json.dumps(data, indent=2) + "\n")
        near, prox = mark_proximity(dist)
        self.event("mark", f"floor mark {name} ({room or 'no room'}): " + ", ".join(f"{b} {v:g} m" for b, v in dist.items())
                   + (f"; nearest {near}, {prox}" if near else ""))
        return f"mark {name} saved: nearest {near} ({prox})"

    def set_loss_guard(self, on: bool) -> str:
        with self.lock:
            self.loss_guard = bool(on)
            if not on:
                self.lossy = {}
                self.warnings.pop("interference", None)
        self.event("settings", f"interference guard {'on' if on else 'off'}")
        return f"interference guard {'on' if on else 'off'}"

    def set_detector(self, mode: str) -> str:
        if mode not in DETECTORS:
            return "unknown detector"
        with self.lock:
            self.detector = mode
            self.acf_hist.clear()
        self.event("settings", f"motion detector: {DETECTORS[mode]}")
        return f"detector: {DETECTORS[mode]}"

    def _note(self, what: str, value) -> None:
        if len(self.transitions) < 100000:
            self.transitions.append((self.data_time, what, value))

    def tick(self) -> None:
        started, auto = None, False
        with self.lock:
            now_wall = time.monotonic()
            if self.pending and now_wall >= self.pending["start_at"]:
                started, self.pending = self.pending, None
                self._begin(started)
            t = self.data_time
            R = RESPONSE[self.response]
            # 1. motion state, every tick: the amplitude-spread rule on any link (fast, for strong motion)
            # and, unless switched off, the autocorrelation detector over the three links (D-032)
            lossy = {}
            if self.loss_guard and self.base:                     # D-036: interference guard
                for tx, link in self.links.items():
                    if tx in self.base:
                        loss = link_loss(link, t)
                        if loss is None:
                            continue
                        if loss > LOSS_ON:
                            self.lossy_until[tx] = t + LOSS_HOLD
                        if loss > LOSS_ON or (tx in self.lossy and (loss > LOSS_OFF or t < self.lossy_until.get(tx, 0))):
                            lossy[tx] = loss
            if lossy:
                self._clear_since = None
                text = ("Radio interference on " + ", ".join(f"TX{tx} ({BOARDS.get(tx, '')}, {100 * v:.0f} % lost)"
                                                             for tx, v in sorted(lossy.items()))
                        + (": results paused" if len(lossy) >= 2 else ": room naming paused, motion from the other links"))
                if not getattr(self, "_interf_on", False):          # log the start of a period, not every flicker
                    self._interf_on, self._interference_note = True, text
                self._interference_text = text
            elif getattr(self, "_interf_on", False):
                self._clear_since = self._clear_since or t
                if t - self._clear_since >= 10:
                    self._interf_on, self._interference_note = False, "radio interference over (clear for 10 s): results back"
            self.lossy = lossy
            if lossy:
                self.warnings["interference"] = self._interference_text
            else:
                self.warnings.pop("interference", None)
            all_paused = len(lossy) >= 2
            zr, za = {}, {}
            if self.base and not all_paused:
                for tx, link in self.links.items():
                    if tx in lossy:
                        continue
                    if tx in self.base and link.t and t - link.t[-1] < 1.5:
                        m = fast_score(link, t, R["win"])
                        if m is not None:
                            zr[tx] = m / self.base[tx]["thr_w"].get(R["win"], self.base[tx]["thr"])
            z_acf = 0.0
            cal = self.base_acf.get(self.response) if self.detector == "acf" and self.base and not all_paused else None
            if cal:
                p = ACF[self.response]
                d = {}
                for tx, link in self.links.items():
                    med = self.base.get(tx, {}).get("acf_med", {}).get(p["win"])
                    if tx in lossy:
                        continue
                    if med is not None and link.t and t - link.t[-1] < 1.5:
                        a = link_acf(link, t, p["win"])
                        if a is not None:
                            d[tx] = a - med
                self.acf_hist.append((t, d))
                while self.acf_hist and t - self.acf_hist[0][0] > p["smooth"] - 1e-6 and len(self.acf_hist) > 1:
                    self.acf_hist.popleft()
                combs = [max(v.values()) for _, v in self.acf_hist if v]
                if combs:
                    z_acf = float(np.median(combs)) / cal["thr"]
                for tx in d:
                    vals = [v[tx] for _, v in self.acf_hist if tx in v]
                    za[tx] = float(np.median(vals)) / cal["link_thr"][tx]
            z = {tx: max(zr.get(tx, 0.0), za.get(tx, 0.0)) for tx in set(zr) | set(za)}
            zmax = max(max(zr.values(), default=0.0), z_acf)
            if zmax >= 0.7:
                self.last_active = t
            ended = None
            if z and not self.motion and zmax > 1.0:
                self.motion = True
                self.motion_place = None
                self.votes.clear()
                self._note("motion", True)
            elif self.motion and (not z or t - self.last_active > R["hold"]):
                self.motion = False
                ended = self.motion_place
                self._note("motion", False)
            # 2. model features and the slow checks, every STEP_S
            feat_step = t >= self.next_feat_t
            motions, rssis = {}, {}
            if feat_step:
                self.next_feat_t = self.next_feat_t + STEP_S if self.next_feat_t > t - STEP_S else t + STEP_S
                raws = {}
                for tx, link in self.links.items():
                    raw, m, r = link_raw(link, t)
                    if m is not None:
                        motions[tx], rssis[tx] = m, r
                    if raw is not None:
                        raws[tx] = raw
                self.raws = raws
                self.feats = {tx: features(raws[tx], self.base[tx]) for tx in raws if self.base and tx in self.base}
                self.hist.append((t, dict(motions)))
                while self.hist and t - self.hist[0][0] > PRE_S:
                    self.hist.popleft()
                if int(t) % 60 < STEP_S * 2:        # once a minute: is a link's signal sliding slowly?
                    self._battery_watch(int(t // 60))
                if self.base:  # board moved? RSSI more than 10 dB from the baseline for 20 s (D-029)
                    for tx, r in rssis.items():
                        if tx in self.base and abs(r - self.base[tx]["rssi"]) > 10:
                            self.moved_since.setdefault(tx, t)
                        else:
                            self.moved_since.pop(tx, None)
                    moved = [tx for tx, t0 in self.moved_since.items() if t - t0 > 20]
                    if moved:
                        self.warnings["moved"] = ("Signal changed a lot on " + ", ".join(
                            f"TX{tx} ({BOARDS.get(tx, '')}, {rssis[tx]:.0f} dBm, baseline {self.base[tx]['rssi']:.0f})"
                            for tx in moved if tx in rssis) + ": did a board move? Record a new baseline.")
            full = bool(self.base) and len(self.feats) == len(self.base) and set(self.feats) == set(self.base)
            if feat_step and full:
                pv = place_vector(self.raws, self.base)
                if pv is not None:
                    self.slow_hist.append(pv)
            usable = {}
            if full and self.model:
                usable["place"] = self.model.get("place") is not None    # slow3: fine with any baseline (D-034)
                usable["activity"] = self.model.get("activity") is not None and not self.model.get("stale")
            use_model = any(usable.values())
            method = "model" if usable.get("place") else "nearest door"
            if use_model and feat_step:
                xs = {"activity": np.concatenate([self.feats[tx] for tx in sorted(self.feats)]),
                      "place": np.mean(self.slow_hist, 0) if len(self.slow_hist) >= PLACE_SMOOTH // 2 else None}
                self.model_live = {}
                for name in ("place", "activity"):
                    m = self.model.get(name)
                    x = xs[name]
                    if not usable.get(name) or m is None or x is None or len(x) != len(m.mu_x):
                        continue
                    p, dist = m.proba(x)
                    q = self.place_probs if name == "place" else self.act_probs
                    q.append((t, p[0]))
                    while q and t - q[0][0] > R["smooth"] - 1e-6 and len(q) > 1:
                        q.popleft()
                    pm = np.mean([v for _, v in q], 0)
                    i = int(pm.argmax())
                    ok = dist[0] < 1.5 * m.d99 and (pm[i] >= 0.6 or (len(q) == 1 and pm[i] >= 0.75))
                    self.model_live[name] = (m.classes[i] if ok else "unknown", float(pm[i]))
            place, place_p = self.model_live.get("place", (None, None)) if usable.get("place") else (None, None)
            act, act_p = self.model_live.get("activity", (None, None)) if use_model else (None, None)
            # 3. the room while motion lasts: show it as soon as the evidence is clear
            if self.motion:
                if usable.get("place"):
                    est, margin = (place if place not in (None, "unknown", "Empty") else None), 2.0
                elif z:
                    top = max(z, key=z.get)
                    rest = sorted((v for k, v in z.items() if k != top), reverse=True)
                    margin = z[top] / max(rest[0], 1e-6) if rest else 9.0
                    if len(z) >= 3 and min(z.values()) >= 1.0 and min(z.values()) >= 0.6 * z[top]:
                        est = "Hallway / entrance"
                    else:
                        est = ROOMS.get(top, f"TX{top}")
                else:
                    est, margin = None, 0.0
                if est:
                    self.votes.append((t, est, margin))
                while self.votes and t - self.votes[0][0] > R["smooth"]:
                    self.votes.popleft()
                if self.votes:
                    counts = Counter(v[1] for v in self.votes)
                    lead, n = counts.most_common(1)[0]
                    share = n / len(self.votes)
                    clear_now = est == lead and margin >= 1.5
                    if self.motion_place is None and (clear_now or (n >= 2 and share >= 0.6)):
                        self.motion_place = lead
                        self._note("place", lead)
                    elif self.motion_place and lead != self.motion_place and n >= 2 and share >= 0.6:
                        self.motion_place = lead
                        self._note("place", lead)
            if ended:
                self.last_seen = {"place": ended, "time": now_hms()}
                self.votes.clear()
            shown = self.motion_place if self.motion and not lossy else None   # a room only while motion is seen (D-034)
                                                                                 # and no link is lossy (D-036)
            self.live = {"motion": self.motion, "zmax": zmax, "z": z, "place": place, "place_p": place_p,
                         "activity": act, "activity_p": act_p, "method": method, "shown_place": shown,
                         "response": self.response, "z_acf": round(z_acf, 2),
                         "interference": {str(tx): round(v, 2) for tx, v in lossy.items()}, "paused": all_paused,
                         "z_rule": round(max(zr.values(), default=0.0), 2),
                         "detector": self.detector if cal or self.detector == "rule" else "rule (no calibration yet)"}
            # 4. segment bookkeeping
            seg = self.active
            if seg:
                if feat_step:
                    seg["trace"].append((t, dict(motions)))
                    if seg["kind"] == "baseline":
                        seg["blocks"].append((t, {tx: (a[0].copy(), a[1], a[2]) for tx, a in self.acc.items()}))
                        self.acc = {}
                        for tx, m in motions.items():
                            seg["motions"].setdefault(tx, []).append((t, m))
                        for w in WINDOWS:
                            for tx, link in self.links.items():
                                m = fast_score(link, t, w)
                                if m is not None:
                                    seg["motions_w"].setdefault(w, {}).setdefault(tx, []).append((t, m))
                        for w in ACF_WINDOWS:
                            for tx, link in self.links.items():
                                a = link_acf(link, t, w)
                                if a is not None:
                                    seg["acfs"].setdefault(w, {}).setdefault(tx, []).append((t, a))
                        for tx, raw in self.raws.items():
                            seg["slows"].setdefault(tx, []).append((t, float(raw[117])))
                    elif full:
                        seg["windows"].append({"t": t, "raw": {tx: self.raws[tx] for tx in self.base},
                                               "motion_any": bool(self.motion)})
                if seg["kind"] == "test":
                    seg["preds"].append((t, shown))
                    if lossy:
                        seg.setdefault("paused_t", []).append(t)
                rf = seg.get("record_for")
                if rf and not self.review and (t - seg["t_start"] >= rf or
                                               (self.wall_fallback and now_wall - seg["start_mono"] >= rf + 3)):
                    auto = True
        note, self._interference_note = getattr(self, "_interference_note", None), None
        if note:
            self.event("interference", note)
        if started:
            rf = started.get("record_for")
            self.cue("start", "Recording" + (f" for {spoken_dur(rf)}." if rf else "."), started)
            if started.get("timed_cues"):
                threading.Thread(target=self._timed_cues, args=(started,), daemon=True).start()
            self.event("segment", f"{self.describe(started)} started" +
                       (f", stops by itself after {fmt_dur(rf)}" if rf else ""), segment=started["id"])
        if auto:
            self.stop(by="auto")

    # ---- review: rebuild a recorded session from its raw stream
    def rebuild(self, side: dict, raw_path: Path, edits: dict) -> None:
        """Feed a recorded session's raw stream through the same code, starting and stopping its
        segments at their recorded times; the saved edits (trims, deletions, truths) are applied."""
        plan = []
        for s in side.get("segments", []):
            if s.get("t_start") is None or s.get("t_stop") is None:
                continue
            e = (edits.get("segments") or {}).get(str(s["id"]), {})
            seg = {k: s.get(k) for k in ("id", "kind", "place", "activity", "people", "mark", "note", "doors",
                                         "start_wall", "stop_wall", "record_for", "stopped_by")}
            seg["cues"] = s.get("cues") or ("voice" if s.get("say") else "off")
            seg["deleted"] = bool(e.get("deleted", s.get("deleted", False)))
            seg["trim"] = list(e.get("trim") or s.get("trim") or [0, 0])
            seg["truth"] = e.get("truth", s.get("truth"))
            seg["predicted_live"] = s.get("predicted")
            seg["person"] = s.get("person") or side.get("person") or DEFAULT_PERSON
            seg["model_site"] = s.get("model_site")
            seg.update(windows=[], preds=[], baseline_id=0)
            plan.append((float(s["t_start"]), float(s["t_stop"]), seg))
        plan.sort(key=lambda p: p[0])
        self.review["segments_planned"] = len(plan)
        size = max(1, raw_path.stat().st_size)
        done, i, next_tick, skipping = 0, 0, 0.0, True
        with open(raw_path, encoding="ascii", errors="replace") as fh:
            for line in fh:
                done += len(line)
                if i >= len(plan) and self.active is None:
                    break
                if line[0] == "#":
                    continue
                ts, _, text = line.partition(" ")
                try:
                    t = float(ts)
                except ValueError:
                    continue
                if self.active is None and t < plan[i][0] - PRE_S - LONG_S - 1:
                    skipping = True             # far from every segment: not needed
                    self.review["progress"] = done / size
                    continue
                if skipping:                # data were skipped: start the links fresh (no stale history)
                    self.links = {}
                self.add_line(t, text.strip())
                if skipping:
                    next_tick, skipping = self.data_time, False
                while self.data_time >= next_tick:
                    if self.active is None and i < len(plan) and plan[i][0] <= self.data_time:
                        t0, t1, seg = plan[i]
                        i += 1
                        seg["baseline_id"] = self.base_id
                        self.next_id = max(self.next_id, seg["id"] + 1)
                        self._begin(seg, t0)
                        self._t_stop = t1
                    self.tick()
                    if self.active is not None and self.data_time >= self._t_stop:
                        self.stop(by=self.active.get("stopped_by") or "manual", t_stop=self._t_stop)
                    next_tick += REVIEW_TICK
                self.review["progress"] = done / size
        if self.active is not None:
            self.stop(by=self.active.get("stopped_by") or "manual", t_stop=min(self._t_stop, self.data_time))
        summary = self.review_summary()
        moved = self.warnings.pop("moved", None)       # a live warning: here only a remark on the recording
        if moved:
            summary.append("While recording, the page would have warned: " + moved.replace(" Record a new baseline.", ""))
        self.review.update(progress=1.0, done=True, summary=summary)
        for line in self.review["summary"]:
            self.log("REVIEW: " + line)

    def verdict(self, s: dict) -> str:
        sug = s.get("trim_suggested") or {"start": 0, "end": 0}
        a, b = max(sug["start"], s["trim"][0]), max(sug["end"], s["trim"][1])
        keep = (s.get("duration") or 0) - a - b
        need = 30 if s["kind"] == "baseline" else 20
        if any(q.startswith("no data from") for q in s.get("link_checks", [])):
            return "not usable: a transmitter is missing"
        if keep < need:
            return f"not usable: only {keep:.0f} s would be left"
        return f"usable: {keep:.0f} s after ignoring the first {a:g} s and the last {b:g} s"

    def review_summary(self) -> list[str]:
        out = []
        for s in self.segments:
            sug = s.get("trim_suggested")
            what = self.describe(s) + (" [deleted]" if s["deleted"] else "")
            seen = f"walking seen ({sug['why']}): suggested trim {sug['start']} s / {sug['end']} s" if sug \
                else "no walking seen at the edges"
            out.append(f"{what}, {s.get('duration')} s: {seen}; {self.verdict(s)}")
        return out

    # ---- page state
    def snapshot(self) -> dict:
        with self.lock:
            now_wall = time.monotonic()
            t = self.data_time
            links = []
            for tx in sorted(set(ROOMS) | set(self.links)):
                h = self.links[tx].health(t) if tx in self.links else {"rate": 0, "loss": 0, "rssi": None}
                fresh = tx in self.links and self.links[tx].t and t - self.links[tx].t[-1] < 1.5
                links.append({"tx": tx, "board": BOARDS.get(tx, ""), "room": ROOMS.get(tx, ""),
                              "rate": round(h["rate"] if fresh else 0, 1), "loss": round(100 * h["loss"], 1),
                              "rssi": h["rssi"], "z": round(self.live.get("z", {}).get(tx, 0), 2) if self.base else None})
            seg = None if self.review else self.active
            pend = self.pending
            tests = [s for s in self.segments if s["kind"] == "test" and not s["deleted"]]
            scored = [s for s in tests if s["truth"]]
            act = None
            if seg:
                el = t - seg["t_start"]
                rf = seg.get("record_for")
                act = {"id": seg["id"], "what": self.describe(seg), "kind": seg["kind"], "elapsed": round(el, 1),
                       "windows": len(seg["windows"]), "record_for": rf,
                       "left": round(max(0.0, rf - el), 1) if rf else None, "cues": seg.get("cues"),
                       "plan_step": seg.get("plan_step"), "timed_cues": seg.get("timed_cues"),
                       "timed_cue_mode": seg.get("timed_cue_mode"), "cues_played": len(seg.get("timed_cues_played") or [])}
            rv = None
            if self.review:
                rv = {k: self.review.get(k) for k in ("file", "edits", "model_file", "done", "summary", "segments_planned")}
                rv["progress"] = round(100 * self.review.get("progress", 0))
            return {
                "rx_alive": now_wall - self.last_line < 3, "links": links, "board": self.board.get("ver"),
                "tx_rate": self.board.get("tx_rate_hz"), "bad_lines": self.bad_lines,
                "baseline": self.base_info or None, "warnings": list(self.warnings.values()),
                "live": {k: v for k, v in self.live.items() if k != "z"}, "last_seen": self.last_seen,
                "active": act,
                "pending": None if not pend else {"what": self.describe(pend), "in": round(pend["start_at"] - now_wall, 1),
                                                  "record_for": pend.get("record_for"), "plan_step": pend.get("plan_step")},
                "segments": [{k: s.get(k) for k in ("id", "kind", "place", "activity", "people", "mark", "note", "proximity",
                                                    "nearest_board",
                                                    "start_wall", "duration", "quality", "deleted", "predicted",
                                                    "predicted_share", "truth", "baseline_id", "moving_share", "trim",
                                                    "trim_suggested", "used", "record_for", "stopped_by", "plan_step", "links")}
                             for s in reversed(self.segments)],
                "model": None if not self.model else {"info": self.model["info"], "stale": self.model.get("stale", False)},
                "score": {"tests": len(tests), "scored": len(scored),
                          "right": sum(1 for s in scored if s.get("predicted") == s["truth"])},
                "events": list(self.events)[:20], "doors": self.args.doors, "places": PLACES,
                "activities": ACTIVITIES, "people": PEOPLE, "base_id": self.base_id,
                "data_time": t, "response": self.response, "responses": list(RESPONSE),
                "review": rv, "volume": self.volume, "mute": self.mute, "detector": self.detector,
                "loss_guard": self.loss_guard,
                "marks": {k: {**v, "nearest": mark_proximity(v.get("dist_m"))[0], "proximity": mark_proximity(v.get("dist_m"))[1]}
                          for k, v in (self.site_info.get("marks") or {}).items()},
                "replay": getattr(self.args, "replay_name", None),
                "metrics": self.metrics_summary(),
                "site": self.site, "site_name": self.site_info.get("name"), "person": self.person,
                "model_site": (self.model or {}).get("site"),
                "detectors": DETECTORS, "last_train": self.last_train,
                "defaults": {"record_for": RECORD_FOR, "delay": START_DELAY, "cues": "off" if self.mute else "loud"},
                "guide": (self.guide or {}).get("plan"), "trial": self.trial,
            }

    def sidecar(self) -> dict:
        skip = ("windows", "preds", "paused_t", "motions", "motions_w", "acfs", "slows", "rates", "first_seq", "trace", "pre", "blocks",
                "start_at", "start_mono", "link_checks")
        with self.lock:
            segs = []
            for s in self.segments:
                d = {k: v for k, v in s.items() if k not in skip}
                d["windows"] = len(s["windows"])
                segs.append(d)
            return {"site": self.site, "site_info": self.site_info, "person": self.person,
                    "board_banner": dict(self.board), "baseline": self.base_info, "segments": segs,
                    "model": self.model["info"] if self.model else None, "events": list(self.events)}


# ---------------------------------------------------------------- recorder and log

class Recorder:
    def __init__(self, data_dir: Path, stamp: str):
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / f"{stamp}_session.csi.txt"
        self.sidecar = data_dir / f"{stamp}_session.json"
        self.file = open(self.path, "a", encoding="ascii", errors="replace")
        self.lock = threading.Lock()
        self.lines = 0
        self.file.write(f"# {time.time():.3f} START session raw serial stream; '<unix time> <line>' as received\n")

    def line(self, t, text):
        with self.lock:
            self.file.write(f"{t:.3f} {text}\n"); self.lines += 1

    def mark(self, kind, text):
        with self.lock:
            self.file.write(f"# {time.time():.3f} {kind} {text}\n")

    def flush(self):
        with self.lock:
            self.file.flush()


class RunLog:
    def __init__(self, log_dir: Path, stamp: str, rec: Recorder | None, prefix: str = "session"):
        log_dir.mkdir(parents=True, exist_ok=True)
        self.path = log_dir / f"{prefix}_{stamp}.log"
        self.file = open(self.path, "a", buffering=1, encoding="utf-8")
        self.lock = threading.Lock()
        self.rec = rec

    def __call__(self, msg: str):
        line = f"{datetime.now():%H:%M:%S}  {msg}"
        with self.lock:
            print(line, flush=True)
            self.file.write(line + "\n")
        if self.rec:
            self.rec.mark("LOG", msg)


def git_state() -> dict:
    try:
        c = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5).stdout.strip()
        d = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True, timeout=5).stdout.strip()
        return {"commit": c or None, "dirty": bool(d)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}


def load_guide(name: str) -> tuple[dict, Path]:
    """The step guide's plan: a name in phase1/plans, a file, or "latest" (the newest plan there)."""
    p = Path(name)
    if name == "latest":
        found = sorted(PLANS_DIR.glob("*.json"))
        if not found:
            sys.exit(f"--guide: no step plan in {PLANS_DIR} (make one with phase1/session/guide_plan.py)")
        p = found[-1]
    elif not p.is_file():
        p = PLANS_DIR / (name if name.endswith(".json") else name + ".json")
    if not p.is_file():
        sys.exit(f"--guide: no step plan {name!r} (looked in {PLANS_DIR})")
    try:
        g = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"--guide: {p.name} cannot be read: {e}")
    if not isinstance(g, dict) or not isinstance(g.get("items"), list) or not g["items"]:
        sys.exit(f"--guide: {p.name} is not a step plan")
    return g, p


# ---------------------------------------------------------------- input threads

def serial_reader(port_arg, sess: Session, log, rec, reset: bool):
    first, waiting = True, ""
    while True:
        ports = [port_arg] if port_arg else sorted(glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.wchusbserial*"))
        if len(ports) != 1 or not os.path.exists(ports[0]):
            msg = "waiting for the RX (pink) to be plugged in" if not ports or not os.path.exists(ports[0]) \
                else f"several USB serial ports {ports}: restart with --port"
            if msg != waiting:
                log(msg); waiting = msg
            time.sleep(2)
            continue
        waiting, port = "", ports[0]
        try:
            ser = serial.Serial()
            ser.port, ser.baudrate, ser.timeout = port, BAUD, 0.2
            ser.dtr = ser.rts = False
            ser.open()
            if reset and first:
                ser.rts = True; time.sleep(0.1); ser.rts = False
                log("RX rebooted to log its boot banner; data starts in ~4 s")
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
                    sess.add_line(t, line)
        except (serial.SerialException, OSError) as e:
            log(f"serial: {e}; retrying in 2 s")
            time.sleep(2)


def replay_reader(path: Path, speed: float, sess: Session, log):
    """Feed a recorded .csi.txt ('<unix time> <line>') at speed x real time; the page sees the recorded times."""
    log(f"replay: {path.name} at {speed:g}x")
    first_t, wall0 = None, time.monotonic()
    with open(path, encoding="ascii", errors="replace") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            t_str, _, text = line.partition(" ")
            try:
                t = float(t_str)
            except ValueError:
                continue
            if first_t is None:
                first_t = t
            wait = wall0 + (t - first_t) / speed - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            sess.add_line(t, text.strip())
    log("replay: end of file")


def ticker(sess: Session, write_sidecar, speed: float = 1.0):
    """Update every RESPONSE tick of data time (faster in a sped-up replay)."""
    last_side = 0.0
    while True:
        sess.tick()
        if time.monotonic() - last_side > 10:
            write_sidecar(); last_side = time.monotonic()
        time.sleep(RESPONSE[sess.response]["tick"] / max(speed, 1.0))


def volume_watcher(sess: Session):
    while True:
        sess.volume = mac_volume()
        time.sleep(20)


# ---------------------------------------------------------------- web page

PAGE = (HERE / "page.html").read_text(encoding="utf-8") if (HERE / "page.html").exists() else "<p>page.html missing</p>"
HEATMAP = (HERE / "heatmap.html").read_text(encoding="utf-8") if (HERE / "heatmap.html").exists() else "<p>heatmap.html missing</p>"


def make_handler(sess: Session, log):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, code: int, obj) -> None:
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/heatmap":
                page = HEATMAP.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            elif self.path.startswith("/heatmap.json"):
                try:
                    since = float(self.path.split("since=", 1)[1]) if "since=" in self.path else 0.0
                except ValueError:
                    since = 0.0
                self._json(200, sess.heatmap(since))
            elif self.path == "/":
                page = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            elif self.path == "/state":
                self._json(200, sess.snapshot())
            elif self.path == "/guide.json":     # the step guide's plan (--guide), or null: the page then shows no guide
                self._json(200, {"plan": sess.guide, "trial": sess.trial,
                                 "saved_in": str(sess.rec.path.parent) if sess.rec else None} if sess.guide else None)
            elif self.path in ("/metrics.md", "/metrics.csv"):
                md, rows = sess.metrics_report()
                if self.path.endswith(".md"):
                    body, ctype = md.encode(), "text/markdown; charset=utf-8"
                else:
                    lines = ["report,class_or_truth,precision_or_said,recall_or_count,f1,support"]
                    lines += [",".join("" if v is None else (f"{v:.4f}" if isinstance(v, float) else str(v)) for v in r)
                              for r in rows]
                    body, ctype = ("\n".join(lines) + "\n").encode(), "text/csv; charset=utf-8"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Disposition", f"attachment; filename=metrics{self.path[8:]}")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                try:
                    while True:
                        self.wfile.write(f"data: {json.dumps(sess.snapshot())}\n\n".encode())
                        self.wfile.flush()
                        time.sleep(0.5 if sess.review else min(0.25, RESPONSE[sess.response]["tick"]))
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

        def do_POST(self):
            n = min(int(self.headers.get("Content-Length") or 0), 4000)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                req = {}
            if not isinstance(req, dict):
                req = {}
            path = self.path

            def seg_id():
                try:
                    return int(req.get("id", 0))
                except (TypeError, ValueError):
                    return 0
            if path == "/start":
                msg = sess.start(req)
            elif path == "/stop":
                msg = sess.stop()
            elif path == "/delete":
                msg = sess.delete(seg_id())
            elif path == "/restore":
                msg = sess.restore(seg_id())
            elif path == "/trim":
                msg = sess.set_trim(seg_id(), req.get("start"), req.get("end"))
            elif path == "/use_trim":
                msg = sess.use_suggested(seg_id())
            elif path == "/truth":
                msg = sess.set_truth(seg_id(), str(req.get("place", "")))
            elif path == "/train":
                msg = sess.train()
            elif path == "/clear_model":
                msg = sess.clear_model()
            elif path == "/use_model_live":
                msg = sess.use_model_live()
            elif path == "/response":
                msg = sess.set_response(str(req.get("mode", "")))
            elif path == "/detector":
                msg = sess.set_detector(str(req.get("mode", "")))
            elif path == "/loss_guard":
                msg = sess.set_loss_guard(bool(req.get("on")))
            elif path == "/mark":
                msg = sess.save_mark(req)
            elif path == "/test_sound":
                msg = sess.test_sound(str(req.get("cues", "")))
            elif path == "/cue_test":
                msg = sess.cue_test(req)
            elif path == "/note":
                text = " ".join(str(req.get("text", "")).split())[:300]
                msg = sess.note(text) if text else "empty note"
            else:
                self.send_error(404)
                return
            log(f"page: {path} -> {msg}")
            self._json(200, {"message": msg})

    return Handler


def lan_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def open_review(path: Path) -> tuple[Path, dict, Path, Path, dict]:
    """(sidecar path, sidecar, raw stream path, edits path, saved edits) of a recorded session."""
    side_path = path if path.suffix == ".json" else path.with_name(path.name.replace(".csi.txt", ".json"))
    side = json.loads(side_path.read_text())
    raw_path = side_path.parent / side["raw_file"]
    edits_path = side_path.with_name(side_path.stem + ".edits.json")
    edits = json.loads(edits_path.read_text()) if edits_path.exists() else {}
    return side_path, side, raw_path, edits_path, edits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="RX serial port (default: the only /dev/cu.usbserial* port)")
    ap.add_argument("--http-port", type=int, default=None, help="web page port (default 8792; 8793 with --review)")
    ap.add_argument("--lan", action="store_true", help="serve on every interface (a phone on the same Wi-Fi)")
    ap.add_argument("--replay", type=Path, help="play a recorded .csi.txt instead of reading the RX")
    ap.add_argument("--speed", type=float, default=1.0, help="replay speed (default 1 = real time)")
    ap.add_argument("--auto-baseline", type=float, default=0, help="replay: record a baseline of this many seconds at the start")
    ap.add_argument("--review", type=Path, help="open a recorded session (its _session.json or .csi.txt) to trim, "
                                                "restore and train; the recording itself is never changed")
    ap.add_argument("--doors", default="closed", help="door state stored with every segment (default closed, D-024)")
    ap.add_argument("--site", default=None, help=f"which place this is (default {DEFAULT_SITE}; described in phase1/sites/<site>.json, D-035)")
    ap.add_argument("--person", default=None, help=f"who is walking (default {DEFAULT_PERSON}; can be changed per step on the page)")
    ap.add_argument("--response", default="balanced", choices=list(RESPONSE),
                    help="how fast the page reacts: fast, balanced (default) or steady (D-030)")
    ap.add_argument("--detector", default="acf", choices=list(DETECTORS),
                    help="motion detector: acf (autocorrelation + rule, default, D-032) or rule (amplitude spread only)")
    ap.add_argument("--no-loss-guard", action="store_true",
                    help="keep naming rooms and judging motion on links that lose many packets (D-036 guard off)")
    ap.add_argument("--mute", action="store_true", help="no sound cues (always off in --replay and --review)")
    ap.add_argument("--no-model", action="store_true", help=f"don't load the last model ({MODEL_FILE.name})")
    ap.add_argument("--model-file", type=Path, default=None,
                    help=f"where the model is kept (default {MODEL_FILE}; with --review: next to the recording)")
    ap.add_argument("--no-record", action="store_true", help="don't record the raw stream")
    ap.add_argument("--guide", nargs="?", const="latest", default=None,
                    help="show the step guide of a step plan in phase1/plans (its name or file; alone: the newest plan); "
                         "off by default")
    ap.add_argument("--trial", action="store_true",
                    help="rehearse the step guide: each step records 10 s after a 5 s delay (a step with timed actions: "
                         "its first two, from 8 s), saved in phase1/trial, never in phase1/data")
    ap.add_argument("--no-reset", action="store_true", help="don't reboot the RX at start")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--log-dir", type=Path, default=LOG_DIR)
    args = ap.parse_args()

    stamp = f"{datetime.now():%Y-%m-%d_%H%M%S}"
    if args.http_port is None:
        args.http_port = 8793 if args.review else int(os.environ.get("PORT", 8792))
    review = None
    if args.review:
        side_path, side, raw_path, edits_path, edits = open_review(args.review)
        if not raw_path.exists():
            sys.exit(f"the recording {raw_path} is missing")
        args.no_model, args.mute, args.doors = True, True, side.get("doors") or args.doors
        args.site = args.site or SITE_ALIASES.get(side.get("site"), side.get("site")) or DEFAULT_SITE   # before D-035: home-downstairs
        args.person = args.person or side.get("person") or DEFAULT_PERSON
        args.model_file = args.model_file or side_path.with_name(side_path.stem + ".model.json")
        review = {"file": side_path.name, "edits": edits_path.name, "edits_path": edits_path,
                  "model_file": args.model_file.name, "progress": 0.0, "done": False,
                  "notes": list(edits.get("notes", []))}
    if args.replay:
        args.mute = True
    args.guide_plan = guide_path = None
    if args.trial and not args.guide:
        args.guide = "latest"
    if args.guide:
        if args.review or args.replay:
            sys.exit("--guide is for a live session, not with --review or --replay")
        args.guide_plan, guide_path = load_guide(args.guide)
    if args.trial:           # a rehearsal: nothing goes to phase1/data, and a model trained here stays here
        if args.data_dir.resolve() == DATA_DIR.resolve():
            args.data_dir = TRIAL_DIR
        if args.log_dir.resolve() == LOG_DIR.resolve():
            args.log_dir = TRIAL_DIR
        if not args.model_file:
            TRIAL_DIR.mkdir(parents=True, exist_ok=True)
            args.model_file = TRIAL_DIR / "model.json"
            if MODEL_FILE.exists():
                args.model_file.write_bytes(MODEL_FILE.read_bytes())
    args.model_file = args.model_file or MODEL_FILE
    if args.site:
        args.site = SITE_ALIASES.get(args.site, args.site)
    if not args.review and not args.replay:
        site_file = SITES_DIR / f"{args.site or DEFAULT_SITE}.json"
        if not site_file.exists():   # a new place: a description to fill in (D-035)
            SITES_DIR.mkdir(parents=True, exist_ok=True)
            site_file.write_text(json.dumps({"id": args.site, "name": args.site, "since": f"{datetime.now():%Y-%m-%d}",
                                             "description": "TO FILL IN: what place this is", "layout": {},
                                             "walls": None, "doors": None, "boards": {}, "distances_m": {},
                                             "notes": "Created by the session page (D-035)."}, indent=2) + "\n")
    rec = None if (args.no_record or args.replay or args.review) else Recorder(args.data_dir, stamp)
    log = RunLog(args.log_dir, stamp, rec, prefix="review" if args.review else "session")
    sess = Session(args, log, rec)
    started = datetime.now().isoformat(timespec="seconds")
    git = git_state()
    side_lock = threading.Lock()

    def write_sidecar(stopped=False):
        if rec is None:
            return
        with side_lock:
            rec.flush()
            data = {"description": "CSI session (docs/session.md). Raw stream: the .csi.txt of the same name.",
                    "started": started, "updated": datetime.now().isoformat(timespec="seconds"),
                    "stopped": datetime.now().isoformat(timespec="seconds") if stopped else None,
                    "raw_file": rec.path.name, "raw_lines": rec.lines, "run_log": log.path.name, "git": git,
                    "doors": args.doors, "rooms": {str(t): r for t, r in ROOMS.items()},
                    "boards": {str(t): b for t, b in BOARDS.items()}, **sess.sidecar()}
            if args.guide_plan:      # the step guide's plan this session followed (2026-12-24); a rehearsal says so
                data["guide"] = {"plan": guide_path.name, "sheet": args.guide_plan.get("sheet"),
                                 "sheet_sha256": args.guide_plan.get("sheet_sha256")}
            if args.trial:
                data["trial"] = True
            tmp = rec.sidecar.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)) + "\n")
            tmp.replace(rec.sidecar)

    log(f"code version: commit {git['commit'] or '?'}{' with uncommitted changes' if git['dirty'] else ''}")
    log(f"site {sess.site} ({sess.site_info.get('name')}), person {sess.person}")
    if args.guide_plan:
        g = args.guide_plan
        log(f"step guide: {guide_path.name}, {g.get('counts', {}).get('record', '?')} recording steps from {g.get('sheet')}"
            + ("; TRIAL: short steps, saved in " + str(args.data_dir) if args.trial else ""))
        sheet = ROOT / str(g.get("sheet") or "")
        if sheet.is_file() and hashlib.sha256(sheet.read_bytes()).hexdigest() != g.get("sheet_sha256"):
            sess.warnings["guide"] = (f"The step sheet {g.get('sheet')} changed after this step list was made: stop, run "
                                      f"phase1/session/guide_plan.py, then start again.")
            log("WARNING: " + sess.warnings["guide"])
        words = [c[1] for it in g.get("items", []) for c in (it.get("cues") or [])]
        threading.Thread(target=sess.prepare_cue_words, args=(words,), daemon=True).start()
    if review:
        sess.review = review
        log(f"review of {side_path.name} ({raw_path.name}); edits go to {edits_path.name}, a model to "
            f"{args.model_file.name}; the recording is not changed")

        def run_review():
            try:
                sess.rebuild(side, raw_path, edits)
            except Exception as e:  # keep the page up and say what went wrong
                sess.review.update(done=True, summary=[f"could not read the recording: {e!r}"])
                log(f"review failed: {e!r}")
        threading.Thread(target=run_review, daemon=True).start()
    else:
        log(f"session page: doors {args.doors}; log {log.path.name}" + (f"; recording {rec.path.name}" if rec else ""))
        if args.replay:
            args.replay_name = args.replay.name
            threading.Thread(target=replay_reader, args=(args.replay, args.speed, sess, log), daemon=True).start()
            if args.auto_baseline:
                def auto_baseline():
                    while sess.data_time == 0:
                        time.sleep(0.2)
                    time.sleep(3)
                    log("replay: " + sess.start({"kind": "baseline", "empty": True, "delay": 0,
                                                 "record_for": args.auto_baseline}))
                threading.Thread(target=auto_baseline, daemon=True).start()
        else:
            threading.Thread(target=serial_reader, args=(args.port, sess, log, rec, not args.no_reset), daemon=True).start()
            if not args.mute:
                threading.Thread(target=volume_watcher, args=(sess,), daemon=True).start()
        threading.Thread(target=ticker, args=(sess, write_sidecar, args.speed if args.replay else 1.0), daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0" if args.lan else "127.0.0.1", args.http_port), make_handler(sess, log))
    log(f"open http://localhost:{args.http_port}")
    if args.lan:
        a = lan_address()
        log(f"from a phone on the same Wi-Fi: http://{a}:{args.http_port}" if a else "no LAN address found")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("stopped")
        write_sidecar(stopped=True)
        if rec:
            log(f"saved: {rec.path.name} ({rec.lines} lines) and {rec.sidecar.name} in {rec.path.parent}")


if __name__ == "__main__":
    main()
