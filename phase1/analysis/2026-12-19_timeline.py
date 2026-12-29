import binascii, sys
from datetime import datetime
import numpy as np
raw = sys.argv[1]
per = {1: [], 2: [], 3: []}
marks = []
for line in open(raw, encoding="ascii", errors="replace"):
    if line.startswith("#"):
        p = line.split(" ", 3)
        if len(p) == 4 and p[2] == "LOG" and not p[3].startswith(("running", "calibrating motion", "nodata")):
            marks.append((float(p[1]), p[3].strip()[:110]))
        continue
    t, _, rest = line.partition(" ")
    if not rest.startswith("CSI,"): continue
    f = rest.split(",")
    per[int(f[1])].append((float(t), int(f[2]), int(f[4])))
hm = lambda t: datetime.fromtimestamp(t).strftime("%H:%M:%S")
for tx in (1, 2, 3):
    a = np.array(per[tx]); t = a[:, 0]
    gaps = np.where(np.diff(t) > 3)[0]
    starts = [0] + list(gaps + 1); ends = list(gaps) + [len(t) - 1]
    print(f"TX{tx} data runs:")
    for s, e in zip(starts, ends):
        r = a[s:e+1]
        print(f"   {hm(r[0,0])}-{hm(r[-1,0])} ({r[-1,0]-r[0,0]:6.0f} s)  seq {int(r[0,1])}..{int(r[-1,1])}  RSSI median {np.median(r[:,2]):.0f} dBm (10-90 %: {np.percentile(r[:,2],10):.0f}..{np.percentile(r[:,2],90):.0f})")
print("\nlog marks (not per-second status):")
for t, m in marks:
    print(f"   {hm(t)}  {m}")
