"""Block L, a long lying test with a high board (pre-registration section L, written 2026-12-22 about 22:35, before any
recording; optional, run only if the user says so; its own session file). Frozen with that text. No scorer and no page
code involved; the frozen statistics of score_next_session.py are imported unchanged.

Rows: L0 standing still next to Room B's bed, 2 min (white high: does the mount see Room B?); L1 lying on the back on Room
B's bed, 20 min; L2 nobody home, the user OUT of the building, 20 min; L3 (optional) standing still next to the bed, 2
min, after white is back on its taped mark on the door.

PRIMARY: white's smooth projection (lag-1 of the 0.08 Hz high-passed 4 Hz blocks on cosine orders 1-3 per field), (1)
over the whole of L1 and of L2 from 60 s to the end, each with its J1b-z z (500 block shuffles, as registered), and (2) in
non-overlapping 100 s windows from 60 s: the AUC of L1's windows against L2's (L1 above L2), and how many of L1's windows
lie above the V1-style cut from L2's windows (median + 5 robust spreads, 1.4826 x MAD).
Outcome, fixed now:
  CANNOT TELL if white's projection on L0 does not fire J1b-z (z > 5: the high mount does not see a standing person), or
    white loses more than 10 % of its packets in L1 or L2, or L1 or L2 holds less than 600 s after its first 60 s;
  LYING SEEN if the AUC is at least 0.80, at least 3 of L1's windows lie above L2's V1-style cut, and white's whole-L1
    projection is above its whole-L2 projection;
  NOT SEEN if white's whole-L1 projection is not above its whole-L2 projection, or the AUC is below 0.65;
  otherwise CANNOT TELL.
The whole recordings' J1b-z z values are printed, descriptive only: over 19 minutes the shuffle null is very narrow, and
the empty house can fire it (S32: white's projection fired in 2 of 6 nobody-home 240 s windows).
Descriptive: the same lines for white's plain slow statistic and beta (S32's breathing measure, projected), for orange
(its line responds to Room B, S21) and yellow; the excess L1 minus L2 as m = r / (1 - r) in dB; L3 against L0.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_l_long_lying.py L_MAP.json [--dry-run-old-data]
L_MAP.json: {"session": "phase1/data/<stamp>_session.json", "steps": {"L0": id, "L1": id, "L2": id, "L3": id (optional)},
             "white_height_m": number (measured on the night)}
--dry-run-old-data: only to show that the code runs (2-minute stand-ins are far shorter than 20 minutes); labelled DRY RUN.
"""
import importlib.util, json, sys, zlib
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
NAME = {1: "orange", 2: "white", 3: "yellow"}; WHITE = 2
FROM, WIN, MIN_LEN, LOSS_MAX = 60.0, 100.0, 600.0, 10.0
SEEN_AUC, NOT_AUC, SEEN_N = 0.80, 0.65, 3
BAND, NORM = (0.15, 0.40), (0.08, 2.0)


def beta(Y):
    """S32's breathing measure: the largest value between 0.15 and 0.40 Hz of the column-averaged, floor-normalised
    Hann periodogram over the whole window"""
    n = len(Y)
    if n < 20: return np.nan
    w = np.hanning(n); P = np.abs(np.fft.rfft(Y * w[:, None], axis=0)) ** 2; f = np.fft.rfftfreq(n, sns.BLOCK_S)
    nm = P[(f > NORM[0]) & (f <= NORM[1])].mean(0); ok = nm > 0
    if not ok.any(): return np.nan
    avg = (P[:, ok] / nm[ok]).mean(1); band = (f >= BAND[0]) & (f <= BAND[1])
    return float(avg[band].max())


def clean(t, seq, csi):
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    ok = (np.abs(csi[:, sns.GOOD][:, sns.LF == 0]).mean(1) > 0) & (np.abs(csi[:, sns.GOOD][:, sns.LF == 1]).mean(1) > 0)
    return t[ok], seq[ok], sns.perfield(csi[ok])


