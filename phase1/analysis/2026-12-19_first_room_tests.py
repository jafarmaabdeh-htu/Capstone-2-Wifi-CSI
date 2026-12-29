"""Part 1 analysis of the first 3-TX, closed-door session (2026-12-19 21:10-21:34)."""
import base64, binascii, json, re, sys
from datetime import datetime
import numpy as np

raw_path, side_path = sys.argv[1], sys.argv[2]
K = np.r_[0:32, -32:0]
LL = np.array([64 + k if k < 0 else k for k in list(range(-26, 0)) + list(range(2, 27))])  # 51 usable LLTF entries
HT = np.array([64 + k if k < 0 else k for k in list(range(-28, 0)) + list(range(1, 29))])  # 56 HT-LTF entries
D = {tx: {"t": [], "seq": [], "rssi": [], "ll": [], "ht": []} for tx in (1, 2, 3)}
crc_bad = csi_lines = 0
stat, link, marks = [], [], []
with open(raw_path, encoding="ascii", errors="replace") as fh:
    for line in fh:
        if line.startswith("#"):
            p = line.split(" ", 3)
            if len(p) == 4: marks.append((float(p[1]), p[2], p[3].strip()))
            continue
        t, _, rest = line.partition(" ")
        body, _, crc = rest.strip().rpartition("*")
        ok = len(crc) == 4 and all(c in "0123456789ABCDEF" for c in crc) and int(crc, 16) == binascii.crc_hqx(body.encode(), 0xFFFF)
        tag = body.split(",", 1)[0]
        if tag == "CSI":
            csi_lines += 1
            if not ok: crc_bad += 1; continue
            f = body.split(",")
            if len(f) != 17 or f[15] != "256": continue
            b = np.frombuffer(base64.b64decode(f[16]), dtype=np.int8).astype(np.float32).reshape(128, 2)
            h = b[:, 1] + 1j * b[:, 0]
            d = D[int(f[1])]
            d["t"].append(float(t)); d["seq"].append(int(f[2])); d["rssi"].append(int(f[4]))
            d["ll"].append(h[:64][LL]); d["ht"].append(h[64:][HT])
        elif ok and tag == "STAT":
            stat.append([float(t)] + [int(x) for x in body.split(",")[1:]])
        elif ok and tag == "LINK":
            link.append([float(t)] + [int(x) for x in body.split(",")[1:]])
for d in D.values():
    for k in d: d[k] = np.array(d[k])
side = json.load(open(side_path))
T0 = min(D[1]["t"][0], D[2]["t"][0], D[3]["t"][0]); T1 = max(D[tx]["t"][-1] for tx in D)
hm = lambda t: datetime.fromtimestamp(t).strftime("%H:%M:%S")
print(f"session {hm(T0)}-{hm(T1)} ({(T1-T0)/60:.1f} min); CSI lines {csi_lines}, failed checksum {crc_bad} ({100*crc_bad/csi_lines:.3f} %)")
st = np.array(stat)
print(f"STAT: queue drops at end {int(st[-1,5])}, max queue fill {int(st[:,7].max())}/64, other frames total {int(st[-1,3])}")

# ---- 1. per link health
print("\n## per link")
lk = np.array(link)
for tx in (1, 2, 3):
    d = D[tx]; s = d["seq"]
    seg_breaks = np.where(np.diff(s) < 0)[0]
    gaps = np.diff(s); gaps = gaps[gaps > 0] - 1
    exp = s[-1] - s[0] + 1 if not len(seg_breaks) else None
    lost = int(gaps.sum())
    last_link = lk[lk[:, 2] == tx][-1]
    print(f"TX{tx}: {len(s)} packets in {(d['t'][-1]-d['t'][0])/60:.1f} min -> {len(s)/(d['t'][-1]-d['t'][0]):.1f}/s; "
          f"lost (seq gaps) {lost} = {100*lost/(len(s)+lost):.2f} %; TX reboots {len(seg_breaks)}; "
          f"gaps>=5 frames: {int((gaps>=5).sum())}, longest gap {int(gaps.max())} frames ({gaps.max()*20} ms); "
          f"RSSI mean {d['rssi'].mean():.1f}, range {d['rssi'].min()}..{d['rssi'].max()} dBm; "
          f"RX-side LINK count {int(last_link[3])} vs lines parsed {len(s)}")

