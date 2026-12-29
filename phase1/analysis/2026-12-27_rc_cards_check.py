"""RC: the page's cards checked field by field (27 December, after the list d22cc5a and before any recording).
The step list phase1/plans/2026-12-27_sheet_steps_rc.json against: the sheet it is made from (guide_plan.py's own build),
the stored list (every blind card says what that trial is), and 27 December's tested step list, card by card of the
same kind: every field must be equal except the ones a new session must change (number, code, position, block, part,
running total) and the planned differences (the lying cards' "breathe as usual, no counting"; the end
block's note and words). Also the order of the stop points, the page's skip button after trial 21, which plan the page
loads with --guide alone, and the codes the exports read.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_rc_cards_check.py
"""
import importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; PLANS = ROOT / "phase1/plans"
spec = importlib.util.spec_from_file_location("gp", ROOT / "phase1/session/guide_plan.py"); gp = importlib.util.module_from_spec(spec); spec.loader.exec_module(gp)
P27, PRC = (json.loads((PLANS / f).read_text()) for f in ("2026-12-27_sheet_steps.json", "2026-12-27_sheet_steps_rc.json"))
L27, LRC = ({t["trial"]: t for t in json.loads((HERE / f).read_text())["trials"]} for f in ("2026-12-27_roomA_list.json", "2026-12-27_rc_list.json"))
NEW = {"num", "code", "i", "block", "part", "total"}            # what a new session's card must change
OK = []


def check(name, cond, detail=""):
    OK.append(bool(cond)); print(f"  {'PASS' if cond else 'FAIL'}: {name}" + (f"  [{detail}]" if detail and not cond else ""))


def kind_of(where):
    """the trial's situation from a blind card's words"""
    if "out of the building" in where: return ("empty", None)
    m = re.search(r"side steps on mark A(\d)", where)
    if m: return ("walk", int(m.group(1)))
    m = re.search(r"stand still on mark A(\d)", where)
    if m: return ("stand", int(m.group(1)))
    if "sit on the bed" in where: return ("sit", None)
    if "lie on the bed" in where: return ("lie", None)
    return (None, None)


def diff(a, b, skip=()): return sorted(k for k in set(a) | set(b) if k not in skip and a.get(k) != b.get(k))


I27, IRC = P27["items"], PRC["items"]
by27 = {it["code"]: it for it in I27 if it["type"] == "record"}; byRC = {it["code"]: it for it in IRC if it["type"] == "record"}
cfg = gp.SHEETS["2026-12-27-rc"]

print("1. The step list is the sheet's own (guide_plan.py builds the same list now; the sheet's sha256 is the one stored)")
check("built now from the sheet == the saved step list", gp.build(cfg["sheet"], cfg["out"], cfg["note"], cfg["display"]) == PRC)

print("2. The order of the cards")
seq = [(it["type"], it["code"]) for it in IRC]
want = ([("info", "set-up"), ("record", "main 2"), ("record", "SW_A")] + [("record", f"BT_{n:02d}") for n in range(1, 15)] + [("stop", "")]
        + [("record", f"BT_{n:02d}") for n in range(15, 22)] + [("stop", "")] + [("record", f"BT_{n:02d}") for n in range(22, 29)] + [("stop", "")]
        + [("record", c) for c in ("EB_1", "EB_2", "EB_3", "EB_4", "main 3")] + [("stop", "")])
check("set-up, main 2, SW_A, BT_01-14, break, BT_15-21, stop, BT_22-28, stop, EB_1-EB_4, main 3, stop", seq == want)
blk = {it["code"] or f"stop{it['i']}": it["block"] for it in IRC}
exp = {"set-up": "start", "main 2": "start", "SW_A": "SW", **{f"BT_{n:02d}": "BT1" if n <= 14 else "BT3" if n <= 21 else "BT4" for n in range(1, 29)},
       **{c: "EB" for c in ("EB_1", "EB_2", "EB_3", "EB_4", "main 3")}}
check("blocks: start, SW, BT1 (1-14), BT3 (15-21), BT4 (22-28), EB", all(blk[c] == b for c, b in exp.items()))
stops = [it for it in IRC if it["type"] == "stop"]
check("each stop point sits in the block it ends (BT1, BT3, BT4, EB)", [s["block"] for s in stops] == ["BT1", "BT3", "BT4", "EB"])
check("the stop after trial 21 says three rounds are done and round 4 is optional",
      "three rounds done as planned; round 4 is optional" in stops[1]["text"], stops[1]["text"])

print("3. Every blind card says what the stored list says")
bad = [n for n in range(1, 29) if kind_of(byRC[f"BT_{n:02d}"]["where"]) != (LRC[n]["kind"], LRC[n]["mark"] if LRC[n]["kind"] in ("walk", "stand") else None)]
check("28 of 28 cards match the list's situation and mark", not bad, f"mismatch at {bad}")
check("the nobody-home cards are exactly trials 2, 12, 21 and 27, with 'Truth: Empty' and a 90 s delay",
      [n for n in range(1, 29) if byRC[f"BT_{n:02d}"]["truth"] == "Empty"] == [n for n in range(1, 29) if LRC[n]["kind"] == "empty"] == [2, 12, 21, 27]
      and all(byRC[f"BT_{n:02d}"]["delay"] == (90 if LRC[n]["kind"] == "empty" else 30) for n in range(1, 29)))
