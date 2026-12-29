"""Per-packet cache of a session's raw stream, for the night's analyses (read-only on the raw file).

For each link: arrival time t (float64), sequence number seq (int64), rssi (int16) and the per-packet normalised amplitude
of the 107 usable subcarriers (each packet's amplitudes divided by their mean over BOTH training fields, as the raw-trace
builder does; the page divides each field by its own mean: set CSI_PERFIELD=1 to get that from window()),
stored as float16 .npy files that load memory-mapped.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/ampcache.py SESSION_STAMP CACHE_DIR     # build
    import ampcache; c = ampcache.load(CACHE_DIR, stamp); t, seq, rssi, amp = ampcache.window(c, tx, a, b)
"""
import base64
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
GOOD = np.array([i for i in range(108) if i != 26])
LF = np.array([0] * 52 + [1] * 56)[GOOD]               # training field per column: 0 legacy LTF, 1 HT-LTF
TXS = (1, 2, 3)


def _flush(raw, out):
    if not raw:
        return
    a = np.frombuffer(b"".join(raw), dtype=np.int8).reshape(-1, 108, 2).astype(np.float32)
    amp = np.hypot(a[:, GOOD, 0], a[:, GOOD, 1]); m = amp.mean(1, keepdims=True)
    ok = m[:, 0] > 0
    out.append((ok, (amp / np.where(m > 0, m, 1)).astype(np.float16)))
    raw.clear()


def build(stamp, cache):
    side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); raw_path = ROOT / "phase1/data" / side["raw_file"]
    meta = {tx: ([], [], []) for tx in TXS}; raw = {tx: [] for tx in TXS}; amps = {tx: [] for tx in TXS}
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,":
                continue
            try:
                t = float(line[:sp]); p = line[sp + 1:].split(b",", 7)
                tx, seq, rssi = int(p[1]), int(p[2]), int(p[4]); y = base64.b64decode(p[7].split(b"*")[0])
            except Exception:
                continue
            if len(y) != 216 or tx not in raw:
                continue
            meta[tx][0].append(t); meta[tx][1].append(seq); meta[tx][2].append(rssi); raw[tx].append(y)
            if len(raw[tx]) >= 100000:
                _flush(raw[tx], amps[tx])
    d = Path(cache) / stamp; d.mkdir(parents=True, exist_ok=True)
    for tx in TXS:
        _flush(raw[tx], amps[tx])
        ok = np.concatenate([o for o, _ in amps[tx]]); A = np.concatenate([x for _, x in amps[tx]])
        t = np.array(meta[tx][0]); s = np.array(meta[tx][1], dtype=np.int64); r = np.array(meta[tx][2], dtype=np.int16)
        o = np.argsort(t[ok], kind="stable")
        np.save(d / f"tx{tx}_t.npy", t[ok][o]); np.save(d / f"tx{tx}_seq.npy", s[ok][o]); np.save(d / f"tx{tx}_rssi.npy", r[ok][o]); np.save(d / f"tx{tx}_amp.npy", A[ok][o])
        print(f"{stamp} TX{tx}: {ok.sum()} packets")


def load(cache, stamp):
    d = Path(cache) / stamp
    return {tx: tuple(np.load(d / f"tx{tx}_{k}.npy", mmap_mode="r") for k in ("t", "seq", "rssi", "amp")) for tx in TXS}


def perfield(amp):
    """Each training field of a packet divided by its own mean (the page's parse_record does this); the cache stores the
    amplitudes divided by the mean over both fields together."""
    out = np.array(amp, dtype=np.float64)
    for f in (0, 1):
        m = LF == f; out[:, m] = out[:, m] / np.maximum(out[:, m].mean(1, keepdims=True), 1e-9)
    return out


def window(c, tx, a, b):
    """Packets of link tx in [a, b): time, sequence number, RSSI, normalised amplitude. With the environment variable
    CSI_PERFIELD=1 the amplitude is normalised per training field (the page's way), else over both fields together."""
    t, seq, rssi, amp = c[tx]; i, j = np.searchsorted(t, [a, b])
    A = np.asarray(amp[i:j], dtype=np.float64)
    if os.environ.get("CSI_PERFIELD") == "1":
        A = perfield(A)
    return np.asarray(t[i:j]), np.asarray(seq[i:j]), np.asarray(rssi[i:j]), A


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
