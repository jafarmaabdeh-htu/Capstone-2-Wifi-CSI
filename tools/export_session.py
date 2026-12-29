#!/usr/bin/env python3
"""Export recorded sessions for the models (Phase 1; D-035 data rules, D-037 gap handling).

For every segment of a session (baseline, teach, blind test) it writes one NPZ file with, per link, the
raw packets (host time, sequence number, RSSI, noise floor, CSI as int8 real / imaginary on 108
subcarriers, an interference flag) and the same CSI on a uniform grid of one slot per sequence number
(100 Hz), with short gaps interpolated and long ones masked. One CSV row per segment gives its labels and
context (site, session, person, baseline, place, activity, people, floor mark and distances, doors,
firmware, git commit, trims, quality checks). numpy only, offline. Layout: docs/data_format.md.

    ~/.venvs/csi-wifi/bin/python tools/export_session.py phase1/data/STAMP_session.json
    ~/.venvs/csi-wifi/bin/python tools/export_session.py phase1/data/*_session.json --out phase1/export
    ~/.venvs/csi-wifi/bin/python tools/export_session.py phase1/data/STAMP_room_test.csi.txt --whole

--whole exports a recording without session segments (e.g. a room-demo run) as one unlabelled segment.
The recordings and sidecars are only read, never changed.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SITES_DIR = ROOT / "phase1" / "sites"
EXPORT_VERSION = 1
DEFAULT_SITE, SITE_ALIASES = "home-downstairs", {"site-1": "home-downstairs"}
# the 108 subcarriers that carry signal, in this order: LLTF k = -26..-1, +1..+26, then HT-LTF k = -28..-1, +1..+28
LL_K = list(range(-26, 0)) + list(range(1, 27))
HT_K = list(range(-28, 0)) + list(range(1, 29))
K = np.array(LL_K + HT_K, dtype=np.int16)
LTF = np.array([0] * len(LL_K) + [1] * len(HT_K), dtype=np.int8)          # 0 = LLTF, 1 = HT-LTF
HW = np.array([64 + k if k < 0 else k for k in LL_K] + [64 + (64 + k if k < 0 else k) for k in HT_K])  # format 3 rows
MAX_INTERP = 5          # D-037: gaps of up to 5 missing packets (50 ms at 100 Hz) are interpolated
LOSS_WIN, LOSS_ON = 3.0, 0.10   # D-036: a packet is flagged when its link lost > 10 % over the 3 s before it
PROX_BINS = ((1.0, "very close"), (2.5, "close"), (float("inf"), "far"))   # Q12: < 1 m, 1 to 2.5 m, > 2.5 m


def check_crc(line: str) -> tuple[str, bool]:
    body, sep, crc = line.rpartition("*")
    try:
        return body, bool(sep) and len(crc) == 4 and int(crc, 16) == binascii.crc_hqx(body.encode("ascii", "replace"), 0xFFFF)
    except ValueError:
        return body, False


def parse(text: str):
    """A serial CSI line -> (tx, seq, rx_us, rssi, noise_floor, iq[108, 2] int8 as real, imag) or None.
    Format 4 ('C' lines) and format 3 / 2 ('CSI' lines); damaged lines (bad checksum) are skipped."""
    body, ok = check_crc(text)
    if not ok:
        return None
    p = body.split(",")
    try:
        if p[0] == "C" and len(p) == 8:
            raw = base64.b64decode(p[7], validate=True)
            if len(raw) != 216:
                return None
            pairs = np.frombuffer(raw, dtype=np.int8).reshape(108, 2)
            tx, seq, rx_us, rssi, nf = int(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5])
        elif p[0] == "CSI" and len(p) in (16, 17):
            off = 1 if len(p) == 17 else 0
            raw = base64.b64decode(p[-1], validate=True)
            if int(p[14 + off]) != 256 or len(raw) != 256:
                return None
            pairs = np.frombuffer(raw, dtype=np.int8).reshape(128, 2)[HW]
            tx = int(p[1]) if off else 1
            seq, rx_us, rssi, nf = int(p[1 + off]), int(p[2 + off]), int(p[3 + off]), int(p[4 + off])
        else:
            return None
    except (ValueError, binascii.Error, IndexError):
        return None
    iq = np.empty((108, 2), dtype=np.int8)
    iq[:, 0], iq[:, 1] = pairs[:, 1], pairs[:, 0]        # the ESP32 sends (imag, real): store (real, imag)
    return tx, seq, rx_us, rssi, nf, iq


def lossy_flags(t: np.ndarray, seq: np.ndarray) -> np.ndarray:
    """D-036 rule per packet: more than 10 % of this link's packets lost over the 3 s before it."""
    out = np.zeros(len(t), dtype=bool)
    lo = np.searchsorted(t, t - LOSS_WIN, side="right")
    for i in range(len(t)):
        j = lo[i]
        if i - j >= 1 and seq[i] > seq[j]:
            out[i] = 1 - (i - j + 1) / (seq[i] - seq[j] + 1) > LOSS_ON
    return out


