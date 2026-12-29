"""CONFIRM a step map (written 2026-12-22, before any recording): turns a draft from draft_step_map.py, after a human has
read it and settled every item, into the map a scorer accepts. It refuses while anything is open: an item left under
"_to_confirm", or any entry still saying "to confirm", "TO FILL IN", "NOT FOUND" or "UNMATCHED". It writes the map
without the "_draft" key (the key both scorers refuse), keeps the draft's notes, and records who confirmed it and when.
It runs no scorer.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/confirm_step_map.py DRAFT.json STEP_MAP.json "who confirmed it"
"""
import json, sys
from datetime import datetime
from pathlib import Path
OPEN = ("to confirm", "TO FILL IN", "NOT FOUND", "UNMATCHED")


def problems(d):
    out = [f"_to_confirm still holds {len(d.get('_to_confirm') or [])} item(s)"] if d.get("_to_confirm") else []
    def walk(x, path):
        if isinstance(x, dict): [walk(v, f"{path}.{k}") for k, v in x.items() if not str(k).startswith("_")]
        elif isinstance(x, list): [walk(v, f"{path}[{i}]") for i, v in enumerate(x)]
        elif isinstance(x, str) and any(o.lower() in x.lower() for o in OPEN): out.append(f"{path} = {x!r}")
    walk({k: v for k, v in d.items() if not k.startswith("_")}, "map")
    return out


def main():
    if len(sys.argv) < 4: print(__doc__); sys.exit(1)
    src, dst, who = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    d = json.loads(src.read_text()); p = problems(d)
    if p:
        print("NOT CONFIRMED: settle these first (nothing was written):"); [print(f"  - {x}") for x in p]; sys.exit(2)
    out = {"confirmed": f"{datetime.now():%Y-%m-%d %H:%M} by {who}, from {src.name}", "draft_notes": d.get("_notes", [])}
    out.update({k: v for k, v in d.items() if not k.startswith("_")})
    dst.write_text(json.dumps(out, indent=1) + "\n")
    print(f"confirmed step map written to {dst}. Next, the scorer (docs/after_the_session.md).")


if __name__ == "__main__":
    main()
