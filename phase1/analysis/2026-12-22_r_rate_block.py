"""Block R, what a higher packet rate gives (pre-registration section R, written 2026-12-22 about 10:55, before any
recording): white (TX2) at 200 packets a second, orange and yellow at 100, in a session of its own. Frozen with that text.

For white, on each window: the plain slow statistic and the smooth projection at the full rate and on the copy thinned
to every second packet by sequence number (S20's thinning: keep sequence = phase mod 2, renumber), both phases; the S/N
m = r / (1 - r) in dB (the two phases averaged in dB); the paired difference full minus thinned. Windows: R2 sitting and
R4 lying 70 s from 60 s; R3 standing 50 s from 10 s; R1 nobody home 70 s from 60 s; R5 walking 50 s from 10 s (the fast
statistic, descriptive only). Reading rule (fixed): the mean paired difference over a row's windows with its 95 %
t-interval; a prediction is met if the interval excludes zero and overlaps the predicted range; windows where either r is
0 or less are left out of the dB difference and counted. Also: white's projection, lying against R1 (AUC; "not found" if
below 0.80); every link's loss per row (under 10 %); damaged serial lines and the receiver's queue drops over R.
Descriptive: no pass mark for the project's targets. No scorer, no page code involved.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_r_rate_block.py R_MAP.json [--dry-run-old-data]
R_MAP.json: {"session": "phase1/data/<stamp>_session.json", "steps": {"R1": id, "R2": id, "R3": id, "R4": id, "R5": id}}
--dry-run-old-data: only to show that the code runs; on a recording at 100 a second the "full" rate is 100 and the thinned
50 (the same factor of two), and the output is labelled DRY RUN, NOT A RESULT.
"""
import base64, importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
WHITE = 2
WIN = {"R1": (60.0, 70.0), "R2": (60.0, 70.0), "R3": (10.0, 50.0), "R4": (60.0, 70.0), "R5": (10.0, 50.0)}     # (first start, length)
PRED = {("R2", "proj"): 2.7, ("R3", "slow"): 2.8, ("R3", "proj"): 1.9}                                         # dB, from S20's slopes
PRED_RANGE = (1.9, 3.5)                                                                                       # S20's slopes 0.64-1.16 x 3.01 dB
LOSS_MAX, LYING_AUC = 10.0, 0.80
T975 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 12: 2.18, 15: 2.13, 20: 2.09, 30: 2.04}


def t975(df):
    ks = sorted(T975); return T975[max([k for k in ks if k <= df] or [1])] if df < 30 else 2.0


def clean(t, seq, csi, phase=None):
    """the frozen loader's cleaning; with a phase, S20's thinning to every second packet by sequence number, renumbered"""
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    if phase is not None:
        m = (seq % 2) == phase; t, seq, csi = t[m], (seq[m] - phase) // 2, csi[m]
    ok = (np.abs(csi[:, sns.GOOD][:, sns.LF == 0]).mean(1) > 0) & (np.abs(csi[:, sns.GOOD][:, sns.LF == 1]).mean(1) > 0)
    return t[ok], seq[ok], sns.perfield(csi[ok])


def slow_pair(t, amp, a, b):
    X = sns.blocks(t, amp, a, b)
    if len(X) < 20: return np.nan, np.nan
    return sns.lag1_mean(sns.highpass(X)), sns.lag1_mean(sns.highpass(X @ sns.B3))


def mdb(r): return 10 * np.log10(r / (1 - r)) if (r is not None and np.isfinite(r) and 0 < r < 1) else np.nan


