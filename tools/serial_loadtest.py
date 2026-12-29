#!/usr/bin/env python3
"""Measure how many CSI lines per second the RX's serial link carries cleanly (D-028).

Flash the RX with the load-test build first (it sends synthetic records instead of
real CSI, at stepped rates), then run this on its port:

    tools/fw.sh flash rx /dev/cu.usbserial-1240 --loadtest
    ~/.venvs/csi-wifi/bin/python tools/serial_loadtest.py --port /dev/cu.usbserial-1240

Per step it reports the records the RX generated, the lines that arrived intact,
lines that failed their checksum, records dropped on the RX because the serial
link fell behind, and the bytes per second. Flash the normal RX firmware again
afterwards (tools/fw.sh flash rx <port>).
"""
from __future__ import annotations

import argparse
import binascii
import sys
import time

import serial

BAUD = 1_500_000


def crc_ok(line: str) -> tuple[str, bool]:
    body, sep, crc = line.rpartition("*")
    try:
        return body, bool(sep) and len(crc) == 4 and int(crc, 16) == binascii.crc_hqx(body.encode("ascii", "replace"), 0xFFFF)
    except ValueError:
        return body, False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True)
    ap.add_argument("--timeout", type=float, default=200.0, help="give up after this many seconds")
    args = ap.parse_args()

    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = args.port, BAUD, 0.2
    ser.dtr = ser.rts = False
    ser.open()
    ser.reset_input_buffer()
    ser.rts = True
    time.sleep(0.1)
    ser.rts = False

    steps: list[dict] = []
    cur: dict | None = None
    banner = ""
    pending = b""
    t_end = time.monotonic() + args.timeout
    done = False
    while time.monotonic() < t_end and not done:
        chunk = ser.read(max(1, ser.in_waiting))
        if not chunk:
            continue
        now = time.monotonic()
        *lines, pending = (pending + chunk).split(b"\n")
        for raw in lines:
            line = raw.decode("ascii", errors="replace").strip()
            if not line:
                continue
            body, ok = crc_ok(line)
            tag = line.split(",", 1)[0]
            if ok and body.startswith("INFO,fw="):
                banner = body
            if ok and body.startswith("INFO,loadtest_step="):
                kv = dict(p.split("=", 1) for p in body.split(",")[1:])
                cur = {"rate": int(kv["rate"]), "lines": kv["lines"], "t0": now, "t1": now, "ok": 0, "bad": 0,
                       "bytes": 0, "stat": [], "lengths": []}
                steps.append(cur)
                continue
            if ok and body == "INFO,loadtest=done":
                done = True
                break
            if cur is None:
                continue
            cur["t1"] = now
            cur["bytes"] += len(raw) + 1
            if tag in ("C", "CSI"):
                if ok:
                    cur["ok"] += 1
                    if len(cur["lengths"]) < 50:
                        cur["lengths"].append(len(raw) + 1)
                else:
                    cur["bad"] += 1
            elif tag == "STAT" and ok:
                f = [int(x) for x in body.split(",")[1:]]
                cur["stat"].append(f)  # uptime_ms, csi_frames, other, lost, queue_drops, no_seq, queue_max
            elif tag not in ("LINK", "INFO", "STAT") and not ok:
                cur["bad"] += 1
    ser.close()
    if not steps:
        print("No load-test steps seen. Is the RX flashed with the load-test build (tools/fw.sh flash rx <port> --loadtest)?")
        print("Banner:", banner or "(none)")
        return 1
    print(f"RX: {banner}\n")
    print(f"{'target/s':>8} {'lines':>8} {'line B':>7} {'got/s':>7} {'KB/s':>6} {'damaged':>8} {'RX dropped':>11} {'queue max':>9}  verdict")
    for s in steps:
        dur = max(s["t1"] - s["t0"], 1e-6)
        st = s["stat"]
        gen = st[-1][1] - st[0][1] if len(st) >= 2 else 0
        drops = st[-1][4] - st[0][4] if len(st) >= 2 else 0
        qmax = max((x[6] for x in st), default=0)
        got = s["ok"] / dur
        bad_pct = 100 * s["bad"] / max(s["ok"] + s["bad"], 1)
        drop_pct = 100 * drops / max(gen, 1)
        line_b = sum(s["lengths"]) / max(len(s["lengths"]), 1)
        clean = drops == 0 and bad_pct < 0.1
        print(f"{s['rate']:>8} {s['lines']:>8} {line_b:>7.0f} {got:>7.1f} {s['bytes'] / dur / 1000:>6.1f} "
              f"{bad_pct:>7.3f}% {drops:>6} ({drop_pct:4.1f}%) {qmax:>5}/64  {'CLEAN' if clean else 'OVERLOADED' if drops else 'DAMAGED'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