# ---- 2. per-link motion score (LLTF, as in the demo): 1 s windows, 0.5 s step
def scores(tx, field="ll", t0=None, t1=None, win=1.0, step=0.5):
    d = D[tx]; t = d["t"]; a = np.abs(d[field])
    m = (t >= (t0 if t0 else t[0])) & (t < (t1 if t1 else t[-1]))
    t = t[m]; a = a[m]; a = a / np.maximum(a.mean(axis=1, keepdims=True), 1e-6)
    out_t, out_s = [], []
    i0 = 0; start = t[0] if len(t) else 0
    while len(t) and start + win <= t[-1]:
        w = (t >= start) & (t < start + win)
        if w.sum() >= 10:
            x = a[w]; out_t.append(start + win / 2); out_s.append(float(np.median(x.std(0) / np.maximum(x.mean(0), 1e-6))))
        start += step
    return np.array(out_t), np.array(out_s)

segs = []
for t, kind, text in marks:
    if kind != "LOG": continue
    m = re.match(r"teaching (Room A|Room B|Room C|Hallway): walk around there for ([\d.]+) s", text)
    if m: segs.append((m.group(1), t, t + float(m.group(2))))
# setups: boards were switched off and moved between 21:13:28 and 21:21:02
def ts(hms):
    base = datetime.fromtimestamp(T0); h, mi, sec = map(int, hms.split(":"))
    return base.replace(hour=h, minute=mi, second=sec).timestamp()
S1 = (ts("21:11:02"), ts("21:13:28")); S2 = (ts("21:21:05"), ts("21:32:55"))
STILL = {"setup 1 (calibration, operator at the Mac)": (ts("21:11:01"), ts("21:11:11")),
         "setup 2 (calm gap between episodes)": (ts("21:26:19"), ts("21:26:44"))}
Q0, Q1 = STILL["setup 2 (calm gap between episodes)"]
print("\n## still levels per link (median / 95th pct of 1 s scores)")
base = {}
for name, (a, b) in STILL.items():
    row = f"{name:<44}"
    for tx in (1, 2, 3):
        _, sc = scores(tx, "ll", a, b)
        row += f"  TX{tx} {np.median(sc):.3f}/{np.percentile(sc, 95):.3f}"
        if name.startswith("setup 2"): base[tx] = (np.median(sc), np.percentile(sc, 95))
    print(row)
print("demo thresholds (from setup 1, never recalibrated): " + ", ".join(f"TX{t} {v['threshold']}" for t, v in side["calibration"]["links"].items()))
print("\n## teach segments (setup 2): median score as a multiple of the setup-2 still median, and share of 1 s windows above 2 x still p95")
print("place      " + "".join(f"   TX{tx}                  " for tx in (1, 2, 3)))
for name, t0, t1 in segs:
    row = f"{name:<10}"
    for tx in (1, 2, 3):
        _, sc = scores(tx, "ll", t0, t1)
        row += f"  {np.median(sc)/base[tx][0]:4.1f}x ({100*np.mean(sc > 2*base[tx][1]):3.0f} % >2xp95)"
    print(row)
# ---- 3. spectrum: is 50 Hz limiting?
def psd(tx, t0, t1, field="ll"):
    d = D[tx]; m = (d["t"] >= t0) & (d["t"] < t1)
    s = d["seq"][m]; a = np.abs(d[field][m]); a = a / np.maximum(a.mean(1, keepdims=True), 1e-6)
    if len(s) < 300: return None
    grid = np.arange(s[0], s[-1] + 1)
    x = np.stack([np.interp(grid, s, a[:, j]) for j in range(a.shape[1])], 1)  # 50 Hz grid by seq
    x = x - x.mean(0)
    n = 256; hop = 128; win = np.hanning(n); acc = None; cnt = 0
    for i in range(0, len(x) - n + 1, hop):
        X = np.fft.rfft(x[i:i+n] * win[:, None], axis=0)
        p = (np.abs(X) ** 2).mean(1); acc = p if acc is None else acc + p; cnt += 1
    f = np.fft.rfftfreq(n, d=0.02)
    return f, acc / cnt
