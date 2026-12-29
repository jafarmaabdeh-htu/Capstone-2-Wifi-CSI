"""Exports from the recordings for the research paper (27 December, read only; after the RC registration and before the
RC session). Nothing here is a test or a new result: every number comes from the frozen code's own functions (RA's
features, RB-3b's spectral edge, the blind scorer's projection, the committed blind answers), for figures and tables.
ONE file, numbers and labels only (no names of people, no notes, no paths of the user), written OUTSIDE the repository:
    /private/tmp/claude-501/s/441199467075/scratchpad/paper_export/paper_exports.json

  part3_heatmaps   27 Dec (yellow), trials #14 nobody home, #4 lying, #24 sitting, #2 standing on A2, #1 side steps on A2
                   (round 1); seconds 40-60; per-field normalised amplitude on the 107 subcarriers (L-LTF 51, then
                   HT-LTF 56) in 0.1 s blocks (107 x 200): the mean per subcarrier and dev = block / mean - 1 as int8
                   (dev = q * scale), one base64 row per subcarrier with its CRC-16; plus 400 packets (4 s) of the
                   median-variance subcarrier for #14, #4 and #1, with the lag-1 value the fast statistic computes.
  part1c_sessions  per session file: recordings, summed recorded minutes, every recording's length, the senders on air
                   and their loss range, the kinds and the rooms.
  part2_scatter    one row per trial or step (yellow unless stated): fast level F1, r, slow level dB, breathing share
                   F3, moving share F4, spectral edge Hz. 27 Dec's 28 trials (30-100 s); 21 Dec's corrected set (RB-2's
                   R21C, 30-100 s); 24 Dec's Room A side steps (10-55 s, as RB-3b) and its four empty recordings
                   (30-100 s). Apart: 24 Dec's 30 side steps in rooms A, B and C with the fast level and the slow level
                   on each of the three links (10-55 s), for a "which room" figure.
  part4_spectra    the slow periodogram as F3 uses it (4 Hz blocks, six cosine shapes, high-pass 0.08 Hz, |FFT|^2 summed
                   over the six; 0.08-2 Hz; share of that band's power) for #14, #4, #24, #2; the Welch spectrum as the
                   spectral edge uses it (100 Hz, 1 s moving mean removed, nperseg 256, summed over the six; 0.5-50 Hz;
                   share) with the edge, for the round-1 side steps on A1 (#7), A2 (#1), A3 (#5) and for #14.
  part5_confusion  rows = truth, columns = answer (empty, walking, standing, sitting, lying): the registered blind answers
                   (FIXED); leave one round out on 27 Dec's 28 trials: the plain rule C6, nearest centroid C2, LDA C3,
                   LDA with the fine spectrum C5. Distance 3 x 3 (very close, close, far) on the 12 walks: the
                   registered fast-level rule of the blind test, and the spectral edge classed by the nearest of
                   24 Dec's per-mark medians (RB-3b's cross-night rule, 24 Dec -> 27 Dec).

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_paper_export.py
"""
import base64, binascii, contextlib, hashlib, importlib.util, io, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.signal import welch

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
OUT = Path("/private/tmp/claude-501/s/441199467075/scratchpad/paper_export/paper_exports.json")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb3b = _load("rb3b", HERE / "2026-12-27_rb3b.py"); ra = rb3b.ra; ts, sns, bs, S6 = ra.ts, ra.sns, ra.bs, ra.S6
ra2 = _load("ra2", HERE / "2026-12-27_ra2.py"); rb2 = _load("rb2", HERE / "2026-12-27_rb2.py")
S27 = ROOT / "phase1/data/2026-12-27_084520_session.json"
ANS27, KEY27 = HERE / "2026-12-27_roomA_answers.json", HERE / "2026-12-27_roomA_key.json"
LIST27 = {t["trial"]: t for t in json.loads((HERE / "2026-12-27_roomA_list.json").read_text())["trials"]}
CLS = ["empty", "walking", "standing", "sitting", "lying"]; D3 = ["very close", "close", "far"]
K107 = [int(k) for k in sns.KC]
r3 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 3)
r4 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 4)


def label27(n):
    t = LIST27[n]; return {"empty": "empty", "walk": f"walking A{t['mark']}", "stand": "standing", "sit": "sitting", "lie": "lying"}[t["kind"]]


def seg27():
    """27 December's counted take of every trial (the committed key): {trial: segment id}"""
    K = json.loads(KEY27.read_text()); return {int(v["plan_step"][3:]): v["segment"] for v in K["trials"].values()}


