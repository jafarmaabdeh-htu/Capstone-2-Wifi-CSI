#!/usr/bin/env python3
"""Phase 0 demo: a web page that turns green with "MOTION DETECTED" while someone
moves between the boards and stays black while the room is still.

Self-contained (pyserial + numpy only), so it keeps working as a Phase 0 snapshot
when the project's shared tools change. Needs the RX running firmware 0.2.0 (one
TX, serial_format=2) or 0.3.0 (up to three TXs, serial_format=3); console at
1.5 Mbaud. With several TXs every link gets its own score and the demo uses the
highest (any link that sees motion counts); --tx N uses link N only.

    ~/.venvs/csi-wifi/bin/python phase0/demo/motion_demo.py              # calibrate, then run
    ~/.venvs/csi-wifi/bin/python phase0/demo/motion_demo.py --tx 2       # link from TX2 only
    ~/.venvs/csi-wifi/bin/python phase0/demo/motion_demo.py --use-saved  # reuse the saved threshold
    then open http://localhost:8790

Every calibration is saved to phase0/demo/thresholds.json and every run writes a
log to phase0/logs/. Details: docs/demo_motion.md.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import glob
import json
import os
import threading
import time
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import serial

HERE = Path(__file__).resolve().parent
THRESHOLDS_FILE = HERE / "thresholds.json"
LOG_DIR = HERE.parent / "logs"
BAUD = 1_500_000  # RX console speed, firmware 0.2.0 and 0.3.0 (docs/DECISIONS.md D-009)
MIN_PER_LINK = 15  # packets a link needs in the window to get a score (50 Hz x 1 s = 50 expected)

# CSI line fields (firmware/README.md). serial_format 3 (firmware 0.3.0) adds tx_id first:
# CSI,tx_id,seq,...; serial_format 2 (0.2.0) has no tx_id and only one TX, counted as TX 1.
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


def lltf_amplitude(text: str) -> tuple[int, np.ndarray] | None:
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
    elif len(parts) == len(CSI_KEYS) + 2:  # serial_format 2: one TX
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
    return rec.get("tx_id", 1), np.abs(iq[LLTF_IDX, 1] + 1j * iq[LLTF_IDX, 0])  # each entry is (imaginary, real)


# ---------------------------------------------------------------- run log and saved thresholds

class RunLog:
    """Prints to the console and appends to phase0/logs/demo_<date>_<time>.log."""

    def __init__(self, log_dir: Path):
        log_dir.mkdir(parents=True, exist_ok=True)
        self.path = log_dir / f"demo_{datetime.now():%Y-%m-%d_%H%M%S}.log"
        self.file = open(self.path, "a", buffering=1, encoding="utf-8")
        self.lock = threading.Lock()

    def __call__(self, msg: str) -> None:
        line = f"{datetime.now():%H:%M:%S}  {msg}"
        with self.lock:
            print(line, flush=True)
            self.file.write(line + "\n")


def load_thresholds(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))["latest"]
    except (OSError, ValueError, KeyError):
        return None


def save_thresholds(path: Path, entry: dict) -> None:
    """Append entry to the history and make it the latest (atomic write)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data.setdefault("description", "Motion-demo thresholds. 'latest' is used with --use-saved; "
                                   "every calibration is appended to 'history'.")
    data.setdefault("history", []).append(entry)
    data["latest"] = entry
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------- detector

