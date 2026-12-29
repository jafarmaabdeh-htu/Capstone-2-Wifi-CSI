"""Session 6 (the RC session of 28 December 2026): data for the research paper. Read only, written after the join (ff81780).
Nothing here is a test or a new result. Every number comes from:
  - the frozen code's own functions (RA's features, RB-3b's spectral edge, the slow periodogram as F3 uses it);
  - the committed answers (stage 1 73cafd3, stage 2 a8d75d1);
  - the committed key and list.
The script asserts that its features equal stage 1's. It writes ONE file, numbers and labels only (no names of people, no
notes, no paths), OUTSIDE the repository:
    /private/tmp/claude-501/s/441199467075/scratchpad/paper_export_s6/data/paper_exports_session6.json

  trials     one row per counted trial (14), yellow's link (TX3), window 30-100 s. Each row holds:
             - trial number, round, truth, mark (walks);
             - the answers: FIXED, M27, M27-z, and for round 2 ONE-ROUND and M27+R1;
             - the spectral edge class, where the registered rule applies (F1 above 0.05);
             - the breathing criterion's answer;
             - the values: F1, r, slow level dB (F2), F3, F4, the six band log-shares (log10 of each band's share of the
               0.08-2 Hz power);
             - the spectral edge in Hz, computed for every trial;
             - TX3 packet loss (%) and the start delay (s).
  given      main 2 (house empty, 600 s) and SW_A (the set-up walk, 120 s): the same values on 30-100 s. Main 2 also on 70 s
             windows every 30 s over its whole length.
  constants  the session's empty line (dB, pooled with 24 December's four empty recordings as registered) and its window
             count, the stand cut, the walking cut, the house cut, the edge cuts, the breathing criterion's S1 line and rate
             range.
  spectra    for the lying trials (#5, #13) and nobody-home #2:
             - the six-band slow spectrum (log-shares and shares);
             - the 0.08-2 Hz slow periodogram: 4 Hz blocks, six cosine shapes, high-pass 0.08 Hz, |FFT|^2 summed over the six,
               share per 1/70 Hz bin.

    .venv-ml/bin/python -I phase1/analysis/2026-12-28_paper_export_s6.py
"""
import contextlib, hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
OUT = Path("/private/tmp/claude-501/s/441199467075/scratchpad/paper_export_s6/data/paper_exports_session6.json")
SESSION = ROOT / "phase1/data/2026-12-28_053714_session.json"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb3b = _load("rb3b", HERE / "2026-12-27_rb3b.py"); ra = rb3b.ra; ts, sns, bs, S6 = ra.ts, ra.sns, ra.bs, ra.S6
rc = _load("rc", HERE / "2026-12-27_rc_score.py")
r3 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 3)
r4 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 4)
BAND_NAMES = ["0.08-0.15", "0.15-0.30", "0.30-0.50", "0.50-0.80", "0.80-1.20", "1.20-2.0"]


def values(d, g, a, b):
    x = ra.feats(d, g, a, b); e = rb3b.edge(d, g["t_start"] + a, g["t_start"] + b)
    return x, dict(F1=r4(x["F1"]), r=r4(x["r"]), slow_db=r3(x["F2"]), F3=r4(x["F3"]), F4=r4(x["F4"]),
                   band_log10_share=[r4(v) for v in x["bands"]], edge_hz=r3(e))


def slow_periodogram(d, g):
    A, B = g["t_start"] + 30.0, g["t_start"] + 100.0; t, seq, amp, _ = ts.sel(d, A, B)
    idx, X = S6.blocks_idx(t, amp, A, B); P = sns.highpass(X @ sns.B3)
    f = np.fft.rfftfreq(len(P), sns.BLOCK_S); S = (np.abs(np.fft.rfft(P, axis=0)) ** 2).sum(1); band = (f >= 0.08) & (f <= 2.0001)
    return [round(float(v), 4) for v in f[band]], [round(float(v), 6) for v in S[band] / S[band].sum()]


