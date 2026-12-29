#!/usr/bin/env python3
"""Stream check: is the serial stream from a CSI board healthy?

Reboots the board (unless --no-reset) so the boot banner and the channel
survey are captured, reads the stream, and prints a report ending in
PASS/FAIL checks. Works on both kinds of board: on the RX port it checks the
CSI stream of every TX it hears (firmware 0.3.0: up to three TXs, told apart
by tx_id), on a TX port it checks that board's send statistics. Reads
serial_format 4 (firmware 0.4.0, compact "C," lines), 3 (0.3.x) and 2 (0.2.0).

Examples:
    ~/.venvs/csi-wifi/bin/python tools/check_stream.py --port /dev/cu.usbserial-1240
    ~/.venvs/csi-wifi/bin/python tools/check_stream.py --port /dev/cu.usbserial-1240 --expect-tx 1,2,3
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import sys
import time

import numpy as np
import serial

BAUD = 1_500_000  # must match CONFIG_ESP_CONSOLE_UART_BAUDRATE in firmware/*/sdkconfig.defaults
CSI_KEYS = ("seq", "rx_us", "rssi", "noise_floor", "rate", "sig_mode", "mcs", "cwb", "stbc",
            "channel", "secondary_channel", "rx_state", "first_word_invalid", "len")
# serial_format 3 (firmware 0.3.0) puts tx_id first: CSI,tx_id,seq,...; format 2 has no tx_id (one TX = 1).
DEFAULT_HZ = 100.0  # TX rate of firmware 0.2.0, whose banners don't state the RX side's rate
LLTF_K = [k for k in range(-26, 27) if k != 0]  # the 52 subcarriers the legacy training field occupies
SPARK = "▁▂▃▄▅▆▇█"


def ltf_index(k: int) -> int:
    """Position of subcarrier k inside one 64-entry LTF block (stored as 0..31, then -32..-1)."""
    return k if k >= 0 else 64 + k


LLTF_IDX = np.array([ltf_index(k) for k in LLTF_K])
TAGS = ("INFO", "SCAN", "CSI", "C", "STAT", "LINK", "TXSTAT")
COMPACT_LEN = 216  # serial_format 4: LLTF k=-26..-1,+1..+26 then HT-LTF k=-28..-1,+1..+28, (imag, real) int8


def check_crc(line: str) -> tuple[str, str]:
    """Split off the "*XXXX" CRC-16 (firmware >= 0.2.0). Returns (text, "ok" | "bad" | "none")."""
    body, sep, crc = line.rpartition("*")
    if not sep:
        return line, "none"
    try:
        if len(crc) == 4 and int(crc, 16) == binascii.crc_hqx(body.encode("ascii", "replace"), 0xFFFF):
            return body, "ok"
    except ValueError:
        pass
    return line, "bad"


def parse_csi(parts: list[str]) -> dict | None:
    """One CSI line, already split on commas -> dict, or None if malformed.

    17 fields: serial_format 3 (CSI,tx_id,seq,...). 16 fields: format 2, which has no tx_id: TX 1."""
    if len(parts) == len(CSI_KEYS) + 3:
        keys = ("tx_id",) + CSI_KEYS
    elif len(parts) == len(CSI_KEYS) + 2:
        keys = CSI_KEYS
    else:
        return None
    try:
        rec = dict(zip(keys, (int(x) for x in parts[1:-1])))
        raw = base64.b64decode(parts[-1], validate=True)
    except (ValueError, binascii.Error):
        return None
    if len(raw) != rec["len"]:
        return None
    rec.setdefault("tx_id", 1)
    csi = np.frombuffer(raw, dtype=np.int8)
    rec["complete"] = rec["len"] == 256
    if rec["len"] >= 128:  # LLTF in ascending k (-26..-1, +1..+26), (imag, real) pairs
        rec["ll_iq"] = csi[:128].reshape(64, 2)[LLTF_IDX].reshape(-1)
    return rec


def parse_compact(parts: list[str]) -> dict | None:
    """One compact "C" line (serial_format 4), split on commas -> the same dict as parse_csi, or None."""
    if len(parts) != 8:
        return None
    try:
        tx, seq, rx_us, rssi, nf = (int(x) for x in parts[1:6])
        flags = int(parts[6], 16)
        raw = base64.b64decode(parts[7], validate=True)
    except (ValueError, binascii.Error):
        return None
    csi = np.frombuffer(raw, dtype=np.int8)
    return {"tx_id": tx, "seq": seq, "rx_us": rx_us, "rssi": rssi, "noise_floor": nf,
            "sig_mode": flags & 1, "cwb": flags >> 1 & 1, "stbc": flags >> 2 & 1, "first_word_invalid": flags >> 3 & 1,
            "rx_state": flags >> 4 & 1, "secondary_channel": flags >> 5 & 3, "mcs": flags >> 7 & 15,
            "channel": flags >> 11 & 15, "rate": flags >> 15 & 31, "len": len(raw),
            "complete": len(raw) == COMPACT_LEN, "ll_iq": csi[:104] if len(raw) >= 104 else None}


def lltf_amplitudes(recs: list[dict]) -> np.ndarray:
    """|H| on the 52 LLTF subcarriers (k = -26..-1, 1..26) of every packet, shape (packets, 52)."""
    iq = np.stack([r["ll_iq"] for r in recs]).astype(np.float32).reshape(len(recs), 52, 2)
    return np.abs(iq[:, :, 1] + 1j * iq[:, :, 0])  # each subcarrier is stored as (imaginary, real)


def unwrap_us(ts: np.ndarray) -> np.ndarray:
    """RX timestamps are 32-bit microseconds: undo the wrap every ~71.6 minutes."""
    d = np.diff(ts.astype(np.int64))
    d[d < 0] += 2**32
    return np.concatenate([[0], np.cumsum(d)])


def seq_loss(seqs: np.ndarray) -> tuple[int, int]:
    """(expected, received) packets; a drop in seq means the TX rebooted."""
    expected = received = 0
    for seg in np.split(seqs, np.where(np.diff(seqs) < 0)[0] + 1):
        expected += int(seg[-1] - seg[0] + 1)
        received += len(np.unique(seg))
    return expected, received


def sparkline(v: np.ndarray, keep: np.ndarray) -> str:
    """Bar per value, scaled over the kept values; excluded values show as '·'."""
    lo, hi = float(v[keep].min()), float(v[keep].max())
    idx = np.clip(np.round((v - lo) / (hi - lo + 1e-9) * (len(SPARK) - 1)), 0, len(SPARK) - 1).astype(int)
    return "".join(SPARK[i] if k else "·" for i, k in zip(idx, keep))


def kv(line: str) -> dict[str, str]:
    return dict(p.split("=", 1) for p in line.split(",")[1:] if "=" in p)


def capture(port: str, baud: int, seconds: float, reset: bool) -> dict:
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = port, baud, 0.2
    ser.dtr = ser.rts = False  # do not hold the board in reset or in download mode
    ser.open()
    ser.reset_input_buffer()
    if reset:
        ser.rts = True  # EN low: the same hard-reset sequence esptool uses
        time.sleep(0.1)
        ser.rts = False

    out = {"info": [], "scan": [], "stat": [], "link": [], "txstat": [], "csi": [], "other": [],
           "lines": 0, "bad_lines": 0, "bad_csi": 0, "bad_examples": [], "crc": False}
    deadline = time.monotonic() + seconds + 15  # boot + channel survey take a few seconds
    started = False
    pending = b""
    while time.monotonic() < deadline:
        # Read everything already waiting in one call instead of byte by byte.
        chunk = ser.read(max(1, ser.in_waiting))
        if not chunk:
            continue
        *lines, pending = (pending + chunk).split(b"\n")
        for raw in lines:
            line = raw.decode("ascii", errors="replace").strip()
            tag = line.split(",", 1)[0]
            if tag not in TAGS:
                if line:
                    out["other"].append(line)
                continue
            out["lines"] += 1
            text, crc = check_crc(line)
            if crc == "ok":
                out["crc"] = True
            elif crc == "bad" or out["crc"]:  # once lines carry checksums, one without is damaged too
                out["bad_lines"] += 1
                if len(out["bad_examples"]) < 3:
                    out["bad_examples"].append(line)
                continue
            parts = text.split(",")
            if tag in ("CSI", "C", "STAT", "LINK", "TXSTAT") and not started:
                started = True
                deadline = time.monotonic() + seconds
            if tag in ("CSI", "C"):
                rec = parse_csi(parts) if tag == "CSI" else parse_compact(parts)
                if rec is None:
                    out["bad_csi"] += 1
                    if len(out["bad_examples"]) < 3:
                        out["bad_examples"].append(line)
                else:
                    out["csi"].append(rec)
            elif tag == "INFO":
                out["info"].append(text)
            elif tag == "SCAN":
                out["scan"].append(parts)
            elif tag == "STAT":
                out["stat"].append(parts)
            elif tag == "LINK":
                out["link"].append(parts)
            elif tag == "TXSTAT":
                out["txstat"].append(parts)
            else:
                out["other"].append(line)
    ser.close()
    return out


def report_link(recs: list[dict], expect_hz: float, label: str, stats: dict | None = None) -> list[tuple[bool, str]]:
    """Print the CSI-stream section for one TX's packets and return its checks (stats gets the numbers)."""
    n = len(recs)
    f = {k: np.array([r[k] for r in recs]) for k in CSI_KEYS}
    ts = unwrap_us(f["rx_us"])
    span_s = ts[-1] / 1e6
    rate = (n - 1) / span_s if span_s > 0 else 0.0
    seqs = f["seq"][f["seq"] >= 0]
    seq_ok = len(seqs) / n
    tx_reboots = int(np.sum(np.diff(seqs) < 0))  # seq restarting from 0: TX reset (e.g. battery brown-out)
    expected, received = seq_loss(seqs) if len(seqs) else (0, 0)
    loss = 1 - received / expected if expected else 1.0
    ht20 = np.mean((f["sig_mode"] == 1) & (f["cwb"] == 0))
    complete = np.mean([r["complete"] for r in recs])
    lengths = sorted(set(f["len"].tolist()))
    dt_ms = np.diff(ts) / 1000

    print(f"\n== CSI stream from {label} ({span_s:.1f} s) ==")
    print(f"  packets: {n}  ->  {rate:.1f}/s (expected {expect_hz:g})")
    print(f"  packet loss from seq gaps: {100 * loss:.2f} %  ({received} of {expected})   "
          f"TX reboots seen: {tx_reboots}")
    if tx_reboots:
        print("  ! The TX restarted during the capture. On battery this usually means a brown-out: recharge the cell.")
    if 0.4 * expect_hz < rate < 0.6 * expect_hz:
        print(f"  ! About half the expected rate: is {label} still on firmware 0.3.x (50 Hz)? Reflash it with 0.4.0.")
    print(f"  RSSI: mean {f['rssi'].mean():.1f} dBm, std {f['rssi'].std():.1f}, "
          f"range {f['rssi'].min()}..{f['rssi'].max()}; noise floor {np.median(f['noise_floor']):.0f} dBm")
    print(f"  HT 20 MHz frames: {100 * ht20:.1f} %   complete CSI records (LLTF + HT-LTF): {100 * complete:.1f} % "
          f"(bytes per record: {lengths})   MCS values: {sorted(set(f['mcs'].tolist()))}")
    print(f"  first_word_invalid: {100 * np.mean(f['first_word_invalid'] == 1):.1f} %   "
          f"rx_state != 0: {100 * np.mean(f['rx_state'] != 0):.1f} %")
    if len(dt_ms):
        print(f"  time between packets (RX clock): mean {dt_ms.mean():.2f} ms, "
              f"std {dt_ms.std():.2f} ms, max {dt_ms.max():.1f} ms")

    full = [r for r in recs if r.get("ll_iq") is not None]
    if full:
        amp = lltf_amplitudes(full)
        keep = np.ones(len(LLTF_K), dtype=bool)
        if np.any(f["first_word_invalid"] == 1):
            keep[LLTF_K.index(1)] = False  # k = +1 sits in the invalid first word
        print("  Mean LLTF amplitude per subcarrier (k = -26 ... -1 | 1 ... 26; '·' = invalid):")
        spark = sparkline(amp.mean(axis=0), keep)
        print(f"    -26 {spark[:26]} | {spark[26:]} +26")
        a = amp[:, keep]
        norm = a / a.mean(axis=1, keepdims=True)  # remove the per-packet scale (AGC, auto-scaling)
        variation = float(np.median(norm.std(axis=0) / norm.mean(axis=0)))
        print(f"  temporal variation (median over subcarriers, per-packet normalised): {variation:.3f}"
              "   <- compare: everyone still vs. someone walking between the boards")

    if stats is not None:
        stats.update(packets=n, rate=round(rate, 1), loss=round(loss, 4), reboots=tx_reboots,
                     rssi=round(float(f["rssi"].mean()), 1))
    return [
        (rate >= 0.9 * expect_hz, f"{label}: packet rate {rate:.1f}/s >= {0.9 * expect_hz:g}/s"
         + (" (half rate: still on firmware 0.3.x? reflash it)" if 0.4 * expect_hz < rate < 0.6 * expect_hz else "")),
        (seq_ok >= 0.99, f"{label}: sequence number present in {100 * seq_ok:.1f} % of packets"),
        (loss < 0.05, f"{label}: packet loss {100 * loss:.2f} % < 5 %"),
        (tx_reboots == 0, f"{label}: TX did not reboot during the capture ({tx_reboots} reboots)"),
        (ht20 >= 0.99, f"{label}: HT 20 MHz frames {100 * ht20:.1f} % >= 99 %"),
        (complete >= 0.99, f"{label}: complete CSI records (LLTF + HT-LTF) {100 * complete:.1f} % >= 99 %"),
    ]