def grid(t: np.ndarray, seq: np.ndarray, iq: np.ndarray, rssi: np.ndarray) -> dict:
    """D-037: one slot per sequence number (100 Hz). Gaps of up to MAX_INTERP packets are filled by linear
    interpolation of real and imaginary parts (rounded to int8, like the measurements) and RSSI; longer gaps
    stay empty. mask: 1 measured, 2 interpolated, 0 missing. A TX restart (sequence going back) starts a new
    run; slot times come from a straight-line fit of host time against sequence number within each run."""
    parts = {k: [] for k in ("seq", "t", "iq", "rssi", "mask", "run")}
    if len(seq) == 0:
        return {f"grid_{k}": np.zeros(0) for k in parts}
    cuts = np.where(np.diff(seq.astype(np.int64)) <= 0)[0] + 1
    for r, (a, b) in enumerate(zip(np.r_[0, cuts], np.r_[cuts, len(seq)])):
        s, tt, x, rs = seq[a:b].astype(np.int64), t[a:b], iq[a:b].astype(np.float32), rssi[a:b].astype(np.float32)
        n = int(s[-1] - s[0] + 1)
        pos = s - s[0]
        gi = np.zeros((n, 108, 2), dtype=np.int8)
        gr = np.zeros(n, dtype=np.float32)
        gm = np.zeros(n, dtype=np.uint8)
        gi[pos], gr[pos], gm[pos] = iq[a:b], rs, 1
        for k in range(len(pos) - 1):
            gap = pos[k + 1] - pos[k] - 1
            if 0 < gap <= MAX_INTERP:
                w = (np.arange(1, gap + 1) / (gap + 1))[:, None, None]
                gi[pos[k] + 1:pos[k + 1]] = np.rint(x[k] * (1 - w) + x[k + 1] * w).astype(np.int8)
                gr[pos[k] + 1:pos[k + 1]] = rs[k] * (1 - w[:, 0, 0]) + rs[k + 1] * w[:, 0, 0]
                gm[pos[k] + 1:pos[k + 1]] = 2
        slope, icpt = np.polyfit(s, tt, 1) if len(s) > 2 else (0.01, tt[0] - 0.01 * s[0])
        gs = np.arange(s[0], s[-1] + 1)
        for key, val in (("seq", gs), ("t", icpt + slope * gs), ("iq", gi), ("rssi", gr), ("mask", gm),
                         ("run", np.full(n, r, dtype=np.int16))):
            parts[key].append(val)
    return {f"grid_{k}": np.concatenate(v) for k, v in parts.items()}


def load_site(site: str) -> dict:
    try:
        return json.loads((SITES_DIR / f"{site}.json").read_text())
    except (OSError, ValueError):
        return {"id": site}


def mark_info(site_info: dict, mark: str) -> dict:
    """Distances from a floor mark to each board (site file "marks", item 3 of Phase 1), the nearest board
    and its proximity bin (Q12)."""
    m = (site_info.get("marks") or {}).get(mark or "")
    if not m or not m.get("dist_m"):
        return {}
    d = {b: float(v) for b, v in m["dist_m"].items() if v is not None}
    if not d:
        return {}
    near = min(d, key=d.get)
    prox = next(name for limit, name in PROX_BINS if d[near] < limit)
    return {"mark_room": m.get("room"), "dist_m": d, "nearest_board": near, "proximity": prox}