def main():
    side = json.loads(SESSION.read_text()); seg_of = {g["plan_step"]: g for g in side["segments"]}
    S1 = json.loads((HERE / "2026-12-28_rc_stage1.json").read_text()); S2 = json.loads((HERE / "2026-12-28_rc_stage2.json").read_text())
    K = json.loads((HERE / "2026-12-28_rc_key.json").read_text()); L = {e["trial"]: e for e in json.loads((HERE / "2026-12-27_rc_list.json").read_text())["trials"]}
    a1 = {r["serial"]: r for r in S1["answers"]}; a2 = {r["serial"]: r for r in S2["answers"]}
    ser_of = {int(rc.TRIAL.match(v["plan_step"]).group(1)): int(s) for s, v in K["trials"].items()}
    ids = [seg_of[f"BT_{n:02d}"]["id"] for n in sorted(ser_of)] + [seg_of["main 2"]["id"], seg_of["SW_A"]["id"]]
    segs, data, _ = ts.load(SESSION, ids)
    rows, spectra = [], []
    for n in sorted(ser_of):
        g0 = seg_of[f"BT_{n:02d}"]; i = g0["id"]; s = ser_of[n]; t = L[n]; y = rc.KIND[t["kind"]]; q = a1[s]; q2 = a2.get(s, {})
        x, v = values(data[i][3], segs[i], 30.0, 100.0)
        ref = q["features"]                                                    # equality with stage 1 (the blind export)
        for k in ("F1", "F2", "F3", "F4"): assert abs(x[k] - ref[k]) < 1e-5, (n, k, x[k], ref[k])
        for j, b in enumerate(BAND_NAMES): assert abs(x["bands"][j] - ref["band_" + b]) < 1e-5, (n, b)
        if q["edge_hz"] is not None: assert abs(v["edge_hz"] - q["edge_hz"]) < 1e-3, (n, v["edge_hz"], q["edge_hz"])
        rows.append(dict(trial=n, round=t["round"], truth=y, mark=(f"A{t['mark']}" if y == "walking" else None),
                         answers=dict(fixed=q["fixed_act"], M27=q["M27"], M27z=q["M27z"], one_round=q2.get("one_round"),
                                      m27_plus_r1=q2.get("m27_plus_r1"), edge_class=q["edge_class"], breathing=bool(q["breath"]["yes"])),
                         breath_windows=[None if w is None else dict(S1=r3(w["S1"]), rate_per_min=w["rate"]) for w in q["breath"]["windows"]],
                         **v, tx3_loss_pct=g0["links"]["3"]["loss"], start_delay_s=g0["delay"]))
        if n in (5, 13, 2):
            f, share = slow_periodogram(data[i][3], segs[i])
            spectra.append(dict(trial=n, truth=y, window_s=[30, 100], bands_hz=BAND_NAMES, band_log10_share=v["band_log10_share"],
                                band_share=[r4(10 ** b) for b in x["bands"]], F3=v["F3"], freq_hz=f, power_share=share))
    given = []
    for name in ("main 2", "SW_A"):
        g0 = seg_of[name]; i = g0["id"]; _, v = values(data[i][3], segs[i], 30.0, 100.0)
        e = dict(recording=name, kind=("house empty" if name == "main 2" else "set-up walk"), length_s=round(g0["duration"], 1),
                 window_s=[30, 100], **v, tx3_loss_pct=g0["links"]["3"]["loss"], start_delay_s=g0["delay"])
        if name == "main 2":
            W = []
            for a in np.arange(30.0, g0["duration"] - 70.0 + 1e-9, 30.0):
                _, w = values(data[i][3], segs[i], float(a), float(a) + 70.0); W.append(dict(window_s=[float(a), float(a) + 70.0], **w))
            e["windows_70s_every_30s"] = W
        given.append(e)
    C = S1["constants"]
    out = dict(description="Session 6 (28 December 2026), the registered second Room A session on yellow alone, recorded in part: "
                           "rounds 1 and 2 complete (14 trials). Values on 30-100 s of each take, yellow's link (TX3). F1 fast level; "
                           "r the slow projection's lag-1; slow_db = 10 log10(r/(1-r)) with r clipped to [1e-4, 1-1e-4]; F3 breathing "
                           "share (0.10-0.50 of 0.08-2 Hz); F4 moving share; band_log10_share the six bands of the fine spectrum "
                           "(0.08-0.15, 0.15-0.30, 0.30-0.50, 0.50-0.80, 0.80-1.20, 1.20-2.0 Hz); edge_hz the spectral edge "
                           "(90 % power point over 0.5-50 Hz), used by the registered rule only when F1 is above 0.05.",
               endpoints=dict(fixed=[11, 14], M27=[10, 14], M27z=[7, 14], one_round=[7, 7], m27_plus_r1=[6, 7],
                              edge_three_classes=[5, 6], edge_far_near=[6, 6], fast_rule_three_classes=[4, 6], fast_rule_far_near=[6, 6],
                              lying_found=[2, 2], nobody_home_not_breathing=[2, 2]),
               constants=dict(empty_line_db=r3(C["line_db"]), empty_line_windows=C["line_windows"], stand_cut_r=r4(C["stand_cut"]),
                              walk_cut_F1=bs.WALK_CUT, house_cut=r4(C["house_cut"]), edge_cuts_hz=C["edge_cuts"],
                              breath_S1_line=r3(C["breath_empty_max_S1"]), breath_rate_per_min=list(rc.RATE)),
               trials=rows, given=given, spectra=spectra)
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(out, indent=1) + "\n")
    b = OUT.read_bytes(); print(f"wrote {len(b)} bytes, sha256 {hashlib.sha256(b).hexdigest()}; {len(rows)} trials, "
                                f"{len(given)} given ({len(given[0]['windows_70s_every_30s'])} main 2 windows), {len(spectra)} spectra; "
                                f"stage 1 features reproduced on all {len(rows)} trials")


if __name__ == "__main__":
    main()