def main():
    args = sys.argv[1:]; dry = "--dry-run-old-data" in args; M = json.loads(Path(args[0]).read_text())
    sp = ROOT / M["session"]; side = json.loads(sp.read_text()); raw = sp.with_name(side["raw_file"]); segs = {g["id"]: g for g in side["segments"]}
    steps = M["steps"]; missing = [r for r in ("R1", "R2", "R3", "R4", "R5") if r not in steps]
    print("=" * 100)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT. On a 100 a second recording the 'full' rate is 100 and the thinned 50.")
    print(f"Block R (what a higher packet rate gives): {sp.name}" + (f"; rows not recorded: {', '.join(missing)}" if missing else "")); print("=" * 100)
    D = rawwin.load(raw, [(r, segs[i]["t_start"], segs[i]["t_stop"]) for r, i in steps.items()])
    data = {r: {tx: v for tx, v in D.get(r, {}).items()} for r in steps}
    # rates and loss per row and link
    print("packets a second per row and link (orange / white / yellow), and loss from sequence gaps:")
    for r in steps:
        g = segs[steps[r]]; dur = g["t_stop"] - g["t_start"]; line = []
        for tx in (1, 2, 3):
            if tx not in data[r]: line.append(f"TX{tx} none"); continue
            seq = np.sort(np.asarray(data[r][tx][1]).astype(np.int64)); n = len(seq); span = seq[-1] - seq[0] + 1 if n > 1 else 1
            loss = 100 * (1 - n / span); line.append(f"TX{tx} {n / dur:.0f}/s, loss {loss:.1f} %" + (" ABOVE 10 %" if loss > LOSS_MAX else ""))
        print(f"  {r} (#{steps[r]}, {g['kind']} {g.get('place') or ''} {g.get('activity') or ''}): " + "; ".join(line))
    # white: full against thinned, per window
    res = {}
    for r in ("R1", "R2", "R3", "R4"):
        if r not in steps or WHITE not in data[r]: continue
        g = segs[steps[r]]; dur = g["t_stop"] - g["t_start"]; a0, L = WIN[r]
        full = clean(*data[r][WHITE]); th = [clean(*data[r][WHITE], phase=p) for p in (0, 1)]
        rows = []; starts = list(np.arange(a0, dur - L + 1e-6, L))
        if not starts and dry and dur >= 40 + L - 1e-6: starts = [30.0]; print(f"  (dry run: {r} is too short for a window from {a0:.0f} s; read from 30 s)")
        for a in starts:
            A, B = g["t_start"] + a, g["t_start"] + a + L
            fs, fp = slow_pair(full[0], full[2], A, B); tp = [slow_pair(x[0], x[2], A, B) for x in th]
            rows.append(dict(a=a, full=(fs, fp), thin=tp))
        res[r] = rows
    print("\nwhite's slow measures, full rate against thinned to half (S/N m in dB; the two phases averaged in dB); paired difference per window:")
    summary = {}
    for r, rows in res.items():
        for k, nm in ((0, "slow"), (1, "proj")):
            d, left = [], 0
            for w in rows:
                mf = mdb(w["full"][k]); mt = [mdb(x[k]) for x in w["thin"]]
                if np.isfinite(mf) and all(np.isfinite(mt)): d.append(mf - np.mean(mt))
                else: left += 1
            if d:
                mean = float(np.mean(d)); hw = t975(len(d) - 1) * float(np.std(d, ddof=1)) / np.sqrt(len(d)) if len(d) > 1 else np.inf
                lo, hi = mean - hw, mean + hw; summary[(r, nm)] = (mean, lo, hi, len(d), left)
                pred = PRED.get((r, nm)); verdict = ""
                if pred is not None:
                    met = (lo > 0 or hi < 0) and hi >= PRED_RANGE[0] and lo <= PRED_RANGE[1]
                    verdict = f"; predicted +{pred:.1f} dB (range {PRED_RANGE[0]}-{PRED_RANGE[1]}): {'MET' if met else 'NOT MET'}"
                print(f"  {r} {'plain slow' if nm == 'slow' else 'projection'}: {mean:+.2f} dB, 95 % interval {lo:+.2f} to {hi:+.2f} ({len(d)} windows; {left} left out){verdict}")
            else:
                print(f"  {r} {'plain slow' if nm == 'slow' else 'projection'}: no window with both r above 0 ({left} left out)")
    if "R4" in res and "R1" in res:
        lie = [w["full"][1] for w in res["R4"]]; emp = [w["full"][1] for w in res["R1"]]
        a_ = sns.auc(lie, emp)
        print(f"\nlying (R4) against nobody home (R1), white's projection at the full rate: AUC {a_:.2f}: " + ("not testable (no windows)" if not np.isfinite(a_) else
              ("not found (below 0.80), as predicted" if a_ < LYING_AUC else "FOUND (0.80 or above): against the prediction")))
    if "R5" in steps and WHITE in data["R5"]:
        g = segs[steps["R5"]]; full = clean(*data["R5"][WHITE]); th = [clean(*data["R5"][WHITE], phase=p) for p in (0, 1)]
        i, j = np.searchsorted(full[0], [g["t_start"] + 10, g["t_start"] + 60])
        ff = sns.fast_stat(full[2][i:j], full[1][i:j]); ft = []
        for x in th:
            i2, j2 = np.searchsorted(x[0], [g["t_start"] + 10, g["t_start"] + 60]); ft.append(sns.fast_stat(x[2][i2:j2], x[1][i2:j2]))
        print(f"walking (R5), white's fast statistic over 10-60 s (descriptive; the 0.05 cut belongs to 100 a second): full {ff:+.3f}, thinned {np.nanmean(ft):+.3f}")
    # the serial link over R: damaged lines and the receiver's queue drops
    t0 = min(segs[i]["t_start"] for i in steps.values()); t1 = max(segs[i]["t_stop"] for i in steps.values()); bad = good = 0; drops = []
    with open(raw, "rb") as fh:
        for line in fh:
            sp_ = line.find(b" ")
            if sp_ < 0 or line.startswith(b"#"): continue
            try: t = float(line[:sp_])
            except ValueError: continue
            if not (t0 <= t <= t1): continue
            body = line[sp_ + 1:].strip()
            if body.startswith(b"C,"):
                p = body.split(b",", 7)
                try: ok = len(p) == 8 and len(base64.b64decode(p[7].split(b"*")[0], validate=True)) == 216
                except Exception: ok = False
                good += ok; bad += (not ok)
            elif body.startswith(b"STAT,"):
                f = body.split(b",")
                if len(f) > 5:
                    try: drops.append(int(f[5]))
                    except ValueError: pass
            elif not body.startswith((b"CSI,", b"LINK,", b"INFO,", b"I (", b"W (", b"E (")): bad += 1
    hours = max(t1 - t0, 1.0) / 3600
    print(f"serial link over R: {good} CSI lines, {bad} damaged or unknown ({100 * bad / max(good + bad, 1):.3f} %, {bad / hours:.0f} an hour; at 300 lines a second "
          f"on 2026-12-21 about 0.02 %, 225 an hour); the receiver's queue drops grew by {(max(drops) - min(drops)) if drops else 'n/a'} (STAT lines)")
    if dry: print("\nDRY RUN ON OLD DATA. NOT A RESULT.")


if __name__ == "__main__":
    main()