print("\n## spectrum of per-packet-normalised LLTF amplitude, 50 Hz grid (Welch, 5.1 s segments), mean over subcarriers")
bands = [(0.2, 2), (2, 5), (5, 10), (10, 15), (15, 20), (20, 25)]
print("segment          link  " + "  ".join(f"{a:>4g}-{b:<4g}Hz" for a, b in bands) + "   (power relative to the still stretch, same link and band)")
motion_segs = [(n, a, b) for n, a, b in segs] + [("long episode", ts("21:22:11"), ts("21:22:11") + 120)]
still_psd = {tx: psd(tx, Q0, Q1) for tx in (1, 2, 3)}
for name, t0, t1 in motion_segs:
    for tx in (1, 2, 3):
        r = psd(tx, t0, t1)
        if r is None: continue
        f, p = r; f0, p0 = still_psd[tx]
        vals = [p[(f >= a) & (f < b)].mean() / p0[(f0 >= a) & (f0 < b)].mean() for a, b in bands]
        print(f"{name:<16} TX{tx}   " + "  ".join(f"{v:9.1f}x" for v in vals))
# absolute spectral shape of the strongest motion: fraction of motion-added power per band
print("\nshare of the power ADDED by motion (motion minus still), per band, long episode:")
for tx in (1, 2, 3):
    f, p = psd(tx, ts("21:22:11"), ts("21:22:11") + 120); f0, p0 = still_psd[tx]
    added = np.clip(p - p0, 0, None)
    tot = added[(f >= 0.2)].sum()
    print(f"  TX{tx}: " + "  ".join(f"{a:g}-{b:g} Hz {100*added[(f>=a)&(f<b)].sum()/tot:4.1f} %" for a, b in bands))

# ---- 4. static profile differences (no motion): mean normalised amplitude profile, dB
def profile(tx, t0, t1):
    d = D[tx]; m = (d["t"] >= t0) & (d["t"] < t1)
    a = np.abs(d["ll"][m]); a = a / np.maximum(a.mean(1, keepdims=True), 1e-6)
    return 20 * np.log10(np.maximum(a.mean(0), 1e-6)), a
print("\n## static (mean) profile differences, RMS over subcarriers in dB")
c0, c1 = STILL["setup 1 (calibration, operator at the Mac)"]
mid = (Q0 + Q1) / 2
for tx in (1, 2, 3):
    pq1, _ = profile(tx, Q0, mid); pq2, _ = profile(tx, mid, Q1); pc, _ = profile(tx, c0, c1)
    # noise of a 30 s mean profile inside the quiet stretch
    sub = [profile(tx, Q0 + i * 5, Q0 + (i + 1) * 5)[0] for i in range(int((Q1 - Q0) // 5))]
    noise = np.sqrt(np.mean([np.mean((s - np.mean(sub, 0)) ** 2) for s in sub]))
    rms = lambda a, b: np.sqrt(np.mean((a - b) ** 2))
    row = f"TX{tx}: calm 1st vs 2nd half {rms(pq1, pq2):.2f} dB; 5 s profile noise {noise:.2f} dB; setup 1 vs setup 2 {rms(pc, (pq1+pq2)/2):.2f} dB"
    for name, t0, t1 in segs:
        pt, _ = profile(tx, t0, t1); row += f"; {name} vs quiet {rms(pt, (pq1+pq2)/2):.2f}"
    print(row)

# ---- 5. loss vs motion
print("\n## loss vs motion: loss in 1 s windows by motion score (all links)")
for tx in (1, 2, 3):
    d = D[tx]; t = d["t"]; s = d["seq"]
    tt, sc = scores(tx, "ll", S2[0], S2[1])
    loss = []
    for c in tt:
        m = (t >= c - 0.5) & (t < c + 0.5)
        if m.sum() < 2: loss.append(np.nan); continue
        span = s[m][-1] - s[m][0] + 1; loss.append(1 - m.sum() / span)
    loss = np.array(loss); hi = sc > 2 * base[tx][1]
    print(f"TX{tx}: loss in still windows {100*np.nanmean(loss[~hi]):.1f} %, in motion windows {100*np.nanmean(loss[hi]):.1f} % "
          f"({hi.sum()} motion windows of {len(hi)}); worst 1 s window {100*np.nanmax(loss):.0f} %")
