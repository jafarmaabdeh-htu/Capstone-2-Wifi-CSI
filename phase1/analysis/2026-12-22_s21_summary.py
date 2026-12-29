"""S21 summary: the seven board subsets and the coverage table from 2026-12-22_s21_board_subsets.py's windows (exploratory).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s21_summary.py S21_WINDOWS.json
"""
import itertools, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
R = json.loads(Path(sys.argv[1]).read_text())
ROOM_OF = {1: "Room C", 2: "Room B", 3: "Room A"}; NAME = {1: "orange", 2: "white", 3: "yellow"}; ROOMS = ("Room A", "Room B", "Room C"); Z = 5.0
SUBSETS = [s for k in (3, 2, 1) for s in itertools.combinations((1, 2, 3), k)]


def L(r, tx): return r["links"].get(str(tx))
def val(r, tx, k):
    l = L(r, tx); v = None if l is None else l.get(k); return np.nan if v is None else float(v)
def present(r, S): return any((val(r, tx, "zf") > Z) or (val(r, tx, "zs") > Z) for tx in S)
def best(r, S, k):
    v = [val(r, tx, k) for tx in S]; v = [x for x in v if np.isfinite(x)]; return max(v) if v else np.nan
def room(r, S):
    v = {tx: val(r, tx, "fast") for tx in S}; v = {tx: x for tx, x in v.items() if np.isfinite(x)}; return ROOM_OF[max(v, key=v.get)] if v else None
def auc(pos, neg):
    pos, neg = [x for x in pos if np.isfinite(x)], [x for x in neg if np.isfinite(x)]
    return float(np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg])) if pos and neg else np.nan


def main():
    by = {k: [r for r in R if r["w"]["lab"] == k] for k in ("walking", "standing", "sitting", "nobody")}
    print(f"S21: 2026-12-20 and 2026-12-21, per field; walks {len(by['walking'])} (rooms A {sum(r['w']['room'] == 'Room A' for r in by['walking'])}, B {sum(r['w']['room'] == 'Room B' for r in by['walking'])}, "
          f"C {sum(r['w']['room'] == 'Room C' for r in by['walking'])}), standing {len(by['standing'])}, natural sitting {len(by['sitting'])} (21 December), nobody-home windows {len(by['nobody'])}\n")
    print("| Boards | walks found | walking called walking | standing found | sitting found, plain / projection | false alarms | walker's room, rooms with a board | walks in a room without its board: given to | noticed within 6 s / 10 s: standing |")
    print("|---|---|---|---|---|---|---|---|---|")
    for S in SUBSETS:
        nm = "+".join(NAME[tx] for tx in S)
        wf = sum(present(r, S) for r in by["walking"]); ww = sum(present(r, S) and best(r, S, "fast") > 0.05 for r in by["walking"])
        sf = sum(present(r, S) for r in by["standing"])
        sp = sum(any(val(r, tx, "zs") > Z for tx in S) for r in by["sitting"]); sj = sum(any(val(r, tx, "zp") > Z for tx in S) for r in by["sitting"])
        fa = sum(present(r, S) for r in by["nobody"])
        covered = {ROOM_OF[tx] for tx in S}; inr = [r for r in by["walking"] if r["w"]["room"] in covered]; outr = [r for r in by["walking"] if r["w"]["room"] not in covered]
        right = sum(room(r, S) == r["w"]["room"] for r in inr)
        given = Counter(room(r, S) for r in outr)
        # time to notice a standing person: the subset's best fast or slow above the 99th percentile of nobody-home windows of the same length
        ttd = []
        for T in ("6", "10"):
            nob = [v for r in by["nobody"] for v in r["ttd"].get(T, [])]
            tf = np.nanpercentile([max([v[str(tx)][0] for tx in S if v[str(tx)][0] is not None] or [np.nan]) for v in nob], 99)
            ts = np.nanpercentile([max([v[str(tx)][1] for tx in S if v[str(tx)][1] is not None] or [np.nan]) for v in nob], 99)
            hits = [v for r in by["standing"] for v in r["ttd"].get(T, [])]
            det = [any((v[str(tx)][0] is not None and v[str(tx)][0] > tf) or (v[str(tx)][1] is not None and v[str(tx)][1] > ts) for tx in S) for v in hits]
            ttd.append(f"{sum(det)}/{len(det)}")
        print(f"| {nm} | {wf}/{len(by['walking'])} | {ww}/{len(by['walking'])} | {sf}/{len(by['standing'])} | {sp}/{len(by['sitting'])} / {sj}/{len(by['sitting'])} | {fa}/{len(by['nobody'])} | "
              f"{right}/{len(inr)} | " + (", ".join(f"{k} {v}" for k, v in sorted(given.items(), key=lambda x: str(x[0]))) + f" (of {len(outr)})" if outr else "-") + f" | {' / '.join(ttd)} |")
    print("\nwalks in a room whose board is missing: is 'none of the remaining boards is strong' a description of them? (the best fast statistic among the remaining boards; walks in rooms that keep their board for comparison)")
    for S in [s for s in SUBSETS if len(s) == 2]:
        covered = {ROOM_OF[tx] for tx in S}; inr = [best(r, S, "fast") for r in by["walking"] if r["w"]["room"] in covered]; outr = [best(r, S, "fast") for r in by["walking"] if r["w"]["room"] not in covered]
        miss = [r for r in ROOMS if r not in covered][0]
        print(f"  {'+'.join(NAME[tx] for tx in S)} (no board for {miss}): {miss} walks' best fast median {np.nanmedian(outr):+.3f} [{np.nanmin(outr):+.3f}, {np.nanmax(outr):+.3f}] against "
              f"{np.nanmedian(inr):+.3f} [{np.nanmin(inr):+.3f}, {np.nanmax(inr):+.3f}] in the covered rooms; AUC (covered above missing) {auc(inr, outr):.2f}")
    print("\ncoverage: how often a single board alone fires (J1b-z; sitting by the projection's z), with the median size (walking: fast; standing: plain slow; sitting: projection)")
    print("| Person | Room | " + " | ".join(f"{NAME[tx]} ({ROOM_OF[tx]}'s door)" for tx in (1, 2, 3)) + " |")
    print("|---|---|---|---|---|")
    for kind, key, fire in (("walking", "fast", lambda r, tx: val(r, tx, "zf") > Z or val(r, tx, "zs") > Z), ("standing", "slow", lambda r, tx: val(r, tx, "zf") > Z or val(r, tx, "zs") > Z),
                            ("sitting", "proj", lambda r, tx: val(r, tx, "zp") > Z)):
        for rm in ROOMS:
            ws = [r for r in by[kind] if r["w"]["room"] == rm]
            if not ws: continue
            cells = [f"{sum(fire(r, tx) for r in ws)}/{len(ws)} ({np.nanmedian([val(r, tx, key) for r in ws]):+.2f})" for tx in (1, 2, 3)]
            print(f"| {kind} | {rm} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