class Detector:
    """Sliding-window motion score with calibration, hysteresis and hold time.

    Each TX link has its own window and score; the detector's score is the highest
    link score, so motion seen by any one link counts. Links without a packet for
    1.5 s, or with fewer than MIN_PER_LINK packets in the window, are left out."""

    def __init__(self, window_s: float, settle_s: float, calib_s: float, hold_s: float, on_calibrated):
        self.lock = threading.Lock()
        self.window_s, self.settle_s, self.calib_s, self.hold_s = window_s, settle_s, calib_s, hold_s
        self.on_calibrated = on_calibrated
        self.windows: dict[int, deque[tuple[float, np.ndarray]]] = {}
        self.arrivals: deque[float] = deque()
        self.last_packet: float | None = None
        self.link_last: dict[int, float] = {}
        self.link_scores: dict[int, float] = {}
        self.bad_lines = 0
        self.score: float | None = None
        self.thr_on: float | None = None
        self.thr_off: float | None = None
        self.thr_source = ""
        self.start_calibration()

    def start_calibration(self) -> None:
        with self.lock:
            self.calibrating = True
            self.calib_start = time.monotonic() + self.settle_s
            self.calib_scores: list[float] = []
            self.motion = False
            self.last_active = 0.0

    def use_threshold(self, thr_on: float, thr_off: float, source: str) -> None:
        with self.lock:
            self.thr_on, self.thr_off, self.thr_source = thr_on, thr_off, source
            self.calibrating = False
            self.motion = False

    def add_packet(self, tx_id: int, amp_norm: np.ndarray) -> None:
        now = time.monotonic()
        with self.lock:
            window = self.windows.setdefault(tx_id, deque())
            window.append((now, amp_norm))
            while now - window[0][0] > self.window_s:
                window.popleft()
            self.arrivals.append(now)
            self.last_packet = now
            self.link_last[tx_id] = now

    def add_bad_line(self) -> None:
        with self.lock:
            self.bad_lines += 1

    def update(self) -> None:
        """Recompute the score and the motion state (called every 0.1 s)."""
        calibrated = None
        with self.lock:
            now = time.monotonic()
            self.link_scores = {}
            for tx, window in self.windows.items():
                while window and now - window[0][0] > self.window_s:
                    window.popleft()
                if now - self.link_last.get(tx, -1e9) < 1.5 and len(window) >= MIN_PER_LINK:
                    amps = np.array([v for _, v in window])
                    self.link_scores[tx] = float(np.median(amps.std(axis=0) / amps.mean(axis=0)))
            if not self.link_scores:
                self.score = None
                if self.calibrating:  # no data: restart calibration once data flows again
                    self.calib_start, self.calib_scores = now + self.settle_s, []
            else:
                self.score = max(self.link_scores.values())
                if self.calibrating:
                    if now >= self.calib_start:
                        self.calib_scores.append(self.score)
                    if now >= self.calib_start + self.calib_s and len(self.calib_scores) >= 10:
                        p95 = float(np.percentile(self.calib_scores, 95))
                        self.thr_on = max(2.0 * p95, 0.05)
                        self.thr_off = 0.7 * self.thr_on
                        self.thr_source = f"calibrated {datetime.now():%H:%M}"
                        self.calibrating = False
                        calibrated = {
                            "still_median": round(float(np.median(self.calib_scores)), 4),
                            "still_p95": round(p95, 4),
                            "threshold_on": round(self.thr_on, 4),
                            "threshold_off": round(self.thr_off, 4),
                            "calib_scores": len(self.calib_scores),
                        }
                else:
                    if self.score >= self.thr_off:
                        self.last_active = now
                    if self.score > self.thr_on:
                        self.motion = True
                    elif self.motion and now - self.last_active > self.hold_s:
                        self.motion = False
        if calibrated:
            self.on_calibrated(calibrated)

    def snapshot(self) -> dict:
        with self.lock:
            now = time.monotonic()
            while self.arrivals and now - self.arrivals[0] > 2.0:
                self.arrivals.popleft()
            if self.last_packet is None or now - self.last_packet > 1.5:
                mode = "nodata"
            elif self.calibrating:
                mode = "calibrating"
            else:
                mode = "running"
            return {
                "mode": mode,
                "motion": mode == "running" and self.motion,
                "score": self.score,
                "links": {f"TX{tx}": round(v, 3) for tx, v in sorted(self.link_scores.items())},
                "thr_on": self.thr_on,
                "thr_source": self.thr_source,
                "rate": len(self.arrivals) / 2.0,
                "calib_left": max(0.0, self.calib_start + self.calib_s - now) if self.calibrating else 0.0,
                "bad_lines": self.bad_lines,
            }


# ---------------------------------------------------------------- serial input

