# After a recording: from the page's files to the result (for whoever scores it)

Written 2026-12-22, before any recording. Three commands, in this order; nothing is decided silently. Every command
runs offline, from the project folder, with `~/.venvs/csi-wifi/bin/python` (written `PY` below).

| | Main session | Helper scenes | Second place |
|---|---|---|---|
| Plan name | `main` | `E` | `F` |
| Scorer | `score_next_session.py MAP` | `score_helper_and_second_place.py E MAP` | `score_helper_and_second_place.py F MAP` |
| Result template | `docs/results/templates/next_session_result_TEMPLATE.md` | `.../helper_scenes_result_TEMPLATE.md` | `.../second_place_result_TEMPLATE.md` |

The session's files are `phase1/data/<stamp>_session.json` (the sidecar) and `<stamp>_session.csi.txt` (the raw
stream). Never edit either. Label mistakes go into `<stamp>_session.corrections.json` (relabel, replaced), as before.
A blind test whose truth button was not pressed during the session (the scorer reads the truth from the sidecar,
not from the page's later review edits): add a relabel of the field `truth` (recorded `null`, corrected `"Empty"`,
with the reason) to the corrections file; the draft helper and both scorers apply relabels.
If a sheet was edited before the session, run `PY phase1/analysis/check_sheets_against_plans.py` first: every
recording row of the sheets must agree with the scorer's plan.

## 1. Draft the step map (seconds)

    PY phase1/analysis/draft_step_map.py main phase1/data/<stamp>_session.json

Writes `phase1/data/<stamp>_stepmap_main_DRAFT.json` and prints everything to confirm: segments it could not match,
plan steps it could not find, redo candidates (a lossy original followed by the same step), guesses between optional
blocks with the same labels, and steps recorded out of the plan's order. It runs no scorer and decides nothing.

## 2. Confirm it (a person reads it; minutes)

Open the draft. For every item under `_to_confirm`, look at the segments (the page's review mode, the sidecar's labels
and notes, the step sheet's notes), fix the map, then delete the item:
- a lossy original that was recorded again: write its extra entry as `"loss_redo <step>"` (the scorer checks the
  sidecar: a link above 10 %, recorded before its redo);
- a step not found: move it to `lost` with the reason (for example `"9": "not recorded: battery flat"`);
- a segment that matches nothing: keep it in `extra` with the reason (for example `"41": "test recording, not a step"`);
- a guess between optional blocks: keep or swap the mapping.
For the helper scenes without E0, fill in `p0_one` (the main session's sidecar and its step 3) or delete it if E0 exists.
Then:

    PY phase1/analysis/confirm_step_map.py phase1/data/<stamp>_stepmap_main_DRAFT.json phase1/data/<stamp>_stepmap_main.json "<who>"

It refuses while anything is still open (an item left, or "to confirm", "TO FILL IN", "NOT FOUND", "UNMATCHED"
anywhere) and writes nothing. The scorers refuse a map that still has the draft's `_draft` key.

## 3. Score (minutes)

    PY phase1/analysis/score_next_session.py phase1/data/<stamp>_stepmap_main.json --json phase1/data/<stamp>_scores_main.json > phase1/data/<stamp>_result_main.txt

(For the helper scenes and the second place: `score_helper_and_second_place.py E` or `F` with their map.) The printed
output is the record: keep the `.txt` and the `.json` beside the session and commit them. Then copy the result template
and fill it in from the output only; anything that went differently goes under "Deviations".

## 4. Near ties (minutes; descriptive)

    PY phase1/analysis/near_ties.py main phase1/data/<stamp>_stepmap_main.json

It reruns the scorer unchanged, with its own seed and order, and lists every cold-start decision within 0.5 of the cut
z = 5 ("decisions within 0.5 of the cut: n of N"), for the result template's near-tie line.

## When a scorer stops

`STOP: ...` means the step map does not match the plan, and nothing was scored. The message names the step or segment.
Fix the MAP (never the plan, the scorer or the session's files): map the right segment, declare the step lost or the
segment extra with a reason, or write the loss redo correctly; then run the scorer again. The stops are tested
(`phase1/analysis/test_scorer_stops.py`): a missing step, an unmapped segment, a label that differs from the plan, a
segment mapped twice, a segment id that is not a number, an optional block mapped in part, block G out of order, a loss
redo that is malformed, of another step, not lossy or recorded after its redo, and an unconfirmed draft. A step cut
short does not stop: it is noted and what was recorded is used, as registered.

## Times on this Mac (2026-12-22, the 21 December session as a dry run)

The whole chain, run once on 2026-12-21 (`phase1/analysis/frozen/chain_2026-12-21/`):
- draft: 0.1 s. It listed 57 items to confirm and found 7 plan steps missing, as it should: that night followed another
  plan;
- confirm on that raw draft: refused at once (57 items open; nothing written);
- confirm on the hand-settled map of that night (`frozen/dry_run_map_2026-12-21.json`): under 0.1 s;
- score (main session, dry run): 1.4 minutes, no stop.
The other scorers on their dry runs: block E 1.0 minute, block F 2.9 minutes (rule H replays the whole session through
the page's code); see `frozen/test_scorer_stops_output.txt`. Reading and settling a real draft is the only step that
takes a person's time (an estimate: a few minutes when the session followed the sheet; the synthetic sessions of the
stop test that follow the sheets leave 0 to 3 items, the 3 being guesses between the optional blocks D and D2).
