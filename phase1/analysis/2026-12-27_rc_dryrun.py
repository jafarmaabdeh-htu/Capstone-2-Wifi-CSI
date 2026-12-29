"""RC dry run: the whole two-stage pipeline on 27 December's own export, as if it were the new session.
Stage 2 uses only round 1's rows of 27 December's list; the join reads the whole list. The commit guards are switched off
here (the outputs go to the scratch folder, not to git).
Expected: the fixed rules reproduce the blind result (19/28 posture, 27/28 empty or not); ONE-ROUND reproduces RA-2's
forward-in-time C5 on rounds 2-4 (19/21); M27, M27-z and M27+R1 are circular here (trained on these trials) and only prove
the plumbing.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rc_dryrun.py
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("rc", HERE / "2026-12-27_rc_score.py"); rc = importlib.util.module_from_spec(spec); sys.modules["rc"] = rc
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(rc)
S = Path("/private/tmp/claude-501/s/441199467075/scratchpad/rc_dryrun"); S.mkdir(parents=True, exist_ok=True)
E = ROOT / "phase1/export/blind_2026-12-27_roomA"; K = ROOT / "phase1/export/blind_2026-12-27_roomA_key/key.json"
LIST = HERE / "2026-12-27_roomA_list.json"
rc.stage1(E, S / "stage1.json")
rc.stage2(E, K, LIST, S / "stage1.json", S / "stage2.json", require_committed=False)
rc.join(E, S / "stage1.json", S / "stage2.json", K, LIST, require_committed=False)