def find_ports() -> list[str]:
    return sorted(glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.wchusbserial*"))


def serial_reader(port_arg: str | None, det: Detector, board: dict, log: RunLog, reset: bool,
                  only_tx: int | None) -> None:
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
                for raw in lines:
                    line = raw.decode("ascii", errors="replace").strip()
                    if line.startswith(("CSI,", "C,")):
                        text, ok = check_crc(line)
                        parsed = lltf_amplitude(text) if ok else None
                        if parsed is None or parsed[1].mean() <= 0:
                            det.add_bad_line()
                            continue
                        tx_id, amp = parsed
                        if only_tx is not None and tx_id != only_tx:
                            continue
                        det.add_packet(tx_id, amp / amp.mean())  # per-packet normalisation removes AGC changes
                    elif line.startswith("INFO,fw="):
                        text, ok = check_crc(line)
                        if ok:
                            board.update(p.split("=", 1) for p in text.split(",")[1:] if "=" in p)
                            log(f"RX boot banner: {text}")
        except (serial.SerialException, OSError) as e:
            log(f"serial: {e}; retrying in 2 s")
            time.sleep(2)


def detector_loop(det: Detector, log: RunLog) -> None:
    last_print, was_motion, since = 0.0, False, time.monotonic()
    while True:
        det.update()
        s = det.snapshot()
        now = time.monotonic()
        if s["motion"] != was_motion:
            log("MOTION START" if s["motion"] else f"motion end after {now - since:.1f} s")
            was_motion, since = s["motion"], now
        if now - last_print >= 1.0:
            score = "  -  " if s["score"] is None else f"{s['score']:.3f}"
            thr = "  -  " if s["thr_on"] is None else f"{s['thr_on']:.3f}"
            links = " ".join(f"{k} {v:.3f}" for k, v in s["links"].items())
            log(f"{s['mode']:<11} score {score}  threshold {thr}  motion {'YES' if s['motion'] else 'no '}  "
                f"{s['rate']:5.1f} pkt/s  bad lines {s['bad_lines']}" + (f"  [{links}]" if len(s["links"]) > 1 else ""))
            last_print = now
        time.sleep(0.1)


# ---------------------------------------------------------------- web page

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSI Motion</title>
<style>
  :root { color-scheme: dark; }
  html, body { margin: 0; height: 100%; }
  body { background: #000; color: #8a8a8a; overflow: hidden;
         font: 14px/1.4 -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif;
         transition: background-color 120ms linear; }
  body.motion { background: #00e05a; }
  .center { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center;
            text-align: center; padding: 0 16px; }
  #word { font-size: clamp(40px, 11vw, 180px); font-weight: 800; letter-spacing: -0.01em;
          color: #001a09; visibility: hidden; }
  body.motion #word { visibility: visible; }
  #msg { font-size: clamp(16px, 2.4vw, 26px); color: #9a9a9a; }
  body.motion #msg { display: none; }
  #status { position: fixed; left: 16px; bottom: 14px; right: 120px; font-size: 12px;
            font-variant-numeric: tabular-nums; }
  #recal { position: fixed; right: 16px; bottom: 10px; background: transparent; color: inherit;
           border: 1px solid currentColor; border-radius: 6px; padding: 4px 10px; font: inherit;
           font-size: 12px; cursor: pointer; opacity: .7; }
  body.motion #status, body.motion #recal { color: #003d18; }
</style>
</head>
<body>
<div id="word" class="center">MOTION DETECTED</div>
<div id="msg" class="center">Connecting…</div>
<div id="status"></div>
<button id="recal" type="button">Recalibrate</button>
<script>
const body = document.body;
const msg = document.getElementById('msg');
const status = document.getElementById('status');
const fmt = v => (v === null || v === undefined) ? '–' : v.toFixed(3);

function show(s) {
  body.classList.toggle('motion', s.mode === 'running' && s.motion);
  if (s.mode === 'nodata') msg.textContent = 'No CSI data. Are the TXs on their batteries and the RX plugged in?';
  else if (s.mode === 'calibrating') msg.textContent = `Calibrating: stay still (${Math.ceil(s.calib_left)} s)`;
  else msg.textContent = '';
  const source = s.thr_source ? ` (${s.thr_source})` : '';
  status.textContent = `score ${fmt(s.score)} · threshold ${fmt(s.thr_on)}${source} · ${Math.round(s.rate)} packets/s`;
}