def session_segments(side: dict, edits: dict) -> list[dict]:
    out = []
    for s in side.get("segments", []):
        if s.get("t_start") is None or s.get("t_stop") is None:
            continue
        e = (edits.get("segments") or {}).get(str(s["id"]), {})
        g = dict(s)
        g["trim"] = list(e.get("trim") or s.get("trim") or [0, 0])
        g["deleted"] = bool(e.get("deleted", s.get("deleted", False)))
        g["truth"] = e.get("truth", s.get("truth"))
        out.append(g)
    return out


def export(path: Path, out_root: Path, whole: bool = False) -> list[dict]:
    if path.suffix == ".json":
        side_path = path
        side = json.loads(side_path.read_text())
        raw_path = side_path.parent / side["raw_file"]
        edits_path = side_path.with_name(side_path.stem + ".edits.json")
        edits = json.loads(edits_path.read_text()) if edits_path.exists() else {}
        stamp = side_path.stem
    else:
        raw_path, side, edits, stamp = path, {}, {}, path.name.replace(".csi.txt", "")
    site = SITE_ALIASES.get(side.get("site"), side.get("site")) or DEFAULT_SITE
    site_info = side.get("site_info") or load_site(site)
    segs = session_segments(side, edits) if not whole else []
    # one pass over the raw stream: every packet with its host time
    rows = {}
    first_t = last_t = None
    with open(raw_path, encoding="ascii", errors="replace") as fh:
        for line in fh:
            if line[0] == "#":
                continue
            ts, _, text = line.partition(" ")
            try:
                t = float(ts)
            except ValueError:
                continue
            r = parse(text.strip())
            if r is None:
                continue
            first_t = t if first_t is None else first_t
            last_t = t
            rows.setdefault(r[0], []).append((t,) + r[1:])
    if whole or not segs:
        segs = [{"id": 0, "kind": "whole", "t_start": first_t, "t_stop": last_t, "trim": [0, 0], "deleted": False,
                 "duration": round((last_t or 0) - (first_t or 0), 1)}]
    links = {}
    for tx, rr in rows.items():
        links[tx] = {"t": np.array([x[0] for x in rr]), "seq": np.array([x[1] for x in rr], dtype=np.int64),
                     "rx_us": np.array([x[2] for x in rr], dtype=np.int64), "rssi": np.array([x[3] for x in rr], dtype=np.int16),
                     "nf": np.array([x[4] for x in rr], dtype=np.int16), "iq": np.stack([x[5] for x in rr])}
    out_dir = out_root / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    banner = side.get("board_banner") or {}
    index = []
    for g in segs:
        t0, t1 = float(g["t_start"]), float(g["t_stop"])
        a, b = g.get("trim") or [0, 0]
        arrays = {"k": K, "ltf": LTF, "span": np.array([t0, t1]), "used": np.array([t0 + a, t1 - b]),
                  "export_version": np.array(EXPORT_VERSION)}
        per_link = {}
        for tx, L in sorted(links.items()):
            m = (L["t"] >= t0) & (L["t"] <= t1)
            if not m.any():
                continue
            t, seq = L["t"][m], L["seq"][m]
            arrays.update({f"tx{tx}_t": t, f"tx{tx}_seq": seq.astype(np.uint32), f"tx{tx}_rx_us": L["rx_us"][m],
                           f"tx{tx}_rssi": L["rssi"][m].astype(np.int8), f"tx{tx}_nf": L["nf"][m].astype(np.int8),
                           f"tx{tx}_iq": L["iq"][m], f"tx{tx}_lossy": lossy_flags(t, seq)})
            gd = grid(t, seq, L["iq"][m], L["rssi"][m])
            arrays.update({f"tx{tx}_{k}": v for k, v in gd.items()})
            n_slots = len(gd["grid_mask"])
            per_link[tx] = {"packets": int(m.sum()), "slots": n_slots,
                            "loss": round(1 - int(m.sum()) / max(n_slots, 1), 4),
                            "interpolated": int((gd["grid_mask"] == 2).sum()), "missing": int((gd["grid_mask"] == 0).sum()),
                            "lossy_share": round(float(arrays[f"tx{tx}_lossy"].mean()), 4)}
        fname = f"seg{int(g['id']):03d}_{g['kind']}.npz"
        np.savez_compressed(out_dir / fname, **arrays)
        if g.get("mark_dist"):                       # distances stored with the step when it was recorded
            d = {b: float(v) for b, v in g["mark_dist"].items()}
            near = min(d, key=d.get)
            mi = {"mark_room": ((site_info.get("marks") or {}).get(g.get("mark")) or {}).get("room"), "dist_m": d,
                  "nearest_board": near, "proximity": next(name for limit, name in PROX_BINS if d[near] < limit)}
        else:
            mi = mark_info(site_info, g.get("mark"))
        row = {"session": stamp, "site": site, "person": g.get("person") or side.get("person") or "P1",
               "segment": g["id"], "kind": g["kind"], "deleted": g.get("deleted", False),
               "place": g.get("place") or "", "activity": g.get("activity") or "", "n_people": g.get("people") or "",
               "truth": g.get("truth") or "", "predicted": g.get("predicted") or "",
               "note": g.get("note") or "", "mark": g.get("mark") or "", "mark_room": mi.get("mark_room") or "",
               "nearest_board": mi.get("nearest_board", ""), "proximity": mi.get("proximity", ""),
               "dist_m": json.dumps(mi.get("dist_m", {})) if mi else "",
               "doors": g.get("doors") or side.get("doors") or "", "baseline_id": g.get("baseline_id", ""),
               "start_wall": g.get("start_wall") or "", "t_start": round(t0, 3), "t_stop": round(t1, 3),
               "duration_s": g.get("duration") or round(t1 - t0, 1), "trim_start_s": a, "trim_end_s": b,
               "used_s": round(max(0.0, t1 - b - t0 - a), 1), "record_for": g.get("record_for") or "",
               "stopped_by": g.get("stopped_by") or "", "rx_fw": banner.get("ver", ""),
               "tx_rate_hz": banner.get("tx_rate_hz", ""), "git_commit": (side.get("git") or {}).get("commit", ""),
               "git_dirty": (side.get("git") or {}).get("dirty", ""),
               "quality": "; ".join(g.get("quality") or []), "links": json.dumps(per_link), "file": f"{stamp}/{fname}"}
        index.append(row)
    meta = {"export_version": EXPORT_VERSION, "exported": datetime.now().isoformat(timespec="seconds"),
            "session": stamp, "raw_file": raw_path.name, "site": site, "site_info": site_info,
            "person": side.get("person") or "P1", "board_banner": banner, "git": side.get("git"),
            "baseline": side.get("baseline"), "model": side.get("model"), "doors": side.get("doors"),
            "gap_rule": {"max_interpolated_packets": MAX_INTERP}, "loss_rule": {"window_s": LOSS_WIN, "over": LOSS_ON}}
    (out_dir / "session.json").write_text(json.dumps(meta, indent=2, default=str) + "\n")
    with open(out_dir / "index.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(index[0].keys()))
        w.writeheader(); w.writerows(index)
    return index


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sessions", type=Path, nargs="+", help="session sidecars (.json), or raw .csi.txt files with --whole")
    ap.add_argument("--out", type=Path, default=ROOT / "phase1" / "export", help="output folder (default phase1/export)")
    ap.add_argument("--whole", action="store_true", help="export each recording as one unlabelled segment")
    a = ap.parse_args()
    all_rows = []
    for p in a.sessions:
        if p.name.endswith((".model.json", ".edits.json")):
            continue
        rows = export(p, a.out, a.whole)
        all_rows += rows
        print(f"{p.name}: {len(rows)} segments -> {a.out / rows[0]['file'].split('/')[0]}")
    # the combined index of everything exported so far
    combined = []
    for f in sorted(a.out.glob("*/index.csv")):
        with open(f, newline="") as fh:
            combined += list(csv.DictReader(fh))
    if combined:
        keys = list(combined[0].keys())
        with open(a.out / "index.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader(); w.writerows(combined)
        print(f"combined index: {a.out / 'index.csv'} ({len(combined)} segments)")


if __name__ == "__main__":
    sys.exit(main())