def lag1(X, seq):
    """the fast statistic's lag-1 on one window (mean and linear trend against seq removed per column; consecutive pairs)"""
    X = X - X.mean(0); q = seq.astype(np.float64) - seq.mean(); X = X - np.outer(q, (q @ X) / max((q ** 2).sum(), 1e-9))
    pair = np.diff(seq) == 1; prod = (X[:-1] * X[1:])[pair].mean(0); return prod / np.maximum((X ** 2).mean(0), 1e-12)


def part3(segs, data, ids):
    pick = [(14, "nobody home"), (4, "lying"), (24, "sitting"), (2, "standing on A2"), (1, "side steps on A2 (round 1)")]
    out = dict(description="Per-field normalised amplitude exactly as scored, seconds 40.0-60.0, 0.1 s blocks. dev = block / mean - 1 "
                           "= q * scale, q int8. rows: per subcarrier in the 107 order, base64 of its 200 int8 values in time order, "
                           "'*', then CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF; Python binascii.crc_hqx(row_bytes, 0xFFFF)) of "
                           "the 200 bytes as 4 hex digits.",
               subcarriers=dict(order="L-LTF 51 (k -26..-1, +2..+26), then HT-LTF 56 (k -28..-1, +1..+28)", k=K107,
                                field=["L-LTF"] * 51 + ["HT-LTF"] * 56), trials=[])
    for n, what in pick:
        g = segs[ids[n]]; t, seq, amp = data[ids[n]][3][:3]; A, B = g["t_start"] + 40.0, g["t_start"] + 60.0
        sel = (t >= A) & (t < B); tt, am = t[sel], amp[sel]
        bi = np.floor((tt - A) / 0.1).astype(int); M = np.full((200, 107), np.nan)
        for b in range(200):
            m = bi == b
            if m.any(): M[b] = am[m].mean(0)
        empty = int(np.isnan(M[:, 0]).sum())
        if empty:
            good = ~np.isnan(M[:, 0])
            for k in range(107): M[:, k] = np.interp(np.arange(200), np.flatnonzero(good), M[good, k])
        mean = M.mean(0); dev = (M / mean - 1.0).T
        scale = float(np.abs(dev).max() / 127.0); q = np.clip(np.round(dev / scale), -127, 127).astype(np.int8)
        rec = dict(trial=n, truth=label27(n), what=what, packets=int(sel.sum()), empty_blocks_interpolated=empty,
                   mean=[round(float(v), 4) for v in mean], scale=round(scale, 8), shape=[107, 200],
                   rows=[base64.b64encode(q[k].tobytes()).decode() + "*%04X" % binascii.crc_hqx(q[k].tobytes(), 0xFFFF) for k in range(107)],
                   dev_abs_max=round(float(np.abs(dev).max()), 5), dev_sd=round(float(dev.std()), 5))
        if n in (14, 4, 1):
            j = int(np.argsort(am.var(0))[53]); first = np.flatnonzero(t >= A)[:400]; x, s4 = amp[first], seq[first]
            rec["trace"] = dict(subcarrier_index=j, field="L-LTF" if j < 51 else "HT-LTF", k=K107[j], start_s=40.0, packets=len(first),
                                seq_gaps=int((np.diff(s4) != 1).sum()), seconds=round(float(t[first][-1] - t[first][0]), 3),
                                amp=[round(float(v), 4) for v in x[:, j]], lag1_this_subcarrier=r4(lag1(x[:, [j]], s4)[0]),
                                lag1_mean_107=r4(lag1(x, s4).mean()),
                                trial_F1_30_100s=r4(ts.fast_level(data[ids[n]][3], g["t_start"] + 30.0, g["t_start"] + 100.0)))
        out["trials"].append(rec)
    return out


