"""Reader for the public WiCount dataset (Zhao et al., CSI-BERT2, IEEE TMC 2025; Hugging Face RS2002/WiCount), downloaded
on 2026-12-22 into data/external/wicount/ (outside git; source, licence note and checksums in
its README).

Format decisions, from the dataset card and the files' structure (no statistic of the CSI split by people count):
- One CSV per 60 s recording, in data/<people>/; every second line is empty. Columns: type, seq (the logger's row
  count), timestamp (host clock, UTC+8), ..., mac, rssi, ..., local_timestamp (the receiver's microseconds), ..., len,
  first_word_invalid, data. Every row has len 104, sig_mode 0 (legacy), cwb 0 (20 MHz), channel 12, one transmitter
  address (d4:da:21:98:07:d9).
- data holds 52 subcarriers as (real, imaginary) pairs ("a[2i] + a[2i+1]j", the card), in the order k = -26..-1,
  +1..+26: the mean phase step between neighbouring positions is small and smooth everywhere, also across the middle
  (it would jump if the halves were swapped).
- No transmitter sequence number; rows arrive about 87 a second with gaps of 5-20 ms. seq here is the row index, so
  every pair of neighbouring rows counts as consecutive. The microsecond clock is unwrapped (32-bit).

    import wicount; recs = wicount.recordings(ROOT / "data/external/wicount/unzipped"); d = wicount.cached(rec["path"], CACHE)
"""
import csv
from datetime import datetime
from pathlib import Path
import numpy as np

csv.field_size_limit(10 ** 7)
K52 = np.array(list(range(-26, 0)) + list(range(1, 27)))


def recordings(root):
    out = []
    for p in sorted(Path(root).glob("data/*/*.csv")):
        start = datetime.strptime(p.name[:23], "%Y-%m-%d_%H-%M-%S-%f")
        out.append(dict(people=int(p.parent.name), path=str(p), name=p.name, start=start, clock=start.strftime("%H:%M:%S")))
    return sorted(out, key=lambda r: r["start"])


def parse(path):
    """-> dict(t seconds from the first row, seq row index, csi complex64 (n, 52) in K52 order, rssi, rows, damaged)"""
    ts, data, rssi, damaged = [], [], [], 0
    with open(path, newline="") as f:
        r = csv.reader(f); head = next(r); ix = {h: i for i, h in enumerate(head)}
        for row in r:
            if not row: continue
            if len(row) != len(head) or row[ix["type"]] != "CSI_DATA" or row[ix["len"]] != "104": damaged += 1; continue
            s = row[ix["data"]].strip()[1:-1]
            if s.count(",") != 103: damaged += 1; continue
            ts.append(int(row[ix["local_timestamp"]])); data.append(s); rssi.append(int(row[ix["rssi"]]))
    n = len(ts); raw = np.array(",".join(data).split(","), dtype=np.float32).reshape(n, 52, 2)
    csi = (raw[..., 0] + 1j * raw[..., 1]).astype(np.complex64)
    t = np.array(ts, dtype=np.int64); d = np.diff(t); d[d < -2 ** 31] += 2 ** 32; d[d < 0] = 0
    tt = np.concatenate([[0], np.cumsum(d)]).astype(np.float64) / 1e6
    return dict(t=tt, seq=np.arange(n, dtype=np.int64), csi=csi, rssi=np.array(rssi, dtype=np.int16), rows=n, damaged=damaged)


def cached(path, cache_dir):
    """parse once and keep the arrays as an uncompressed .npz (plain arrays, loaded without pickle)"""
    path = Path(path); c = Path(cache_dir) / ("wicount__" + path.parent.name + "__" + path.stem + ".npz")
    if c.exists():
        z = np.load(c, allow_pickle=False); return {k: (z[k] if z[k].ndim else z[k].item()) for k in z.files}
    d = parse(path); c.parent.mkdir(parents=True, exist_ok=True); np.savez(c, **d); return d
