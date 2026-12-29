"""Per-minute RSSI (median), noise floor, packet rate, loss and reboots per TX over several raw recordings."""
import sys
from collections import defaultdict
from datetime import datetime
import numpy as np
stats = defaultdict(lambda: defaultdict(lambda: {"rssi": [], "nf": [], "n": 0, "seq": []}))
for path in sys.argv[1:]:
    with open(path, encoding="ascii", errors="replace") as fh:
        for line in fh:
            if line[0] == "#": continue
            ts, _, text = line.partition(" ")
            if not text.startswith("C,"): continue
            p = text.split(",", 7)
            try:
                t = float(ts); tx = int(p[1]); seq = int(p[2]); rssi = int(p[4]); nf = int(p[5])
            except (ValueError, IndexError):
                continue
            m = int(t // 60) * 60
            s = stats[m][tx]; s["rssi"].append(rssi); s["nf"].append(nf); s["n"] += 1; s["seq"].append(seq)
print("minute   | TX1 orange: RSSI rate loss | TX2 white: RSSI rate loss | TX3 yellow: RSSI rate loss reboots | noise floor")
for m in sorted(stats):
    cells = []
    nfs = []
    for tx in (1, 2, 3):
        s = stats[m].get(tx)
        if not s or s["n"] < 50:
            cells.append(f"{'-':>5} {'-':>4} {'-':>5}"); continue
        sq = np.array(s["seq"]); back = int((np.diff(sq) < 0).sum())
        seg = np.split(sq, np.where(np.diff(sq) < 0)[0] + 1)
        span = sum(int(x[-1] - x[0] + 1) for x in seg if len(x))
        loss = 1 - len(sq) / span if span else 0
        cells.append(f"{np.median(s['rssi']):5.0f} {s['n'] / 60:4.0f} {100 * loss:4.1f}%" + (f" R{back}" if back else ""))
        nfs.append(np.median(s["nf"]))
    print(f"{datetime.fromtimestamp(m):%H:%M}    | " + " | ".join(cells) + f" | {np.median(nfs) if nfs else float('nan'):.0f}")