def part1c():
    night = {"2026-12-20_003531": "19 Dec", "2026-12-20_013941": "19 Dec", "2026-12-20_020702": "19 Dec", "2026-12-20_222340": "20 Dec",
             "2026-12-21_223210": "21 Dec", "2026-12-24_205425": "24 Dec", "2026-12-27_075940": "27 Dec", "2026-12-27_084520": "27 Dec"}
    BOARD = {"1": "orange", "2": "white", "3": "yellow"}; rows = []
    for stamp, nt in night.items():
        side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); allseg = side.get("segments", [])
        segs = [g for g in allseg if not g.get("deleted") and g.get("t_start") is not None and g.get("t_stop") is not None]
        durs = [round(g["t_stop"] - g["t_start"], 1) for g in segs]; tx = {}
        for g in segs:
            for k, v in (g.get("links") or {}).items():
                if (v or {}).get("packets", 0) > 0: tx.setdefault(BOARD.get(k, k), []).append(float(v.get("loss", np.nan)))
        kinds = Counter((g.get("kind") or "?") + ("/" + g["activity"] if g.get("kind") == "teach" and g.get("activity") else "") for g in segs)
        rooms = Counter(g["place"] for g in segs if g.get("place"))
        rows.append(dict(night=nt, session=stamp, recordings=len(segs), deleted=len(allseg) - len(segs),
                         minutes=round(sum(durs) / 60.0, 1), lengths_s=durs,
                         senders={b: dict(recordings=len(v), loss_pct_min=r3(min(v)), loss_pct_max=r3(max(v))) for b, v in sorted(tx.items())},
                         kinds=dict(sorted(kinds.items())), rooms=dict(sorted(rooms.items()))))
    return dict(description="Per session file (the night it belongs to): recordings not deleted, their summed length in minutes and every "
                            "length in seconds; per sender: in how many recordings it was heard and its packet loss range in %; the kinds "
                            "(baseline = empty-house reference, teach/<activity>, test = trial) and the rooms named.", sessions=rows)


def feats_row(d, g, a, b):
    x = ra.feats(d, g, a, b); e = rb3b.edge(d, g["t_start"] + a, g["t_start"] + b)
    return dict(F1=r4(x["F1"]), r=r4(x["r"]), slow_db=r3(x["F2"]), F3=r4(x["F3"]), F4=r4(x["F4"]), edge_hz=r3(e))


def part2(segs, data, ids):
    rows = []
    for n in range(1, 29):
        i = ids[n]; rows.append(dict(night="27 Dec", step=f"trial {n}", round=LIST27[n]["round"], truth=label27(n), link="yellow",
                                     window_s=[30, 100], **feats_row(data[i][3], segs[i], 30.0, 100.0)))
    s21, d21, _ = ts.load(bs.side(bs.S21), sorted(rb2.R21C))
    for i in sorted(rb2.R21C):
        g = s21[i]; y = rb2.R21C[i]; mk = (g.get("mark") or "")
        lab = f"walking {mk}" if y == "walking" and mk else y
        rows.append(dict(night="21 Dec", step=f"#{i}", round=None, truth=lab, room=g.get("place"), link="yellow", window_s=[30, 100],
                         **feats_row(d21[i][3], g, 30.0, 100.0)))
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    dm = [(s, s.split("_")[1][0], int(s.split("_")[1][1]), int(s[2])) for s in steps if s.startswith("DM") and s[2].isdigit()]
    s24, d24, _ = ts.load(ROOT / M["session"], [steps[s] for s, *_ in dm] + list(bs.NULL24))
    for s, room, mk, rd in dm:
        if room != "A": continue
        i = steps[s]; rows.append(dict(night="24 Dec", step=s, round=rd, truth=f"walking A{mk}", room="Room A", link="yellow",
                                       window_s=[10, 55], **feats_row(d24[i][3], s24[i], 10.0, 55.0)))
    for i in bs.NULL24:
        rows.append(dict(night="24 Dec", step=f"#{i}", round=None, truth="empty", room=None, link="yellow", window_s=[30, 100],
                         **feats_row(d24[i][3], s24[i], 30.0, 100.0)))
    BOARD = {1: "orange", 2: "white", 3: "yellow"}; rooms = []
    for s, room, mk, rd in dm:
        i = steps[s]; g = s24[i]; A, B = g["t_start"] + 10.0, g["t_start"] + 55.0; pr = bs.proj_r(d24[i], A, B)
        rooms.append(dict(step=s, room=f"Room {room}", mark=f"{room}{mk}", round=rd,
                          fast={BOARD[tx]: r4(ts.fast_level(d24[i][tx], A, B)) for tx in (1, 2, 3)},
                          slow_db={BOARD[tx]: (r3(bs.mdb(pr[tx])) if pr else None) for tx in (1, 2, 3)}))
    return dict(description="F1 fast level; r the slow projection's lag-1 (unclamped); slow_db = 10 log10(r/(1-r)) with r clipped to "
                            "[1e-4, 1-1e-4]; F3 breathing share; F4 moving share; edge_hz the spectral edge (90 % power point, "
                            "0.5-50 Hz). Boards: orange on Room C's door, white on Room B's, yellow on Room A's.",
                rows=rows, which_room_24dec=dict(description="24 Dec side steps (10-55 s): each link's fast level and slow level (dB); the "
                                                             "own board of a room is yellow for A, white for B, orange for C.", rows=rooms))


