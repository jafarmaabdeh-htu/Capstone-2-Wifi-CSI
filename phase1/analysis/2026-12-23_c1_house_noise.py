"""Part C1 (exploratory; plan docs/results/2026-12-23_c_plan.md): the packet-to-packet change of the scaled profile for
each of A1's windows and links in our house, the same measure as the public sets' (window_values' pnoise).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_c1_house_noise.py AMPCACHE A1_JSON OUT_JSON
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ampcache  # noqa: E402


def main():
    A = json.load(open(sys.argv[2])); out = []; cache = {}
    for w in A["windows"]:
        if w["st"] not in cache: cache[w["st"]] = ampcache.load(sys.argv[1], w["st"])
        row = dict(st=w["st"], seg=w["seg"], off=w["off"], act=w["act"], short_empty=w["short_empty"], links={})
        for tx in (1, 2, 3):
            t, seq, rssi, amp = ampcache.window(cache[w["st"]], tx, w["a"], w["b"])
            amp = np.asarray(amp, float)
            if len(amp) < 50: continue
            o = np.argsort(np.asarray(seq), kind="stable"); amp = amp[o]
            row["links"][str(tx)] = float(np.median(np.abs(np.diff(amp, axis=0)).mean(1)))
        out.append(row)
    json.dump(out, open(sys.argv[3], "w")); print(f"house: {len(out)} windows")


if __name__ == "__main__":
    main()
