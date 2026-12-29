"""Near-tie reader (2026-12-22, before any recording; S22): how many cold-start decisions of a scored session sit within
0.5 of the cut z = 5, so that a count resting on near-ties is visible. It runs a frozen scorer unchanged, with its own seed
and order, and only listens to every z the scorer computes (score_next_session.zlink_arrays is wrapped to record its
results; nothing the scorer decides or prints changes). The scorer's own printout is not shown here.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/near_ties.py main|E|F STEP_MAP.json [--dry-run-old-data]

Prints, for the plain reading (fast or plain slow z) and the projection's: decision windows N, those within 0.5 of the cut
n, and each near tie with its step and window. The line for the results template: "decisions within 0.5 of the cut: n of N".
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
CUT, BAND = 5.0, 0.5


def main():
    which, mp = sys.argv[1], sys.argv[2]; dry = "--dry-run-old-data" in sys.argv
    spec = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(spec); sys.modules["sns"] = sns; spec.loader.exec_module(sns)
    calls = []; orig = sns.zlink_arrays
    def wrapped(t, seq, amp, A, B, rng, use_proj=False):
        r = orig(t, seq, amp, A, B, rng, use_proj); calls.append((round(A, 3), round(B, 3), bool(use_proj), r)); return r
    sns.zlink_arrays = wrapped
    if which == "main":
        sys.argv = ["score_next_session.py", mp] + (["--dry-run-old-data"] if dry else [])
        run = sns.main
    else:
        spec2 = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(spec2); sys.modules["hs"] = hs
        spec2.loader.exec_module(hs); hs.sns.zlink_arrays = wrapped
        sys.argv = ["score_helper_and_second_place.py", which, mp] + (["--dry-run-old-data"] if dry else [])
        run = hs.main
    with contextlib.redirect_stdout(io.StringIO()):
        try: run()
        except SystemExit as e:
            if e.code not in (0, None): print(f"the scorer stopped (code {e.code}); run it alone to see why"); sys.exit(2)
    M = json.loads(Path(mp).read_text()); side = json.loads((ROOT / M["session"]).read_text())
    segs = [(g["id"], g["t_start"], g.get("t_stop") or g["t_start"]) for g in side["segments"] if g.get("t_start") is not None]
    step_of = {int(v) if not isinstance(v, list) else v[0]: k for k, v in M["steps"].items() if not isinstance(v, str)}
    win = {}
    for A, B, proj, (zf, zs) in calls:
        z = np.nanmax([x for x in (zs if proj else max(zf, zs) if np.isfinite(zf) else zs,) if x is not None]) if not (np.isnan(zf) and np.isnan(zs)) else np.nan
        win.setdefault((A, B, proj), []).append(z)
    print(f"near ties of {Path(mp).name} ({which}{', DRY RUN' if dry else ''}): decisions within {BAND} of the cut z = {CUT}")
    for proj, nm in ((False, "plain reading (fast or plain slow z, any link)"), (True, "the projection's z (any link)")):
        ws = {k: np.nanmax(v) for k, v in win.items() if k[2] == proj and np.isfinite(np.nanmax(v))}
        near = [(k, z) for k, z in ws.items() if abs(z - CUT) <= BAND]
        print(f"  {nm}: decisions within {BAND} of the cut: {len(near)} of {len(ws)}")
        for (A, B, _), z in sorted(near):
            sid = next((i for i, a, b in segs if a <= A < b + 1e-6), None)
            print(f"    step {step_of.get(sid, '?')} (#{sid}), {A - next(a for i, a, b in segs if i == sid):.0f}-{B - next(a for i, a, b in segs if i == sid):.0f} s: z {z:.2f} ({'fires' if z > CUT else 'does not fire'})")


if __name__ == "__main__":
    main()