def report(out: dict, expect_hz: float | None, expect_tx: list[int], summary: dict | None = None) -> bool:
    """Print the report; summary (if given) is filled with the numbers and verdicts, per TX."""
    checks: list[tuple[bool, str]] = []
    per_tx: dict[int, dict] = {}

    info = {}
    for line in out["info"]:
        info.update(kv(line))
    if out["info"]:
        print("== Board ==")
        for line in out["info"]:
            print("  " + ", ".join(f"{k}={v}" for k, v in kv(line).items()))
    if expect_hz is None:  # per-TX rate: RX banner tx_rate_hz (fw >= 0.3.0), TX banner rate_hz
        expect_hz = float(info.get("tx_rate_hz") or info.get("rate_hz") or DEFAULT_HZ)

    if out["scan"]:
        link_ch = int(info.get("channel", 0))
        print("\n== Channel survey: Wi-Fi access points heard at boot ==")
        print("  ch  APs  strongest  HT40")
        for p in out["scan"]:
            ch, n, best, ht40 = map(int, p[1:5])
            strongest = f"{best} dBm" if n else "-"
            mark = "   <- link channel" if ch == link_ch else ""
            print(f"  {ch:>2}  {n:>3}  {strongest:>9}  {ht40:>4}{mark}")

    if out["stat"]:
        first, last = out["stat"][0], out["stat"][-1]
        uptime_ms, csi_frames, other_frames, lost, qdrops, no_seq, qmax = map(int, last[1:8])
        span_s = (uptime_ms - int(first[1])) / 1000
        other_rate = (other_frames - int(first[3])) / span_s if span_s > 0 else float("nan")
        air_loss = lost / (csi_frames + lost) if csi_frames + lost else 0.0
        print("\n== RX device counters (last STAT line, all TXs together) ==")
        print(f"  CSI records from our TXs: {csi_frames}, lost over the air: {lost} ({100 * air_loss:.1f} %), "
              f"queue drops: {qdrops}, missing seq: {no_seq}, queue high-water: {qmax}/64")
        print(f"  frames from other devices on the link channel: {other_rate:.0f}/s")
        checks.append((qdrops == 0, f"RX print queue dropped nothing ({qdrops} drops)"))
        last_link: dict[int, list[str]] = {}
        for parts in out["link"]:  # LINK,uptime_ms,tx_id,csi_frames,lost,no_seq (fw >= 0.3.0)
            last_link[int(parts[2])] = parts
        for tx in sorted(last_link):
            frames, l_lost, l_no_seq = map(int, last_link[tx][3:6])
            l_loss = l_lost / (frames + l_lost) if frames + l_lost else 0.0
            print(f"  TX{tx}: CSI records {frames}, lost over the air {l_lost} ({100 * l_loss:.1f} %), "
                  f"missing seq {l_no_seq}")

    recs = out["csi"]
    heard = sorted({r["tx_id"] for r in recs})
    if recs:
        for tx in heard:
            per_tx[tx] = {"heard": True}
            tx_checks = report_link([r for r in recs if r["tx_id"] == tx], expect_hz, f"TX{tx}", per_tx[tx])
            per_tx[tx]["ok"] = all(ok for ok, _ in tx_checks)
            per_tx[tx]["fails"] = [text for ok, text in tx_checks if not ok]
            checks += tx_checks
        print()
        if out["crc"]:
            pct = 100 * out["bad_lines"] / max(out["lines"], 1)
            print(f"  serial link: {out['bad_lines']} of {out['lines']} lines failed the checksum ({pct:.2f} %), "
                  f"malformed CSI after checksum: {out['bad_csi']}")
        else:
            print(f"  serial link: no checksums (firmware older than 0.2.0); malformed CSI lines: {out['bad_csi']}")
        for line in out["bad_examples"]:
            print(f"    e.g. ({len(line)} chars) {line[:100]}")
        n = len(recs)
        checks.append((out["bad_csi"] == 0 if out["crc"] else out["bad_csi"] <= 0.01 * n,
                       f"malformed CSI lines: {out['bad_csi']}"))
        if out["crc"]:
            pct = 100 * out["bad_lines"] / max(out["lines"], 1)
            checks.append((pct <= 0.5, f"serial corruption {pct:.2f} % <= 0.5 % of lines"))
        n_tx = int(info.get("n_tx", 1))
        missing = [t for t in range(1, n_tx + 1) if t not in heard]
        print(f"  TXs heard: {', '.join(f'TX{t}' for t in heard)}"
              + (f"   not heard: {', '.join(f'TX{t}' for t in missing)}" if missing else ""))
    for tx in expect_tx:
        if tx not in heard:
            checks.append((False, f"TX{tx} heard (--expect-tx)"))

    if out["txstat"]:
        first, last = out["txstat"][0], out["txstat"][-1]
        span_s = (int(last[1]) - int(first[1])) / 1000
        ok = int(last[3]) - int(first[3])
        err = int(last[4]) - int(first[4])
        label = f"TX{info['tx_id']}" if "tx_id" in info else "TX"
        print(f"\n== {label} send statistics ==")
        if span_s > 0:
            rate = (ok + err) / span_s
            print(f"  send attempts: {rate:.1f}/s over {span_s:.0f} s, errors: {err} of {ok + err}")
            checks += [
                (rate >= 0.9 * expect_hz, f"TX send rate {rate:.1f}/s >= {0.9 * expect_hz:g}/s"),
                (err <= 0.01 * max(ok + err, 1), f"TX send errors {err} <= 1 %"),
            ]
        else:
            print("  only one TXSTAT line: capture longer (--seconds)")

    if not recs and not out["txstat"]:
        if out["stat"]:
            checks.append((False, "CSI packets received from a TX"))
            print("\nThe RX is alive but hears no CSI from our TXs. Check that the TXs are powered, "
                  "flashed with csi_tx of the same firmware version, and built with the same channel (INFO channel=).")
        else:
            checks.append((False, "board sends INFO/STAT/CSI/TXSTAT lines"))
            print(f"\nNo protocol lines. Wrong port, board not flashed, or baud mismatch? "
                  f"{len(out['other'])} other lines, e.g.:")
            for line in out["other"][:5]:
                print("   ", line[:120])

    print("\n== Checks ==")
    for ok, text in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {text}")
    all_ok = bool(checks) and all(ok for ok, _ in checks)
    print(f"\nRESULT: {'PASS' if all_ok else 'FAIL'}")
    if summary is not None:
        n_tx = int(info.get("n_tx", 1)) if info.get("fw") == "csi_rx" else 0
        for tx in range(1, n_tx + 1):
            per_tx.setdefault(tx, {"heard": False, "ok": False, "fails": [f"TX{tx} not heard"]})
        summary.update(result=all_ok, board=info, rx_alive=bool(out["stat"]), expect_hz=expect_hz,
                       tx={str(tx): v for tx, v in sorted(per_tx.items())},
                       fails=[text for ok, text in checks if not ok],
                       serial_lines=out["lines"], bad_lines=out["bad_lines"])
    return all_ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True, help="serial port, e.g. /dev/cu.usbserial-1240")
    ap.add_argument("--baud", type=int, default=BAUD, help=f"serial speed (default {BAUD})")
    ap.add_argument("--seconds", type=float, default=10.0, help="capture length once data flows (default 10)")
    ap.add_argument("--expect-hz", type=float, default=None,
                    help=f"packet rate of each TX (default: from the boot banner, else {DEFAULT_HZ:g})")
    ap.add_argument("--expect-tx", default="",
                    help="comma-separated TX IDs that must be heard, e.g. 1,2,3 (default: check the TXs heard)")
    ap.add_argument("--no-reset", action="store_true", help="do not reboot the board on connect")
    ap.add_argument("--json", metavar="PATH", help="also write the results as JSON (used by tools/room_test.sh)")
    args = ap.parse_args()
    try:
        expect_tx = [int(t) for t in args.expect_tx.split(",") if t.strip()]
    except ValueError:
        ap.error("--expect-tx takes TX IDs such as 1,2,3")
    try:
        out = capture(args.port, args.baud, args.seconds, reset=not args.no_reset)
    except serial.SerialException as e:
        print(f"Cannot open {args.port}: {e}\nIs another program (e.g. idf.py monitor) using the port?")
        return 2
    summary: dict = {}
    ok = report(out, args.expect_hz, expect_tx, summary)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
