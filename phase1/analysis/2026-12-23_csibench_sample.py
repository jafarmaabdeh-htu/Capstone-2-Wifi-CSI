"""CSI-Bench sampling rule (exploratory; written and committed before any data file is drawn; note
docs/results/2026-12-23_csibench_sampling_rule.md). Reads only the tasks' sample_metadata.csv files; prints the list of
files to take, with each file's task, place, device, label and cell.

    python3 -I phase1/analysis/2026-12-23_csibench_sample.py DOCS_DIR OUT_LIST
"""
import csv, random, sys
from collections import Counter, defaultdict
from pathlib import Path
SEED = 20261223
TASKS = {   # task: (metadata file, Kaggle prefix, how the file path starts, the cell, files per cell)
    "BreathingDetection": ("BreathingDetection_metadata_sample_metadata.csv.dl", "BreathingDetection/", "./", ("environment", "deplyoment", "label"), 100),
    "Localization": ("Localization_metadata_sample_metadata.csv.dl", "Localization/", "./", ("environment", "c_freq", "label"), 60),
    "Multitask": ("Multitask_ProximityRecognition_metadata_sample_metadata.csv.dl", "Multitask/", "../../", ("environment", "c_freq", "activity", "distance"), 15),
    "MotionSourceRecognition": ("MotionSourceRecognition_metadata_sample_metadata.csv.dl", "MotionSourceRecognition/", "./", ("environment", "label"), 80),
}


def main():
    docs = Path(sys.argv[1]); rng = random.Random(SEED); take = []
    for task, (meta, prefix, strip, cellkeys, k) in TASKS.items():
        R = list(csv.DictReader(open(docs / meta, encoding="utf-8-sig"))); cell = defaultdict(list)
        for r in R: cell[tuple(r[c] for c in cellkeys)].append(r)
        n0 = len(take)
        for key in sorted(cell):
            rows = sorted(cell[key], key=lambda r: r["id"])            # within a cell: a random draw, so dates, devices and people spread
            for r in rng.sample(rows, min(k, len(rows))):
                assert r["file_path"].startswith(strip)
                take.append((prefix + r["file_path"][len(strip):], task, r["environment"], r.get("device", ""), r["label"], "|".join(key)))
        print(f"{task}: {len(take) - n0} files from {len(cell)} cells ({', '.join(cellkeys)}; up to {k} each); places: "
              + ", ".join(f"{e} {v}" for e, v in sorted(Counter(t[2] for t in take[n0:]).items())))
    with open(sys.argv[2], "w") as fo:
        for t in take: fo.write("\t".join(t) + "\n")
    print(f"{len(take)} files in all")


if __name__ == "__main__":
    main()
