"""S18 (exploratory, understanding only; no registered measure changes): the two hardware puzzles left open.
 (a) The two families of RESTING amplitude shape (S5): per session and link, the per-field normalised amplitude shape
     (dB) of every nobody-home recording; the axis that separates the families (first principal component of the
     shapes after removing each link's mean shape); does a link's family change between recordings of one session, or
     only between sessions (the boards are powered up and pink is rebooted at each session start)? Legacy against HT.
 (b) The COMMON MOVEMENT of the strong subcarriers in the packet-to-packet noise (the "non-smooth shape", 30-47 % of the
     white part): per packet, the deviation from the recording's mean shape (dB); its first principal component; is it
     concentrated on the strongest subcarriers; does it follow the packet's raw scale (the receiver's automatic scaling),
     its RSSI, clipping of the int8 values, or the other field? Is it the same shape as the family axis?
Nobody-home recordings only (baselines and Empty tests), so that nothing in a room moves.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s18_hardware_shapes.py
"""
import json, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin  # noqa: E402
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
G = rawwin.GOOD; LF = rawwin.LTF[G]; K = rawwin.K108[G]
FIELDS = {0: np.where(LF == 0)[0], 1: np.where(LF == 1)[0]}


def nobody(side):
    return [g for g in side["segments"] if not g.get("deleted") and g.get("t_start") is not None and
            (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") in ("Empty", None) and g.get("activity") in ("empty", None)))]


def perfield_db(csi):
    A = np.abs(csi[:, G]).astype(np.float64); out = np.empty_like(A); scale = np.empty((len(A), 2))
    for f, idx in FIELDS.items():
        m = A[:, idx].mean(1, keepdims=True); scale[:, f] = m[:, 0]; out[:, idx] = A[:, idx] / np.maximum(m, 1e-9)
    return 20 * np.log10(np.maximum(out, 1e-3)), scale


def main():
    shapes, meta, packets = [], [], []
    for st in STAMPS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); raw = sp.with_name(side["raw_file"])
        segs = nobody(side)
        if not segs: continue
        D = rawwin.load(raw, [(g["id"], g["t_start"] + 30, g["t_stop"] - 5) for g in segs])
        for g in segs:
            for tx, (t, seq, csi) in sorted(D.get(g["id"], {}).items()):
                csi = np.asarray(csi); ok = (np.abs(csi[:, G]).mean(1) > 0)
                if ok.sum() < 500: continue
                db, scale = perfield_db(csi[ok]); shp = db.mean(0)
                re, im = np.abs(csi[ok].real[:, G]), np.abs(csi[ok].imag[:, G])
                shapes.append(shp); meta.append(dict(stamp=st, seg=g["id"], tx=tx, t0=g["t_start"], n=int(ok.sum())))
                packets.append(dict(db=db, shp=shp, scale=scale, clip=(np.maximum(re, im) >= 127).mean(), maxraw=np.maximum(re, im).max(1)))
    S = np.array(shapes)
    print(f"{len(S)} nobody-home recordings x links ({', '.join(sorted(set(m['stamp'] for m in meta)))})\n")
    # (a) families: remove each link's mean shape (propagation differs by link), then the principal axes
    R = S.copy()
    for tx in (1, 2, 3):
        m = np.array([x["tx"] == tx for x in meta]); R[m] -= S[m].mean(0)
    U, sv, Vt = np.linalg.svd(R - R.mean(0), full_matrices=False); ax = Vt[0]; score = R @ ax
    print(f"(a) the resting shapes after each link's mean shape is removed: the first axis carries {100 * sv[0] ** 2 / (sv ** 2).sum():.0f} % of the variance between recordings "
          f"(second {100 * sv[1] ** 2 / (sv ** 2).sum():.0f} %)")
    print(f"    the axis in the legacy field and in the HT field: correlation of the two halves' weights against subcarrier index "
          f"{np.corrcoef(ax[FIELDS[0]][np.argsort(K[FIELDS[0]])], ax[FIELDS[1]][np.argsort(K[FIELDS[1]])][1:-1][:len(FIELDS[0])] if len(FIELDS[1]) - 2 >= len(FIELDS[0]) else ax[FIELDS[1]][:len(FIELDS[0])])[0, 1]:+.2f}; "
          f"share of the axis's weight in legacy {100 * (ax[FIELDS[0]] ** 2).sum():.0f} %, HT {100 * (ax[FIELDS[1]] ** 2).sum():.0f} %")
    edge = np.abs(K) >= 20
    print(f"    the axis at the band edges (|k| >= 20) against the middle: mean weight {ax[edge].mean():+.3f} against {ax[~edge].mean():+.3f} (a tilt or roll-off if they differ in sign)")
    print("    per recording, the score on that axis (dB-scale units), in time order:")
    for st in STAMPS:
        rows = [(m, s) for m, s in zip(meta, score) if m["stamp"] == st]
        if not rows: continue
        line = []
        for tx in (1, 2, 3):
            r = sorted([(m["t0"], s, m["seg"]) for m, s in rows if m["tx"] == tx])
            line.append(f"{('orange', 'white', 'yellow')[tx - 1]} " + " ".join(f"#{sg}@{datetime.fromtimestamp(t):%H:%M} {s:+.2f}" for t, s, sg in r))
        print(f"      {st}: " + " | ".join(line))
    # with the level? the tilt score against each recording's median RSSI and raw scale, per link
    import ampcache
    cache = Path("/private/tmp/claude-501/s/441199467075/scratchpad/ampcache")
    if cache.exists():
        caches = {st: ampcache.load(cache, st) for st in STAMPS if (cache / st).exists()}
        side_t = {st: {g["id"]: g for g in json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())["segments"]} for st in STAMPS}
        for tx in (1, 2, 3):
            xs, ys, zs = [], [], []
            for m, sc, pk in zip(meta, score, packets):
                if m["tx"] != tx or m["stamp"] not in caches: continue
                g = side_t[m["stamp"]][m["seg"]]; t, _, rssi, _ = caches[m["stamp"]][tx]; i, j = np.searchsorted(t, [g["t_start"] + 30, g["t_stop"] - 5])
                xs.append(float(np.median(np.asarray(rssi[i:j], float)))); ys.append(sc); zs.append(float(np.median(20 * np.log10(np.maximum(pk["scale"].mean(1), 1e-9)))))
            print(f"    {('orange', 'white', 'yellow')[tx - 1]}: the tilt score against the recording's median RSSI, correlation {np.corrcoef(xs, ys)[0, 1]:+.2f} (RSSI {min(xs):.0f} to {max(xs):.0f} dBm); "
                  f"against the raw CSI scale {np.corrcoef(zs, ys)[0, 1]:+.2f} ({len(xs)} recordings)")
    # within-session spread against between-session spread, per link
    for tx in (1, 2, 3):
        by = {}
        for m, s in zip(meta, score):
            if m["tx"] == tx: by.setdefault(m["stamp"], []).append(s)
        within = np.mean([np.std(v) for v in by.values() if len(v) > 1]) if any(len(v) > 1 for v in by.values()) else np.nan
        between = np.std([np.mean(v) for v in by.values()])
        print(f"    {('orange', 'white', 'yellow')[tx - 1]}: SD of the score within a session {within:.2f}, between the sessions' means {between:.2f}")
    # (b) the common movement of the packet-to-packet noise
    print("\n(b) per packet, the deviation from its recording's mean shape: the first principal component, per field")
    for f in (0, 1):
        idx = FIELDS[f]; Ls, ex, corr_scale, corr_strong, same_as_family, clipped = [], [], [], [], [], []
        for pk in packets:
            X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True)
            u, s_, vt = np.linalg.svd(X - X.mean(0), full_matrices=False); v = vt[0] * np.sign(vt[0] @ pk["shp"][idx] if (vt[0] @ pk["shp"][idx]) != 0 else 1)
            Ls.append(v); ex.append(s_[0] ** 2 / (s_ ** 2).sum()); c = (X - X.mean(0)) @ v
            corr_scale.append(np.corrcoef(c, 20 * np.log10(np.maximum(pk["scale"][:, f], 1e-9)))[0, 1])
            corr_strong.append(np.corrcoef(v, pk["shp"][idx])[0, 1])
            same_as_family.append(abs(np.corrcoef(v, ax[idx])[0, 1])); clipped.append(pk["clip"])
        print(f"  {'legacy' if f == 0 else 'HT'}: the first component carries {100 * np.median(ex):.0f} % of the packet-to-packet deviation (median over {len(ex)} recordings x links); "
              f"its weights against the resting level of each subcarrier (are the strongest subcarriers the ones that move?): correlation median {np.median(corr_strong):+.2f}; "
              f"its per-packet value against the packet's raw scale (dB) of that field: correlation median {np.median(corr_scale):+.2f} [{np.min(corr_scale):+.2f}, {np.max(corr_scale):+.2f}]; "
              f"its shape against the family axis: |correlation| median {np.median(same_as_family):.2f}")
        # where the component's weight sits, whether it is one pattern everywhere, and whether it is white in time
        Lm = np.array(Ls); lv = np.array([pk["shp"][idx] for pk in packets])
        c_abs = [np.corrcoef(np.abs(v), l)[0, 1] for v, l in zip(Lm, lv)]
        top = [np.mean(np.isin(np.argsort(-np.abs(v))[:10], np.argsort(-l)[:20])) for v, l in zip(Lm, lv)]
        cross = np.abs(np.corrcoef(Lm)); iu = np.triu_indices(len(Lm), 1)
        kk = K[idx]; smooth = []
        for v in Lm:
            B = np.column_stack([np.ones_like(kk, dtype=float), kk, kk ** 2, kk ** 3]).astype(float); coef, *_ = np.linalg.lstsq(B, v, rcond=None); smooth.append(1 - np.sum((v - B @ coef) ** 2) / np.sum((v - v.mean()) ** 2))
        lag1 = []
        for pk, v in zip(packets, Lm):
            X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True); c = (X - X.mean(0)) @ v; c = c - c.mean(); lag1.append(float(c[:-1] @ c[1:] / max(c @ c, 1e-12)))
        print(f"      where it sits: |weight| against the resting level, correlation median {np.median(c_abs):+.2f}; of its 10 largest weights, {100 * np.median(top):.0f} % are among the 20 strongest subcarriers (by chance {100 * 20 / len(idx):.0f} %)")
        print(f"      one pattern everywhere? |correlation| between the recordings' components median {np.median(cross[iu]):.2f}; share explained by a cubic across the band (smooth) median {np.median(smooth):.2f}; "
              f"lag-1 correlation of its per-packet value (0 = white in time) median {np.median(lag1):+.2f}")
        print(f"      its shape against the family axis: |correlation| median {np.median(same_as_family):.2f}")
        if f == 0: L0 = Lm
        else:
            n0 = min(len(FIELDS[0]), len(FIELDS[1]))
    allclip = np.array([p["clip"] for p in packets]); mx = np.array([np.percentile(p["maxraw"], 99) for p in packets])
    co = []
    for pk in packets:
        cs = []
        for f in (0, 1):
            idx = FIELDS[f]; X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True); u, s_, vt = np.linalg.svd(X - X.mean(0), full_matrices=False); cs.append(u[:, 0] * s_[0])
        co.append(abs(np.corrcoef(cs[0], cs[1])[0, 1]))
    print(f"  the legacy and HT components of the same packet move together? |correlation| per recording median {np.median(co):.2f} [{np.min(co):.2f}, {np.max(co):.2f}]")
    sv_shape = np.sqrt(np.mean(ax ** 2)); print("  the family axis across the band, legacy field (k = -26..26, 8 bins): " + " ".join(f"{np.mean(ax[FIELDS[0]][np.argsort(K[FIELDS[0]])][i:i + 7]):+.2f}" for i in range(0, 51, 7)))
    print("  the family axis across the band, HT field (k = -28..28, 8 bins): " + " ".join(f"{np.mean(ax[FIELDS[1]][np.argsort(K[FIELDS[1]])][i:i + 7]):+.2f}" for i in range(0, 56, 7)))
    # is the packet component the training sequence's sign pattern? (an additive per-packet disturbance D in the received
    # LTF, divided by the known +-1 sequence when the channel is estimated, leaves an error D / L_k = D * L_k)
    LLTF = np.array([1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1, 0,
                     1, -1, -1, 1, 1, -1, 1, -1, 1, -1, -1, -1, -1, -1, 1, 1, -1, -1, 1, -1, 1, -1, 1, 1, 1, 1])     # k = -26..26
    HTLTF = np.r_[[1, 1], LLTF, [-1, -1]]                                                                                       # k = -28..28
    seqs = {0: {k: LLTF[k + 26] for k in range(-26, 27)}, 1: {k: HTLTF[k + 28] for k in range(-28, 29)}}
    for f in (0, 1):
        idx = FIELDS[f]; kk = K[idx]; Lsq = np.array([seqs[f][k] for k in kk], float); alt = np.array([(-1) ** (k % 2) for k in kk], float)
        Lm = []
        for pk in packets:
            X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True); u, s_, vt = np.linalg.svd(X - X.mean(0), full_matrices=False); v = vt[0]
            Lm.append(v * np.sign(v @ Lsq if v @ Lsq != 0 else 1))
        Lm = np.array(Lm); med = np.median(Lm, 0)
        r_seq = [np.corrcoef(v, Lsq)[0, 1] for v in Lm]; r_alt = [abs(np.corrcoef(v, alt)[0, 1]) for v in Lm]
        r_seq_neg = [np.corrcoef(v[kk < 0], Lsq[kk < 0])[0, 1] for v in Lm]; r_seq_pos = [np.corrcoef(v[kk > 0], Lsq[kk > 0])[0, 1] for v in Lm]
        print(f"  {'legacy' if f == 0 else 'HT'}: the packet component against the field's own training sequence (+-1 per subcarrier): correlation median {np.median(r_seq):+.2f} "
              f"[{np.min(r_seq):+.2f}, {np.max(r_seq):+.2f}] (negative half {np.median(r_seq_neg):+.2f}, positive half {np.median(r_seq_pos):+.2f}); against an alternating +-1 pattern |r| {np.median(r_alt):.2f}")
        print(f"      the median component, sign by subcarrier, k from low to high: " + "".join("+" if x > 0 else "-" for x in med[np.argsort(kk)]))
        print(f"      the training sequence,                     k from low to high: " + "".join("+" if x > 0 else "-" for x in Lsq[np.argsort(kk)]))
    for f in (0, 1):
        idx = FIELDS[f]; kk = K[idx]; ref = None; Lm = []
        for pk in packets:
            X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True); u, s_, vt = np.linalg.svd(X - X.mean(0), full_matrices=False); v = vt[0]
            if ref is None: ref = v
            Lm.append(v * np.sign(v @ ref))
        Lm = np.array(Lm); med = np.median(Lm, 0); o = np.argsort(kk)
        top = np.argsort(-np.abs(med))[:20]
        print(f"  {'legacy' if f == 0 else 'HT'} packet component, sign-aligned median weight per subcarrier (k: weight x 100), the 20 largest: "
              + ", ".join(f"{kk[i]:+d}: {100 * med[i]:+.0f}" for i in sorted(top, key=lambda i: kk[i])))
        print(f"      share of the squared weight on those 20: {100 * np.sum(med[top] ** 2) / np.sum(med ** 2):.0f} %; on |k| <= 10: {100 * np.sum(med[np.abs(kk) <= 10] ** 2) / np.sum(med ** 2):.0f} %; on |k| >= 20: {100 * np.sum(med[np.abs(kk) >= 20] ** 2) / np.sum(med ** 2):.0f} %")
    # the normalisation it would allow: project a FIXED pattern (estimated once, on one recording) out of every packet of
    # every other recording; the share of the packet-to-packet deviation it removes there, and the white floor's drop
    for f in (0, 1):
        idx = FIELDS[f]; X0 = packets[0]["db"][:, idx] - packets[0]["shp"][idx]; X0 = X0 - X0.mean(1, keepdims=True)
        v0 = np.linalg.svd(X0 - X0.mean(0), full_matrices=False)[2][0]; rem = []
        for pk in packets[1:]:
            X = pk["db"][:, idx] - pk["shp"][idx]; X = X - X.mean(1, keepdims=True); X = X - X.mean(0); d = np.diff(X, axis=0)
            dr = d - np.outer(d @ v0, v0); rem.append(1 - np.sum(dr ** 2) / np.sum(d ** 2))
        print(f"  {'legacy' if f == 0 else 'HT'}: one fixed pattern (from {packets[0] and meta[0]['stamp']} #{meta[0]['seg']} TX{meta[0]['tx']}) projected out of the other {len(rem)} recordings x links "
              f"removes {100 * np.median(rem):.0f} % [{100 * np.min(rem):.0f}, {100 * np.max(rem):.0f}] of the packet-to-packet difference power: the white floor {10 * np.log10(1 / (1 - np.median(rem))):.1f} dB lower")
    print(f"  int8 clipping (|re| or |im| at 127 or more): share of values {100 * allclip.max():.3f} % at most; the 99th percentile of the largest raw value per packet {mx.min():.0f}-{mx.max():.0f} (the limit is 127)")


if __name__ == "__main__":
    main()
