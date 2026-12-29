#!/usr/bin/env python3
"""Metrics report for a recorded session (offline, numpy-free): blind tests (one answer per test, and per
0.5 s step while a place was named) and the room model's honest check, with confusion matrices, accuracy,
balanced accuracy, per-class precision / recall / F1 and macro-F1.

    ~/.venvs/csi-wifi/bin/python tools/metrics.py phase1/data/STAMP_session.json
    ~/.venvs/csi-wifi/bin/python tools/metrics.py phase1/data/STAMP_session.json --md report.md --csv report.csv
    ~/.venvs/csi-wifi/bin/python tools/metrics.py phase1/data/*_session.json      # per site and cross-site (D-035)

The room model's check is taken from STAMP_session.model.json when it exists (a model trained in a review),
otherwise from the sidecar's model summary (--model to choose another model file)."""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "phase1" / "session"))
import metrics as M  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sessions", type=Path, nargs="+", help="session .json sidecars (several: per site and cross-site too)")
    ap.add_argument("--model", type=Path, help="a model .json whose honest check to report")
    ap.add_argument("--md", type=Path, help="also write the Markdown report here")
    ap.add_argument("--csv", type=Path, help="also write the table rows here")
    a = ap.parse_args()
    sessions = [p for p in a.sessions if p.suffix == ".json" and not p.name.endswith((".model.json", ".edits.json"))]
    sides, md_all, rows = [], [], []
    for path in sessions:
        side = json.loads(path.read_text())
        sides.append(side)
        model_path = a.model or path.with_name(path.stem + ".model.json")
        info = json.loads(model_path.read_text()).get("info") if model_path.exists() else None
        md, r = M.session_report(side, info)
        if info:
            md += f"\nRoom model: {model_path.name}, trained {info.get('trained_at')} ({info.get('place_features', '63 features')}).\n"
        md_all.append(md)
        rows += r
    if len(sides) > 1:
        md, r = M.multi_report(sides)
        md_all.append(md)
        rows += r
    md = "\n\n".join(md_all)
    print(md)
    if a.md:
        a.md.write_text(md)
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["report", "class_or_truth", "precision_or_said", "recall_or_count", "f1", "support"])
            w.writerows(rows)


if __name__ == "__main__":
    main()