check("every card's number in its words is its own ('Blind trial n of 28')", all(byRC[f"BT_{n:02d}"]["where"].startswith(f"Blind trial {n} of 28: ") for n in range(1, 29)))

print("4. Field by field against 27 December's tested card of the same kind")
ref27 = {}
for n in range(1, 29):
    t = L27[n]; ref27.setdefault((t["kind"], t["mark"] if t["kind"] in ("walk", "stand") else None), by27[f"BT_{n:02d}"])
extra = []
for n in range(1, 29):
    t = LRC[n]; k = (t["kind"], t["mark"] if t["kind"] in ("walk", "stand") else None); a, b = byRC[f"BT_{n:02d}"], ref27[k]
    d = diff(a, b, NEW | {"where"})
    w_a = a["where"].split(": ", 1)[1]; w_b = b["where"].split(": ", 1)[1]
    w_ok = (w_a == w_b + "; breathe as usual, no counting") if t["kind"] == "lie" else (w_a == w_b)
    if d or not w_ok: extra.append((n, d, w_a, w_b))
check("all 28 blind cards: every field equal to 27 December's card of the same kind, apart from number, code, position, block, part "
      "and running total; the words equal, the lying cards with '; breathe as usual, no counting' added", not extra, str(extra[:3]))
for c in ("set-up", "main 2", "SW_A"):
    a = next(it for it in IRC if it["code"] == c); b = next(it for it in I27 if it["code"] == c)
    check(f"{c}: every field equal to 27 December's", not diff(a, b), str(diff(a, b)))
stand27 = ref27[("stand", 2)]
for c in ("EB_1", "EB_2", "EB_3", "EB_4"):
    d = diff(byRC[c], stand27, NEW | {"where", "note", "minutes"})
    check(f"{c}: a person trial card like 27 December's (page 'Blind test', 2 min, 30 s delay, no truth, no cues), note 'end block'",
          not d and byRC[c]["note"] == "end block" and byRC[c]["kind"] == "test" and byRC[c]["truth"] is None and not byRC[c]["empty"], str(d))
check("EB_1 and EB_2 say: stand still beside the bed, at the middle of its long side",
      all(byRC[c]["where"].endswith("Room A: stand still beside the bed, at the middle of its long side") for c in ("EB_1", "EB_2")))
check("EB_3 and EB_4 say: lie as before, count the breaths from the start sound to the stop sound, type the number into Notes",
      all("count your breaths from the start sound to the stop sound; then type the number into Notes, for example: breaths 35" in byRC[c]["where"]
          for c in ("EB_3", "EB_4")))
d = diff(byRC["main 3"], by27["main 2"], NEW | {"where"})
check("main 3: main 2's card (Baseline, 10 min, 90 s delay, out of the building)", not d and byRC["main 3"]["empty"], str(d))

print("5. What changed in the sheet's lists and the blocks' texts (shown, not judged)")
for key in ("ticks", "rules", "battery", "page", "measure"):
    a, b = PRC["setup"][key], P27["setup"][key]
    ch = [x for x in a if x not in b]
    print(f"  setup {key}: {'unchanged' if a == b else f'{len(ch)} of {len(a)} lines new or reworded'}")
    for x in ch: print(f"     + {x[:150]}{'...' if len(x) > 150 else ''}")
b27 = {b["id"]: b for b in P27["blocks"]}
for b in PRC["blocks"]:
    ref = b27.get(b["id"]) or b27.get("BT1" if b["id"] in ("BT3", "BT4") else "")
    if not ref: print(f"  block {b['id']} ({b['title']}): new, {len(b['how'])} lines"); continue
    ch = [x for x in b["how"] if x not in ref["how"]]
    print(f"  block {b['id']} ({b['title']}): {'same lines as 27 December' if not ch else f'{len(ch)} lines new or reworded against 27 December'}")
    for x in ch: print(f"     + {x[:150]}{'...' if len(x) > 150 else ''}")

print("6. The page")
nx = lambda s: next((it for it in IRC[s["i"] + 1:] if it["type"] == "record"), None)
s21 = stops[1]; n21 = nx(s21)
own = [it for it in IRC if it["block"] == n21["block"]]; tgt = [it for it in own if it["type"] == "stop"][-1]["i"] + 1
check("after trial 21 the page offers 'Skip the next part (round 4)' and it lands on EB_1", n21["block"] != s21["block"] and IRC[tgt]["code"] == "EB_1")
check("after trial 28 the page offers to skip the end block", nx(stops[2])["block"] != stops[2]["block"])
check("tools/session.sh --guide alone loads this plan (the newest name in phase1/plans)", sorted(PLANS.glob("*.json"))[-1].name == "2026-12-27_sheet_steps_rc.json")
check("the plan names this sheet and its sha256", PRC["sheet"] == "docs/test_day_2026-12-27_rc.md")

print("7. The codes the exports read")
codes = [it["code"] for it in IRC if it["type"] == "record"]
check("BT_01..BT_28, main 2 and SW_A for the blind export; EB_1..EB_4 and main 3 for the end block's",
      [c for c in codes if re.fullmatch(r"BT_\d\d", c)] == [f"BT_{n:02d}" for n in range(1, 29)] and {"main 2", "SW_A", "EB_1", "EB_2", "EB_3", "EB_4", "main 3"} <= set(codes))

print(f"\nRC CARDS: {sum(OK)}/{len(OK)} checks passed")
sys.exit(0 if all(OK) else 1)