const events = new EventSource('/events');
events.onmessage = e => show(JSON.parse(e.data));
events.onerror = () => { body.classList.remove('motion'); msg.textContent = 'Demo server not reachable.'; };
document.getElementById('recal').onclick = () => fetch('/recalibrate', { method: 'POST' });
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
                body = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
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
            if self.path == "/recalibrate":
                det.start_calibration()
                log("recalibrating: stay still (2 s settle, then calibration)")
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)

    return Handler


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="RX serial port (default: the only /dev/cu.usbserial* port)")
    ap.add_argument("--http-port", type=int, default=int(os.environ.get("PORT", 8790)),
                    help="web server port (default: $PORT, else 8790)")
    ap.add_argument("--window", type=float, default=1.0, help="seconds of CSI per decision (default 1.0)")
    ap.add_argument("--calib", type=float, default=5.0, help="seconds of stillness for calibration (default 5)")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--use-saved", action="store_true",
                       help=f"start with the latest threshold in {THRESHOLDS_FILE.name} (no calibration)")
    group.add_argument("--threshold", type=float, help="fixed threshold-on (off = 0.7x); no calibration")
    ap.add_argument("--tx", type=int, help="use the link from this TX only (default: every link, highest score)")
    ap.add_argument("--room", default="new-site",
                    help="label stored with saved thresholds: where the boards stand (default new-site)")
    ap.add_argument("--no-reset", action="store_true", help="don't reboot the RX at start")
    ap.add_argument("--log-dir", type=Path, default=LOG_DIR, help=f"where run logs go (default {LOG_DIR})")
    args = ap.parse_args()

    log = RunLog(args.log_dir)
    board: dict[str, str] = {}
    score_mode = "max over links" if args.tx is None else f"TX{args.tx} only"

    def on_calibrated(stats: dict) -> None:
        entry = {
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "source": "calibration",
            "room": args.room,
            "score_mode": score_mode,
            "window_s": args.window,
            "calib_s": args.calib,
            **stats,
            "rx_board_mac": board.get("board_mac"),
            "rx_fw": board.get("ver"),
            "channel": board.get("channel"),
            "log": log.path.name,
        }
        save_thresholds(THRESHOLDS_FILE, entry)
        log(f"calibrated: still score median {stats['still_median']:.3f}, 95th percentile "
            f"{stats['still_p95']:.3f} -> threshold on {stats['threshold_on']:.3f}, "
            f"off {stats['threshold_off']:.3f}; saved to {THRESHOLDS_FILE.name}")

    det = Detector(args.window, settle_s=2.0, calib_s=args.calib, hold_s=0.8, on_calibrated=on_calibrated)
    log(f"phase 0 motion demo: window {args.window} s, score {score_mode}, room {args.room}, log {log.path.name}")
    if args.threshold is not None:
        det.use_threshold(args.threshold, 0.7 * args.threshold, "fixed")
        log(f"fixed threshold on {args.threshold:.3f}, off {0.7 * args.threshold:.3f}")
    elif args.use_saved and (saved := load_thresholds(THRESHOLDS_FILE)) and saved.get("score_mode") == score_mode:
        if saved.get("window_s") != args.window:
            log(f"warning: saved threshold was made with a {saved.get('window_s')} s window, "
                f"this run uses {args.window} s")
        det.use_threshold(saved["threshold_on"], saved["threshold_off"], f"saved {saved['saved_at'][:10]}")
        log(f"using saved threshold on {saved['threshold_on']:.3f}, off {saved['threshold_off']:.3f} "
            f"({saved['saved_at']}, room {saved.get('room')}, {saved.get('source')})")
    else:
        if args.use_saved:  # thresholds from before firmware 0.3.0 have no score_mode: they don't apply
            log(f"no saved threshold for score '{score_mode}' in {THRESHOLDS_FILE.name}: calibrating instead")
        log("calibrating: stay still for the first ~7 s")

    threading.Thread(target=serial_reader, args=(args.port, det, board, log, not args.no_reset, args.tx),
                     daemon=True).start()
    threading.Thread(target=detector_loop, args=(det, log), daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", args.http_port), make_handler(det, log))
    log(f"open http://localhost:{args.http_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("stopped")


if __name__ == "__main__":
    main()