def part4(segs, data, ids):
    slow, fast = [], []
    for n in (14, 4, 24, 2):
        g = segs[ids[n]]; A, B = g["t_start"] + 30.0, g["t_start"] + 100.0; t, seq, amp, _ = ts.sel(data[ids[n]][3], A, B)
        idx, X = S6.blocks_idx(t, amp, A, B); P = sns.highpass(X @ sns.B3)
        f = np.fft.rfftfreq(len(P), sns.BLOCK_S); S = (np.abs(np.fft.rfft(P, axis=0)) ** 2).sum(1); band = (f >= 0.08) & (f <= 2.0001)
        share = S[band] / S[band].sum()
        slow.append(dict(trial=n, truth=label27(n), window_s=[30, 100], freq_hz=[round(float(v), 4) for v in f[band]],
                         power_share=[round(float(v), 6) for v in share], F3=r4(S[(f >= 0.10) & (f < 0.50)].sum() / S[band].sum())))
    for n in (7, 1, 5, 14):
        g = segs[ids[n]]; A, B = g["t_start"] + 30.0, g["t_start"] + 100.0; t, seq, amp, _ = ts.sel(data[ids[n]][3], A, B)
        X = amp @ sns.B3; k = np.ones(100) / 100.0
        Xh = X - np.column_stack([np.convolve(X[:, j], k, mode="same") for j in range(X.shape[1])])
        f, P = welch(Xh, fs=100.0, nperseg=256, axis=0); P = P.sum(1); band = (f >= 0.5) & (f <= 50.0)
        c = np.cumsum(P[band]); e = float(f[band][np.searchsorted(c, 0.90 * c[-1])])
        assert abs(e - rb3b.edge(data[ids[n]][3], A, B)) < 1e-9
        fast.append(dict(trial=n, truth=label27(n), window_s=[30, 100], freq_hz=[round(float(v), 4) for v in f[band]],
                         power_share=[round(float(v), 6) for v in P[band] / P[band].sum()], edge_hz=round(e, 3)))
    return dict(slow_periodogram=dict(description="4 Hz block means of the per-field normalised amplitude, projected on the six cosine "
                                                  "shapes, high-passed at 0.08 Hz; |FFT|^2 (no taper) summed over the six; bins of 1/70 Hz; "
                                                  "share of the 0.08-2 Hz power. F3 = share in 0.10-0.50 Hz.", trials=slow),
                welch_spectrum=dict(description="Packet-rate amplitude projected on the six shapes, 1 s moving mean removed; Welch, fs 100 Hz, "
                                                "nperseg 256 (Hann), summed over the six; 0.39 Hz bins; share of the 0.5-50 Hz power. "
                                                "edge_hz = 90 % power point; frozen cuts 5.96 and 22.70 Hz.", trials=fast))


def matrix(pairs, cls):
    M = [[sum(1 for y, p in pairs if y == a and p == b) for b in cls] for a in cls]
    extra = sum(1 for y, p in pairs if p not in cls)
    return dict(order=cls, rows_truth_columns_answer=M, right=sum(M[k][k] for k in range(len(cls))), n=len(pairs),
                **({"no_answer": extra} if extra else {}))


