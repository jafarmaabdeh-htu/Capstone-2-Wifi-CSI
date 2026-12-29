"""WiMANS sampling rule (exploratory; written and committed before any file is drawn; note
docs/results/2026-12-23_wimans_sampling_rule.md). Reads only annotation.csv; prints the list of amplitude files to take.

    python3 -I phase1/analysis/2026-12-23_wimans_sample.py ANNOTATION_CSV OUT_LIST
"""
import csv, random, sys
from collections import Counter, defaultdict
SEED = 20261223
ACTS = ["nothing", "walk", "lie_down", "sit_down", "stand_up", "rotation", "jump", "wave", "pick_up"]
ONE = {"nothing": 20, "walk": 15, "lie_down": 10, "sit_down": 10, "stand_up": 10, "rotation": 5, "jump": 5, "wave": 5, "pick_up": 5}   # 85 per room and band (2.4 GHz)
MULTI = 50                                                    # per room, band (2.4 GHz) and number of people 2-5
HALF = {"0": 50, "1": 0.5, "multi": 25}                       # 5 GHz: about half


def acts(r): return [r[f"user_{i}_activity"] for i in range(1, 7) if r[f"user_{i}_activity"]]


def main():
    R = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))); rng = random.Random(SEED); take = []
    cell = defaultdict(list)
    for r in R: cell[(r["environment"], r["wifi_band"], r["number_of_users"])].append(r)
    for (env, band, n), rows in sorted(cell.items()):
        rows = sorted(rows, key=lambda r: r["label"]); five = band == "5"
        if n == "0":
            k = HALF["0"] if five else len(rows); take += [(r, "empty") for r in (rng.sample(rows, k) if k < len(rows) else rows)]
        elif n == "1":
            for a in ACTS:
                pool = [r for r in rows if acts(r) == [a]]; k = int(round(ONE[a] * (HALF["1"] if five else 1)))
                take += [(r, f"one {a}") for r in rng.sample(pool, min(k, len(pool)))]
        else:
            k = HALF["multi"] if five else MULTI
            still = [r for r in rows if set(acts(r)) == {"nothing"}]; walk = [r for r in rows if set(acts(r)) == {"walk"}]
            first = (still + walk)[:k]; rest = [r for r in rows if r not in first]
            take += [(r, "all still" if r in still else "all walking") for r in first] + [(r, "mixed") for r in rng.sample(rest, max(0, k - len(first)))]
    with open(sys.argv[2], "w") as fo:
        for r, why in take: fo.write(f"wifi_csi/amp/{r['label']}.npy\t{r['environment']}\t{r['wifi_band']}\t{r['number_of_users']}\t{'+'.join(acts(r)) or '-'}\t{why}\n")
    c = Counter((r["wifi_band"], r["number_of_users"]) for r, _ in take)
    print(f"{len(take)} files; per band and number of people: " + ", ".join(f"{b} GHz {n}: {v}" for (b, n), v in sorted(c.items())))
    print("activities present (one person): " + ", ".join(f"{a} {sum(1 for r, w in take if w == 'one ' + a)}" for a in ACTS))


if __name__ == "__main__":
    main()