def measure(t, amp, a, b, shuffles=0, seed=0):
    X = sns.blocks(t, amp, a, b)
    if len(X) < 20: return None
    v = dict(proj=sns.lag1_mean(sns.highpass(X @ sns.B3)), slow=sns.lag1_mean(sns.highpass(X)), beta=beta(sns.highpass(X @ sns.B3)))
    if shuffles:
        rng = np.random.default_rng(seed); sp, ss = [], []
        for _ in range(shuffles):
            Xs = X[rng.permutation(len(X))]; sp.append(sns.lag1_mean(sns.highpass(Xs @ sns.B3))); ss.append(sns.lag1_mean(sns.highpass(Xs)))
        for k, sh in (("proj", sp), ("slow", ss)):
            m, sd = sns.rob(sh); v["z_" + k] = (v[k] - m) / max(sd, 1e-9)
    return v


def mdb(r): return r / (1 - r)


def main():
    args = sys.argv[1:]; dry = "--dry-run-old-data" in args; M = json.loads(Path(args[0]).read_text())
    sp = ROOT / M["session"]; side = json.loads(sp.read_text()); segs = {g["id"]: g for g in side["segments"]}; steps = M["steps"]
    print("=" * 110)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT. The stand-ins are 2-minute steps, not 20 minutes; it only shows that the code runs.")
    print(f"Block L, a long lying test with a high board: {sp.name}; white's measured height: {M.get('white_height_m', 'not given')} m")
    print("=" * 110)
    for need in ("L0", "L1", "L2"):
        if need not in steps: print(f"STOP: {need} is not in the step map; nothing is scored."); sys.exit(2)
    D = rawwin.load(sp.with_name(side["raw_file"]), [(r, segs[i]["t_start"], segs[i]["t_stop"]) for r, i in steps.items()])
    data, loss, length = {}, {}, {}
    print("packets a second and loss per row and link (orange / white / yellow):")
    for r, i in steps.items():
        g = segs[i]; dur = g["t_stop"] - g["t_start"]; length[r] = dur; data[r] = {}; line = []
        for tx in (1, 2, 3):
            if tx not in D.get(r, {}): line.append(f"{NAME[tx]} none"); loss[(r, tx)] = 100.0; continue
            t, seq, csi = D[r][tx]; s = np.sort(np.asarray(seq).astype(np.int64)); n = len(s); span = s[-1] - s[0] + 1 if n > 1 else 1
            loss[(r, tx)] = 100 * (1 - n / span); data[r][tx] = clean(t, seq, csi)
            line.append(f"{NAME[tx]} {n / dur:.0f}/s, loss {loss[(r, tx)]:.1f} %" + (" ABOVE 10 %" if loss[(r, tx)] > LOSS_MAX else ""))
        print(f"  {r} (#{i}, {g['kind']} {g.get('place') or ''} {g.get('activity') or ''}, {dur:.0f} s): " + "; ".join(line))
    frm = FROM
    if dry and min(length["L1"], length["L2"]) < FROM + WIN: frm = 20.0; print(f"  (dry run: a stand-in is too short for windows from {FROM:.0f} s; read from {frm:.0f} s)")

    def whole(r, tx):
        g = segs[steps[r]]; t, seq, amp = data[r][tx]; a = g["t_start"] + (frm if r in ("L1", "L2") else 10.0); b = g["t_stop"]
        return measure(t, amp, a, b, shuffles=sns.J1_NS, seed=zlib.crc32(f"{r}{tx}".encode()))

    def windows(r, tx):
        g = segs[steps[r]]; t, seq, amp = data[r][tx]; out = []
        for a in np.arange(frm, g["t_stop"] - g["t_start"] - WIN + 1e-6, WIN):
            v = measure(t, amp, g["t_start"] + a, g["t_start"] + a + WIN)
            if v is not None: out.append(v)
        if not out and dry:
            v = measure(t, amp, g["t_start"] + frm, g["t_stop"])
            if v is not None: out.append(v); print(f"  (dry run: {r} holds no full {WIN:.0f} s window; its whole length after {frm:.0f} s is one window)")
        return out

    res = {}
    for tx in (WHITE, 1, 3):
        if any(tx not in data[r] for r in ("L0", "L1", "L2")): continue
        res[tx] = dict(L0=whole("L0", tx), L1=whole("L1", tx), L2=whole("L2", tx), w1=windows("L1", tx), w2=windows("L2", tx))
        if "L3" in steps and tx in data["L3"]: res[tx]["L3"] = whole("L3", tx)
    print("\nper link: whole recordings (L1 and L2 from 60 s to the end; L0 and L3 from 10 s) with J1b-z z; 100 s windows of L1 against L2")
    verdict = None
    for tx, d in res.items():
        print(f"  {NAME[tx]}" + (" (PRIMARY: the projection)" if tx == WHITE else " (descriptive)"))
        for k, nm in (("proj", "projection"), ("slow", "plain slow"), ("beta", "beta (projected)")):
            w1 = [v[k] for v in d["w1"]]; w2 = [v[k] for v in d["w2"]]
            m2, s2 = sns.rob(w2) if w2 else (np.nan, np.nan); cut = m2 + 5 * s2 if np.isfinite(s2) else np.nan
            above = int(np.sum(np.array(w1) > cut)) if np.isfinite(cut) else 0; a_ = sns.auc(w1, w2) if w1 and w2 else np.nan
            zz = lambda r: f", z {d[r]['z_' + k]:+.1f}" if ("z_" + k) in d[r] else ""
            ex = ""
            if k in ("proj", "slow"):
                dm = mdb(d["L1"][k]) - mdb(d["L2"][k]); ex = f"; excess L1 minus L2 in m {10 * np.log10(dm):+.1f} dB" if dm > 0 else "; no excess of L1 over L2"
            print(f"     {nm:17s}: L0 {d['L0'][k]:+.4f}{zz('L0')} | whole L1 {d['L1'][k]:+.4f}{zz('L1')} | whole L2 {d['L2'][k]:+.4f}{zz('L2')}{ex}")
            print(f"     {'':17s}  100 s windows: L1 {len(w1)}, L2 {len(w2)}; AUC (L1 above L2) {a_:.2f}; V1-style cut from L2 {cut:+.4f}, L1 windows above it {above} of {len(w1)}"
                  + (f" | L3 (white back on the door) {d['L3'][k]:+.4f}{zz('L3')}" if "L3" in d else ""))
            if tx == WHITE and k == "proj":
                why = []
                if not d["L0"].get("z_proj", -np.inf) > sns.J1_Z: why.append("white's projection on L0 does not fire J1b-z (the high mount does not see a standing person)")
                for r in ("L1", "L2"):
                    if loss[(r, WHITE)] > LOSS_MAX: why.append(f"white loses {loss[(r, WHITE)]:.1f} % in {r}")
                    if length[r] - FROM < MIN_LEN: why.append(f"{r} holds {max(length[r] - FROM, 0):.0f} s after its first {FROM:.0f} s (under {MIN_LEN:.0f})")
                if why: verdict = "CANNOT TELL: " + "; ".join(why)
                elif a_ >= SEEN_AUC and above >= SEEN_N and d["L1"]["proj"] > d["L2"]["proj"]: verdict = "LYING SEEN"
                elif not (d["L1"]["proj"] > d["L2"]["proj"]) or a_ < NOT_AUC: verdict = "NOT SEEN"
                else: verdict = "CANNOT TELL: between the two (see the lines above)"
    print(f"\nOUTCOME (white's projection, the rule fixed with section L): {verdict}" + ("   [DRY RUN: meaningless]" if dry else ""))


if __name__ == "__main__":
    main()
