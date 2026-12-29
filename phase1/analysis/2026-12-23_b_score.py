"""Part B scoring (exploratory; plan docs/results/2026-12-22_b_plan.md and the group notes): per building, the five
questions under set-ups T0 (our numbers), T1 (V1 from the first 40 % of the place's empty windows), T3 (a logistic
regression on statistics relative to the place's own empty windows, trained on all OTHER buildings), the fixed numbers'
sweep, and the people count across places (B3).

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_b_score.py A1_JSON FEATURE_JSON...
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
Z, WALK, K_V1 = 5.0, 0.05, 5.0
META = {"Our house": "ESP32 (classic), 3 links at doors, through doors, links 1.9-5.9 m, 100/s",
        "3DO": "ESP32-S3, 1 link, directional antennas, through a plasterboard wall, 100/s",
        "Wallhack1.8k": "ESP32-S3, 1 link, 18 m, line of sight (LOS) and through 5 brick-walled rooms (NLOS), 100/s",
        "WiCount": "ESP32-S3, 1 link, 1.25 m, line of sight, about 87/s",
        "TU Wien 8021099": "ESP32, 1 link, one room in line of sight (LOS) and five rooms through walls (NLOS), 100/s, 4 s images",
        "Intel 20122379": "Intel, 1 link at a computer, one room, 20 MHz, about 60/s",
        "Brescia 14651521": "Broadcom 802.11ax access points (Nexmon), 1 link in one office, 20 / 40 / 80 MHz, about 31/s (so no fast statistic)",
        "WiMANS": "Intel 5300, one link seen as 9 antenna pairs, a classroom, 3 s samples thinned to about 100/s (fast statistic only)",
        "CSI-Bench": "a smart speaker's link to a home router, 5 GHz, 30/s, 10 s samples (slow statistics only)"}


def rob(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v): return np.nan, np.nan
    m = np.median(v); return float(m), float(1.4826 * np.median(np.abs(v - m)))


def metrics(y, p, pos):
    y, p = np.asarray(y), np.asarray(p); tp = int(((y == pos) & (p == pos)).sum()); fp = int(((y != pos) & (p == pos)).sum()); fn = int(((y == pos) & (p != pos)).sum())
    pr = tp / (tp + fp) if tp + fp else np.nan; rc = tp / (tp + fn) if tp + fn else np.nan; f1 = 2 * pr * rc / (pr + rc) if np.isfinite(pr) and np.isfinite(rc) and pr + rc else np.nan
    cl = sorted(set(y)); bal = float(np.mean([np.mean(p[y == c] == c) for c in cl])); acc = float(np.mean(y == p))
    return dict(acc=acc, bal=bal, pr=pr, rc=rc, f1=f1, n=len(y))


def house(a1):
    rows = []
    for w in a1["windows"]:
        if w.get("short_empty") or not all(w["links"].get(str(t)) for t in (1, 2, 3)): continue
        for t in (1, 2, 3):
            L = w["links"][str(t)]
            rows.append(dict(set="Our house", building="Our house", rec=f"{w['st']}#{w['seg']}", link=str(t), label={"empty": "nobody"}.get(w["act"], w["act"]), room=w["truth"] if w["truth"] != "Empty" else None,
                             count=0 if w["act"] == "empty" else 1, A=w["off"], fast=L["fast"], slow=L["slow"], proj=L["proj"], zf=L["zf"], zs=L["zs"], zp=L["zp"], st=w["st"]))
    return rows


def windows_of(rows):
    """group link rows into windows (set, rec, A): best of links"""
    W = defaultdict(list)
    for r in rows: W[(r["building"], r["rec"], round(r.get("A", 0), 2), r.get("img"))].append(r)
    out = []
    for k, rs in W.items():
        def mx(key):
            v = [r.get(key) for r in rs if r.get(key) is not None and np.isfinite(r.get(key))]; return max(v) if v else None
        out.append(dict(set=rs[0]["set"], building=rs[0]["building"], rec=rs[0]["rec"], label=rs[0]["label"], room=rs[0].get("room"), count=rs[0].get("count"), A=k[2],
                        fast=mx("fast"), slow=mx("slow"), proj=mx("proj"), zf=mx("zf"), zs=mx("zs"), zp=mx("zp"), level=mx("level"), links=rs, st=rs[0].get("st")))
    return out


def present_T0(w): return (w["zf"] or -9) > Z or (w["zs"] or -9) > Z


def main():
    a1 = json.load(open(sys.argv[1])); rows = house(a1)
    for p in sys.argv[2:]: rows += [r for r in json.load(open(p))]
    W = windows_of(rows); B = sorted(set(w["building"] for w in W), key=lambda b: (b != "Our house", b))
    print("=" * 120); print("PART B, groups 1-3: per building, our method with the same numbers (T0), with a short empty recording of the place (T1), and a model from the other places (T3)"); print("=" * 120)
    for b in B:
        ws = [w for w in W if w["building"] == b]; s = ws[0]["set"]
        print(f"\n{b}  [{META.get(s, '')}]  windows: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(w['label'] for w in ws).items())) + (f"  (mean rate {np.mean([r.get('rate', 100) for w in ws for r in w['links'] if r.get('rate')]):.0f}/s)" if s != "Our house" else ""))
    # ---------------------------------------------------------------- T1 thresholds per building: first 40 % of its empty windows (in recording order)
    T1 = {}
    for b in B:
        emp = sorted([w for w in W if w["building"] == b and w["count"] == 0], key=lambda w: (w["rec"], w["A"], w["links"][0].get("img") or 0))
        nb = max(1, int(round(0.4 * len(emp)))); base = emp[:nb]
        T1[b] = dict(base={id(w) for w in base}, fast=rob([w["fast"] for w in base]), slow=rob([w["slow"] for w in base]), proj=rob([w["proj"] for w in base]), nbase=len(base))
    def present_T1(w):
        t = T1[w["building"]]; f = t["fast"][0] + K_V1 * t["fast"][1]; s = t["slow"][0] + K_V1 * t["slow"][1] if np.isfinite(t["slow"][0]) else np.inf
        return (w["fast"] is not None and w["fast"] > f) or (w["slow"] is not None and w["slow"] > s)
    def rel(w, key):
        t = T1[w["building"]][key]; return (w[key] - t[0]) / max(t[1], 1e-9) if w[key] is not None and np.isfinite(t[0]) else 0.0
    # ---------------------------------------------------------------- Q1: empty or not
    print("\n" + "-" * 120); print("1. IS IT EMPTY? (a window is 'someone' if: T0 J1b-z z > 5 on the fast or plain slow statistic; T1 V1 from the place's first 40 % of empty windows; T3 a model from the other places)"); print("-" * 120)
    feats = lambda w: [rel(w, "fast"), rel(w, "slow"), rel(w, "proj"), min(w["zf"] or 0, 50), min(w["zs"] or 0, 50), min(w["zp"] or 0, 50)]
    for b in B:
        if b.startswith("TU Wien DA"): continue          # its class 0 is "no activity": whether a person is there is not documented, so it is not used for presence
        ws = [w for w in W if w["building"] == b and w["count"] is not None]
        if not any(w["count"] == 0 for w in ws) or not any(w["count"] > 0 for w in ws): continue
        y = ["someone" if w["count"] > 0 else "empty" for w in ws]
        m0 = metrics(y, ["someone" if present_T0(w) else "empty" for w in ws], "someone")
        ws1 = [w for w in ws if id(w) not in T1[b]["base"]]; y1 = ["someone" if w["count"] > 0 else "empty" for w in ws1]
        m1 = metrics(y1, ["someone" if present_T1(w) else "empty" for w in ws1], "someone")
        tr_old = [w for w in W if w["building"] != b and w["count"] is not None and not w["building"].startswith("TU Wien DA")]
        tr = [w for w in tr_old if w["set"] != ws[0]["set"]]          # group 2 correction: the whole set left out
        clf = LogisticRegression(max_iter=2000).fit(np.array([feats(w) for w in tr]), np.array([1 if w["count"] > 0 else 0 for w in tr]))
        m3 = metrics(y1, ["someone" if v else "empty" for v in clf.predict(np.array([feats(w) for w in ws1]))], "someone")
        clf_o = LogisticRegression(max_iter=2000).fit(np.array([feats(w) for w in tr_old]), np.array([1 if w["count"] > 0 else 0 for w in tr_old]))
        m3o = metrics(y1, ["someone" if v else "empty" for v in clf_o.predict(np.array([feats(w) for w in ws1]))], "someone")
        fa0 = sum(present_T0(w) for w in ws if w["count"] == 0); ne = sum(w["count"] == 0 for w in ws); fa1 = sum(present_T1(w) for w in ws1 if w["count"] == 0); ne1 = sum(w["count"] == 0 for w in ws1)
        per = "; ".join(f"{lab} {sum(present_T0(w) for w in ws if w['label'] == lab)}/{sum(w['label'] == lab for w in ws)}" for lab in sorted(set(w['label'] for w in ws if w['count'] > 0)))
        per1 = "; ".join(f"{lab} {sum(present_T1(w) for w in ws1 if w['label'] == lab)}/{sum(w['label'] == lab for w in ws1)}" for lab in sorted(set(w['label'] for w in ws1 if w['count'] > 0)))
        print(f"  {b:22s} T0: acc {m0['acc']:.2f}, bal {m0['bal']:.2f}, someone P {m0['pr']:.2f} R {m0['rc']:.2f} F1 {m0['f1']:.2f}, false alarms {fa0}/{ne} | T1: bal {m1['bal']:.2f}, F1 {m1['f1']:.2f}, false alarms {fa1}/{ne1} | T3 (other sets): bal {m3['bal']:.2f}, F1 {m3['f1']:.2f} [group 1's way, other buildings: bal {m3o['bal']:.2f}]  (found T0: {per}) (found T1: {per1})")
        if ws[0]["set"].startswith("Brescia"):
            for day in sorted(set(w["links"][0].get("day") for w in ws)):
                wd = [w for w in ws if w["links"][0].get("day") == day]; wd1 = [w for w in wd if id(w) not in T1[b]["base"]]
                print(f"      same day {day}: " + "; ".join(f"{lab}: T0 {sum(present_T0(w) for w in wd if w['label'] == lab)}/{sum(w['label'] == lab for w in wd)}, T1 {sum(present_T1(w) for w in wd1 if w['label'] == lab)}/{sum(w['label'] == lab for w in wd1)}" for lab in sorted(set(w['label'] for w in wd))))
    # ---------------------------------------------------------------- Q3: walking or not
    print("\n" + "-" * 120); print("3. WALKING OR NOT (T0: present by J1b-z and the best fast statistic above 0.05; T1: present by V1 and fast above 0.05; T3: model from the other places)"); print("-" * 120)
    is_walk = lambda w: w["label"] in ("walking", "walking + waving")
    featsw = lambda w: [rel(w, "fast"), min(w["zf"] or 0, 50), (w["fast"] or 0)]
    for b in B:
        ws = [w for w in W if w["building"] == b and (w["count"] is None or w["count"] <= 1)]          # one person or nobody
        if not any(is_walk(w) for w in ws) or not any(not is_walk(w) for w in ws): continue
        y = ["walking" if is_walk(w) else "not" for w in ws]
        m0 = metrics(y, ["walking" if present_T0(w) and (w["fast"] or -9) > WALK else "not" for w in ws], "walking")
        ws1 = [w for w in ws if id(w) not in T1[b]["base"]]; y1 = ["walking" if is_walk(w) else "not" for w in ws1]
        m1 = metrics(y1, ["walking" if present_T1(w) and (w["fast"] or -9) > WALK else "not" for w in ws1], "walking")
        tr = [w for w in W if w["set"] != ws[0]["set"] and w["fast"] is not None]          # group 2 correction: the whole set left out
        clf = LogisticRegression(max_iter=2000).fit(np.array([featsw(w) for w in tr]), np.array([1 if is_walk(w) else 0 for w in tr]))
        m3 = metrics(y1, ["walking" if v else "not" for v in clf.predict(np.array([featsw(w) for w in ws1]))], "walking")
        fv = np.array([w["fast"] if w["fast"] is not None else -9 for w in ws]); yy = np.array([is_walk(w) for w in ws]); cands = np.unique(fv)
        best = max(((np.mean(fv[yy] > c) + np.mean(fv[~yy] <= c)) / 2, c) for c in cands)
        print(f"  {b:22s} T0: acc {m0['acc']:.2f}, bal {m0['bal']:.2f}, walking P {m0['pr']:.2f} R {m0['rc']:.2f} F1 {m0['f1']:.2f} | T1: bal {m1['bal']:.2f}, F1 {m1['f1']:.2f} | T3: bal {m3['bal']:.2f}, F1 {m3['f1']:.2f} | "
              f"own best fast cut {best[1]:+.3f} (bal {best[0]:.2f}) against ours 0.05 (bal {(np.mean(fv[yy] > WALK) + np.mean(fv[~yy] <= WALK)) / 2:.2f})")
    # ---------------------------------------------------------------- Q4: postures at rest against empty
    print("\n" + "-" * 120); print("4. POSTURES AT REST against nobody (found present at T0 and T1; threshold-free AUC of the best statistic)"); print("-" * 120)
    def auc(p, q): p, q = np.asarray(p, float), np.asarray(q, float); return float(np.mean((p[:, None] > q[None, :]) + 0.5 * (p[:, None] == q[None, :]))) if len(p) and len(q) else np.nan
    for b in B:
        ws = [w for w in W if w["building"] == b]; emp = [w for w in ws if w["count"] == 0]
        for lab in ("standing", "sitting", "lying", "asleep", "still", "sitting down", "lying down", "standing up"):
            xs = [w for w in ws if w["label"] == lab]
            if not xs or not emp: continue
            xs1 = [w for w in xs if id(w) not in T1[b]["base"]]
            line = f"  {b:22s} {lab:8s} ({len(xs):3d}): found T0 {sum(present_T0(w) for w in xs)}/{len(xs)}, T1 {sum(present_T1(w) for w in xs1)}/{len(xs1)}; AUC against nobody"
            for key in ("fast", "slow", "proj"):
                p = [w[key] for w in xs if w[key] is not None]; q = [w[key] for w in emp if w[key] is not None]
                if p and q: line += f" {key} {auc(p, q):.2f}"
            print(line)
    # ---------------------------------------------------------------- fixed numbers: the presence z cut and V1's spreads, per building
    print("\n" + "-" * 120); print("THE FIXED NUMBERS, per building: our value, the building's own best, and what keeping ours costs (balanced accuracy, empty against someone)"); print("-" * 120)
    for b in B:
        if b.startswith("TU Wien DA"): continue
        ws = [w for w in W if w["building"] == b and w["count"] is not None]
        if not any(w["count"] == 0 for w in ws) or not any(w["count"] > 0 for w in ws): continue
        yy = np.array([w["count"] > 0 for w in ws]); zz = np.array([max(w["zf"] or -9, w["zs"] or -9) for w in ws])
        bal = lambda c: (np.mean(zz[yy] > c) + np.mean(zz[~yy] <= c)) / 2; cands = np.unique(zz); bz = max((bal(c), c) for c in cands)
        ws1 = [w for w in ws if id(w) not in T1[b]["base"]]; y1 = np.array([w["count"] > 0 for w in ws1])
        def balk(k):
            t = T1[b]; f = t["fast"][0] + k * t["fast"][1]; s = t["slow"][0] + k * t["slow"][1] if np.isfinite(t["slow"][0]) else np.inf
            p_ = np.array([((w["fast"] or -9) > f) or ((w["slow"] or -9) > s) for w in ws1]); return (np.mean(p_[y1]) + np.mean(~p_[~y1])) / 2 if y1.any() and (~y1).any() else np.nan
        ks = np.arange(1.0, 10.01, 0.5); bk = max((balk(k), k) for k in ks)
        print(f"  {b:22s} J1b-z cut: ours 5 -> bal {bal(Z):.2f}; own best {bz[1]:.1f} -> {bz[0]:.2f} | V1 spreads: ours 5 -> bal {balk(K_V1):.2f}; own best {bk[1]:.1f} -> {bk[0]:.2f}")
    # ---------------------------------------------------------------- B3: people count across places (plan: quiet share, level, fast; a cut carried between sets)
    print("\n" + "-" * 120); print("B3. MORE THAN ONE PERSON across places: the quiet-second share (per second, motion power under twice the noise; each place's empty band-to-floor ratio from its T1 windows), "
                                    "the slow and fast statistics relative to the place's T1, the level; AUC per neighbouring pair of counts; '1 against 2 or more' at carried cuts"); print("-" * 120)
    def qshare(w):
        base = [x for x in W if x["building"] == w["building"] and id(x) in T1[w["building"]]["base"]]
        L = [r for r in w["links"] if r.get("P")]
        if not L or not base: return None
        num = sum(np.array(r["P"]) for r in L); ref = 0
        for r in L:
            rr = [x["ratio"] for bw in base for x in bw["links"] if x["link"] == r["link"] and x.get("ratio")]
            ref = ref + 2 * (np.median(rr) if rr else 1.0) * r["FL"]
        return float(np.mean(num < ref))
    def relv(w, key):
        t = T1[w["building"]][key]; return (w[key] - t[0]) / max(t[1], 1e-9) if w[key] is not None and np.isfinite(t[0]) else None
    stats = {"quiet share (lower = more)": lambda w: (lambda q: -q if q is not None else None)(qshare(w)), "slow, rel. T1": lambda w: relv(w, "slow"),
             "fast, rel. T1": lambda w: relv(w, "fast"), "level": lambda w: w.get("level")}
    CB = [b for b in B if len(set(w["count"] for w in W if w["building"] == b and w["count"] is not None and w["count"] > 0)) >= 2]
    Q = {b: [(w["count"], qshare(w), w) for w in W if w["building"] == b and w["count"] is not None and w["count"] > 0] for b in CB}
    def best_cut(pairs):
        if not pairs: return None
        q = np.array([v for _, v in pairs]); y = np.array([c >= 2 for c, _ in pairs])
        if y.all() or (~y).all(): return None
        return max(((np.mean(q[y] < c) + np.mean(q[~y] >= c)) / 2, c) for c in np.unique(q))
    carried = {"built scenes (ours)": 0.85}
    for b in CB:
        bc = best_cut([(c, q) for c, q, _ in Q[b] if q is not None])
        if bc and b == "Brescia 40 MHz": carried["Brescia 40 MHz"] = float(bc[1])
    for b in CB:
        ws = [w for w in W if w["building"] == b and w["count"] is not None]; cnts = sorted(set(w["count"] for w in ws))
        qq = [(c, q) for c, q, _ in Q[b] if q is not None]
        print(f"  {b:22s} quiet-second share median per count: " + ", ".join(f"{c}: {np.median([q for k, q in qq if k == c]):.2f} (n {sum(k == c for k, _ in qq)})" for c in cnts if c > 0 and any(k == c for k, _ in qq)))
        for name, fn in stats.items():
            vals = [(w["count"], fn(w)) for w in ws]; vals = [(c, v) for c, v in vals if v is not None and np.isfinite(v)]
            if not vals: continue
            prs = []
            for c0, c1 in zip(cnts[:-1], cnts[1:]):
                p = [v for c, v in vals if c == c1]; q = [v for c, v in vals if c == c0]
                if p and q: prs.append(f"{c0}-{c1} {auc(p, q):.2f}")
            one = [v for c, v in vals if c == 1]; more = [v for c, v in vals if c >= 2]
            extra = f"; 2+ against 1: {auc(more, one):.2f}" if one and more else ""
            print(f"      AUC per neighbouring pair, {name:28s}: " + ", ".join(prs) + extra)
        own = best_cut(qq)
        for nm, cut in carried.items():
            one = [q for c, q in qq if c == 1]; more = [q for c, q in qq if c >= 2]
            if one and more and nm != b:
                print(f"      quiet share cut carried from {nm} ({cut:.2f}): '2 or more' recall {np.mean(np.array(more) < cut):.2f}, one called '2 or more' {np.mean(np.array(one) < cut):.2f}, balanced {(np.mean(np.array(more) < cut) + np.mean(np.array(one) >= cut)) / 2:.2f}")
        if own: print(f"      its own best quiet-share cut {own[1]:.2f}: balanced {own[0]:.2f}")
        if any("all still" in w["label"] for w in ws):
            for kind, one in (("all still", "still"), ("all walking", "walking")):
                sub = [w for w in ws if w["count"] == 0 or (w["count"] == 1 and w["label"] == one) or kind in w["label"]]
                vals = [(w["count"], relv(w, "fast")) for w in sub]; vals = [(c, v) for c, v in vals if v is not None and np.isfinite(v)]
                cs = sorted(set(c for c, _ in vals)); prs = []
                for c0, c1 in zip(cs[:-1], cs[1:]):
                    p_ = [v for c, v in vals if c == c1]; q_ = [v for c, v in vals if c == c0]
                    if p_ and q_: prs.append(f"{c0}-{c1} {auc(p_, q_):.2f}")
                one_ = [v for c, v in vals if c == 1]; more_ = [v for c, v in vals if c >= 2]
                print(f"      people {kind:11s}: fast rel. T1 median per count " + ", ".join(f"{c}: {np.median([v for k, v in vals if k == c]):+.1f} (n {sum(k == c for k, _ in vals)})" for c in cs)
                      + "; AUC per neighbouring pair " + ", ".join(prs) + (f"; 2+ against 1: {auc(more_, one_):.2f}" if one_ and more_ else ""))
        if ws[0]["set"].startswith("Brescia"):
            for day in sorted(set(w["links"][0].get("day") for w in ws)):
                dd = [(w["count"], qshare(w), relv(w, "slow")) for w in ws if w["links"][0].get("day") == day]
                cs = sorted(set(c for c, _, _ in dd))
                if len(cs) < 2: continue
                print(f"      same day {day}: quiet share median per count " + ", ".join(f"{c}: {np.median([q for k, q, _ in dd if k == c and q is not None]):.2f}" for c in cs if any(k == c and q is not None for k, q, _ in dd))
                      + "; slow rel. T1 median per count " + ", ".join(f"{c}: {np.median([v for k, _, v in dd if k == c and v is not None]):+.1f}" for c in cs if any(k == c and v is not None for k, _, v in dd)))

if __name__ == "__main__":
    main()
