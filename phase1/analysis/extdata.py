"""Reader for the two public ESP32 CSI datasets (3DO, Wallhack1.8k; Strohmayer and Kampel, TU Wien), downloaded on
2026-12-22 into data/external/ (outside git; source, licence and md5 in each folder's README).

Both store the esp-csi console format, one row per packet: type,id,mac,rssi,rate,sig_mode,...,local_timestamp,...,len,
first_word,data,class[,x,y,z]. This module only parses that text (csv module, no pickle, no code from the archives) and
maps each packet onto our own 108-subcarrier layout, so that the frozen statistics of score_next_session.py apply
unchanged. Format decisions, taken from the authors' documentation and the files' headers and null positions, not from
any statistic of the CSI:

- "data" holds 128 complex values as (imaginary, real) int8 pairs (Zenodo text of Wallhack1.8k; the same order as our
  own firmware, rawwin.py). Every row has len 256, sig_mode 1 (HT), bandwidth 0 (20 MHz), channel 11, secondary channel 2
  (below), ant 0: both training fields are present, legacy LTF at complex indices 0-63 and HT-LTF at 64-127, each in
  natural order k = -32..+31. Null in every 50th row of every file: 0-5, 32, 59-63 (legacy) and 64-67, 96, 125-127 (HT).
  So legacy k = -26..-1, +1..+26 sit at 6-31, 33-58 (as the authors' dataloader selects) and HT k = -28..-1, +1..+28 at
  68-95, 97-124 (the authors' commented-out HT indices 66-93, 95-122 are two places off: they would include two null
  subcarriers). Mapped in our order K108 = legacy -26..-1, +1..+26, then HT -28..-1, +1..+28.
- The authors' cached csiposreg_complex.npy pairs sample[2k] (imaginary of subcarrier k) as the real part with
  sample[2k-1] (real of subcarrier k-1) as the imaginary part, and holds the legacy field only: not used.
- No transmitter sequence number is stored ("id" is the receiver's own count and steps by one on every row). The
  transmitters send at 100 Hz (both Zenodo texts), so sequence numbers are rebuilt from the receiver's microsecond
  timestamp: each gap adds round(gap / 10 ms), at least one. A pair of rows counts as consecutive packets when its gap
  rounds to one period (5-15 ms), as two consecutive sequence numbers do in our own data.
- A row whose data field does not hold exactly 256 integers (a damaged line of the authors' serial capture) is dropped
  and counted (four rows in all of Wallhack1.8k, one each in LOS/PIFA/ww4, NLOS/BQ/w5, NLOS/BQ/ww3 and NLOS/PIFA/ww5;
  none in 3DO, whose files all parsed whole before this check existed).
- The 32-bit microsecond timestamp wraps every 71.6 min (unwrapped). A single row whose timestamp jumps away and back
  (one such row seen in 3DO d2/s4, 561 s) gets the midpoint of its neighbours; the number of repaired rows is kept.
"""
import csv
from pathlib import Path
import numpy as np

csv.field_size_limit(10 ** 7)
PERIOD_US = 10_000
LEG = list(range(6, 32)) + list(range(33, 59)); HT = list(range(68, 96)) + list(range(97, 125)); IDX108 = np.array(LEG + HT)
assert len(IDX108) == 108


def parse(path):
    """-> dict(t seconds from the first packet, seq rebuilt, csi complex64 (n, 108) in K108 order, cls int (-1 if none),
    pos float (n, 3) (nan if none), rssi int, repaired rows, rows)"""
    ts, data, cls, pos, rssi = [], [], [], [], []
    with open(path, newline="") as f:
        r = csv.reader(f); head = next(r); ix = {h: i for i, h in enumerate(head)}
        has_c, has_p = "class" in ix, "x" in ix
        for row in r:
            if row[ix["type"]] != "CSI_DATA" or row[ix["len"]] != "256": continue
            ts.append(int(row[ix["local_timestamp"]])); data.append(row[ix["data"]][1:-1]); rssi.append(int(row[ix["rssi"]]))
            cls.append(int(row[ix["class"]]) if has_c and row[ix["class"]] != "" else -1)
            pos.append([float(row[ix[k]]) if has_p and row[ix[k]] != "" else np.nan for k in "xyz"])
    good = []
    for i, s in enumerate(data):
        if s.count(",") != 255: continue
        try: np.array(s.split(","), dtype=np.int16); good.append(i)
        except ValueError: pass
    damaged = len(ts) - len(good)
    ts, data, cls, pos, rssi = ([x[i] for i in good] for x in (ts, data, cls, pos, rssi))
    n = len(ts); raw = np.array(",".join(data).split(","), dtype=np.int16).reshape(n, 128, 2).astype(np.float32)
    csi = (raw[:, IDX108, 1] + 1j * raw[:, IDX108, 0]).astype(np.complex64)
    t = np.array(ts, dtype=np.int64); d = np.diff(t); d[d < -2 ** 31] += 2 ** 32
    bad = (d < 0) | (d > 1_000_000); rep = 0
    for k in np.where(bad[:-1] & bad[1:])[0]:            # row k+1 jumped away and back
        s = d[k] + d[k + 1]
        if 0 <= s <= 1_000_000: d[k] = s // 2; d[k + 1] = s - s // 2; rep += 1
    d[d < 0] = PERIOD_US
    tt = np.concatenate([[0], np.cumsum(d)]).astype(np.float64) / 1e6
    seq = np.concatenate([[0], np.cumsum(np.maximum(1, np.rint(d / PERIOD_US)).astype(np.int64))])
    return dict(t=tt, seq=seq, csi=csi, cls=np.array(cls, dtype=np.int16), pos=np.array(pos, dtype=np.float32),
                rssi=np.array(rssi, dtype=np.int16), repaired=rep, rows=n, damaged=damaged)


def cached(path, cache_dir):
    """parse once and keep the arrays as an uncompressed .npz (plain arrays, loaded without pickle)"""
    path = Path(path); cache_dir = Path(cache_dir); key = "__".join(path.parts[-4:]).replace(".csv", "") + ".npz"
    c = cache_dir / key
    if c.exists():
        z = np.load(c, allow_pickle=False); return {k: (z[k] if z[k].ndim else z[k].item()) for k in z.files}
    d = parse(path); cache_dir.mkdir(parents=True, exist_ok=True); np.savez(c, **d); return d