def part5(segs, data, ids):
    K = json.loads(KEY27.read_text()); A = json.loads(ANS27.read_text())["answers"]
    n_of = {int(s): int(v["plan_step"][3:]) for s, v in K["trials"].items()}
    truth = {n: ra.KIND[LIST27[n]["kind"]] for n in range(1, 29)}
    fixed, dist = [], []
    for a in A:
        n = n_of[a["serial"]]; x = a["answer"]
        act = None if x.get("problem") or x["presence"] is None else ("empty" if x["presence"] == "empty" else x["activity"])
        fixed.append((truth[n], act))
        if truth[n] == "walking": dist.append((D3[LIST27[n]["mark"] - 1], x.get("class3")))
    R = {n: ra.feats(data[ids[n]][3], segs[ids[n]], 30.0, 100.0) for n in range(1, 29)}; rnd = {n: LIST27[n]["round"] for n in range(1, 29)}
    loro = {}
    for name in ("C6", "C2", "C3", "C5"):
        pairs = []
        for r in (1, 2, 3, 4):
            tr = [n for n in range(1, 29) if rnd[n] != r]; te = [n for n in range(1, 29) if rnd[n] == r]
            p = ra2.fp(name, [R[n] for n in tr], [truth[n] for n in tr], [R[n] for n in te])
            pairs += [(truth[n], str(q)) for n, q in zip(te, p)]
        loro[name] = matrix(pairs, CLS)
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    dmA = [(s, int(s.split("_")[1][1])) for s in steps if s.startswith("DM") and s[2].isdigit() and s.split("_")[1][0] == "A"]
    s24, d24, _ = ts.load(ROOT / M["session"], [steps[s] for s, _ in dmA])
    e24 = [(m, rb3b.edge(d24[steps[s]][3], s24[steps[s]]["t_start"] + 10.0, s24[steps[s]]["t_start"] + 55.0)) for s, m in dmA]
    med = {k: float(np.median([v for m, v in e24 if m == k])) for k in (1, 2, 3)}
    edge_pairs = []
    for n in range(1, 29):
        if truth[n] != "walking": continue
        g = segs[ids[n]]; v = rb3b.edge(data[ids[n]][3], g["t_start"] + 30.0, g["t_start"] + 100.0)
        edge_pairs.append((D3[LIST27[n]["mark"] - 1], D3[min((1, 2, 3), key=lambda k: abs(v - med[k])) - 1]))
    return dict(description="Counts; rows = truth, columns = answer. 27 Dec, 28 trials, yellow alone, 30-100 s.",
                FIXED_blind=matrix(fixed, CLS),
                leave_one_round_out=dict(description="trained on three rounds, tested on the fourth, four times: C6 the plain rule (registered "
                                                     "chain with lying, cuts refitted), C2 nearest centroid (4 features, z-scored), C3 LDA "
                                                     "(4 features), C5 LDA with the fine spectrum (10 features); LDA lsqr, shrinkage auto.", **loro),
                distance_fast_level_rule_blind=matrix(dist, D3),
                distance_spectral_edge_24dec_to_27dec=dict(**matrix(edge_pairs, D3), medians_24dec_hz={D3[k - 1]: round(v, 3) for k, v in med.items()},
                                                           description="each 27 Dec walk classed by the nearest of 24 Dec's per-mark median "
                                                                       "edges (Room A side steps, 10-55 s), RB-3b's cross-night rule"))


def main():
    ids = seg27(); segs, data, _ = ts.load(S27, sorted(ids.values()))
    out = dict(description="CSI Wi-Fi sensing, data export for the paper (27 December 2026). One sender (yellow, Room A's door) on "
                           "27 Dec; three senders on 21 and 24 Dec. Numbers from the frozen analysis code; read only.",
               part3_heatmaps=part3(segs, data, ids), part1c_sessions=part1c(), part2_scatter=part2(segs, data, ids),
               part4_spectra=part4(segs, data, ids), part5_confusion=part5(segs, data, ids))
    OUT.parent.mkdir(parents=True, exist_ok=True); txt = json.dumps(out, separators=(",", ":")) + "\n"; OUT.write_text(txt)
    print(f"wrote {OUT} ({len(txt.encode())} bytes, sha256 {hashlib.sha256(txt.encode()).hexdigest()})")
    c = out["part5_confusion"]
    print(f"  FIXED {c['FIXED_blind']['right']}/{c['FIXED_blind']['n']}; LORO " +
          ", ".join(f"{k} {v['right']}/{v['n']}" for k, v in c["leave_one_round_out"].items() if isinstance(v, dict)) +
          f"; distance fast rule {c['distance_fast_level_rule_blind']['right']}/12, edge 24->27 {c['distance_spectral_edge_24dec_to_27dec']['right']}/12")
    for s in out["part1c_sessions"]["sessions"]:
        print(f"  {s['night']} {s['session']}: {s['recordings']} recordings ({s['deleted']} deleted), {s['minutes']} min, senders "
              + ", ".join(f"{b} {v['recordings']} ({v['loss_pct_min']}-{v['loss_pct_max']} %)" for b, v in s["senders"].items()))
    p2 = out["part2_scatter"]; print(f"  scatter rows {len(p2['rows'])} (+{len(p2['which_room_24dec']['rows'])} which-room rows)")


if __name__ == "__main__":
    main()
