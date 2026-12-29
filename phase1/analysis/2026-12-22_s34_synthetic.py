"""S34 (exploratory; plan docs/results/2026-12-22_s34_plan.md, committed before any outcome): synthetic two-person scenes
from our own one-person recordings. On one link of one session, two recordings' packets are aligned (per packet and
training field: the amplitude-weighted phase line removed, the field divided by its mean amplitude), paired by sequence
offset, and added minus the resting channel (the aligned complex mean of the session's baseline from 60 s). The frozen
statistics of score_next_session.py and block E's quiet seconds (score_helper_and_second_place.py) run on the sums
unchanged. Scenes: (a) two walkers in one room, (b) two walkers in two rooms, (c) a walker and a standing person (same
room, other room), (d) a walker plus a nobody-home window (the one-person control), (e) two nobody-home windows (the
noise reference), (f) a walk added to itself, (g) a single recording through the alignment alone, and the plain
one-walker windows.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s34_synthetic.py
"""
import importlib.util, itertools, json, sys, zlib
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections, rawwin  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
NAME = {1: "orange", 2: "white", 3: "yellow"}; OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; ROOMS = ("Room A", "Room B", "Room C")
SESS = {"2026-12-21_223210": dict(base=1, empty=(1, 2, 33)), "2026-12-20_020702": dict(base=2, empty=(2,))}
W50 = ((10.0, 60.0), (60.0, 110.0), (110.0, 160.0)); W100 = ((10.0, 110.0),); E50 = ((60.0, 110.0), (110.0, 160.0), (160.0, 210.0), (210.0, 260.0)); E100 = ((60.0, 160.0), (160.0, 260.0))
FCOL = {f: np.where(rawwin.LTF == f)[0] for f in (0, 1)}; K = rawwin.K108.astype(float)
G = {}                                       # global data, filled before the workers fork


def steps(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr)
    relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
    out = {}
    for g in side["segments"]:
        if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
        act = relab.get(g["id"], g.get("activity")); dur = g["t_stop"] - g["t_start"]
        if g["kind"] == "teach" and g.get("place") in ROOMS and act in ("walking", "standing") and (act == "walking" or dur >= 119):
            out[g["id"]] = dict(kind=act, room=g["place"], t0=g["t_start"], dur=dur)
        elif g["id"] in SESS[st]["empty"]:
            out[g["id"]] = dict(kind="empty", room=None, t0=g["t_start"], dur=dur)
    return side, out


def align(csi):
    """per packet and training field: the amplitude-weighted phase line through the good subcarriers removed from the
    whole field, and the field divided by its mean amplitude over the good subcarriers"""
    H = csi.astype(np.complex128); out = np.empty_like(H)
    for f in (0, 1):
        cols = sns.FCOLS[f]; allc = FCOL[f]; kk = K[cols]; amp = np.abs(H[:, cols]); ph = np.unwrap(np.angle(H[:, cols]), axis=1); w = amp ** 2
        sw = np.maximum(w.sum(1), 1e-12); kx = (w * kk).sum(1) / sw; px = (w * ph).sum(1) / sw
        sl = (w * (kk - kx[:, None]) * (ph - px[:, None])).sum(1) / np.maximum((w * (kk - kx[:, None]) ** 2).sum(1), 1e-12)
        line = px[:, None] + sl[:, None] * (K[allc][None, :] - kx[:, None]); m = np.maximum(amp.mean(1), 1e-9)
        out[:, allc] = H[:, allc] * np.exp(-1j * line) / m[:, None]
    return out


def clean(t, seq, csi):
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    ok = (np.abs(csi[:, sns.GOOD][:, sns.LF == 0]).mean(1) > 0) & (np.abs(csi[:, sns.GOOD][:, sns.LF == 1]).mean(1) > 0)
    return t[ok], seq[ok], csi[ok]


def cut(st, sid, tx, a, b):
    t, seq, raw, al = G["data"][st][sid][tx]; t0 = G["steps"][st][sid]["t0"]; i, j = np.searchsorted(t, [t0 + a, t0 + b]); return t[i:j], seq[i:j], raw[i:j], al[i:j]


def build(spec, tx):
    """spec: (kind, st, [(sid, a, b), ...]) with one or two parts -> (t, seq, csi, A, B) on X's clock; kind 'raw' uses the raw
    packets of one part, 'aligned' its aligned packets, 'sum' the aligned sum minus the resting channel"""
    kind, st, parts = spec; tX, sX, rX, aX = cut(st, *parts[0][:1], tx, *parts[0][1:]); A = G["steps"][st][parts[0][0]]["t0"] + parts[0][1]; B = A + (parts[0][2] - parts[0][1])
    if kind == "raw": return tX, sX, rX, A, B
    if kind == "aligned": return tX, sX, aX.astype(np.complex64), A, B
    tY, sY, rY, aY = cut(st, *parts[1][:1], tx, *parts[1][1:])
    if len(sX) == 0 or len(sY) == 0: return tX[:0], sX[:0], aX[:0], A, B
    relX, relY = sX - sX[0], sY - sY[0]; common, iX, iY = np.intersect1d(relX, relY, return_indices=True)
    H = aX[iX] + aY[iY] - G["rest"][st][tx]
    return tX[iX], sX[iX], H.astype(np.complex64), A, B


def link_values(t, seq, csi, A, B, tx, rng, full):
    if len(t) < sns.FAST_PKTS: return None
    amp = sns.perfield(csi); X = sns.blocks(t, amp, A, B)
    v = dict(fast=sns.fast_stat(amp, seq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
             proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan, plane=sns.plane_share_window(t, csi, A, B, tx), n=len(t))
    if full:
        zf, zs = sns.zlink_arrays(t, seq, amp, A, B, rng); zp = sns.zlink_arrays(t, seq, amp, A, B, rng, use_proj=True)[1]
        v.update(zf=zf, zs=zs, zp=zp); v["_q"] = (t, amp)
    return v


def work(job):
    name, spec, full = job; out = {}; links = []
    rng = np.random.default_rng(zlib.crc32(repr(job[:2]).encode()))
    for tx in (1, 2, 3):
        t, seq, csi, A, B = build(spec, tx); v = link_values(t, seq, csi, A, B, tx, rng, full)
        if v is None: return name, spec, None
        if full: links.append(v.pop("_q"))
        out[tx] = v
    if full and abs((B - A) - 50.0) < 1e-6:
        P, FL, BP, FP = hs.quiet_arrays(links, A); out["quiet_parts"] = (P, FL, BP / FP)
    return name, spec, out


def main():
    jobs = []
    for st in SESS:
        side, S = steps(st); G.setdefault("steps", {})[st] = S
        need = [(sid, s["t0"] + (10 if s["kind"] != "empty" else 60) - 1, s["t0"] + min(s["dur"], 160 if s["kind"] != "empty" else 260) + 1) for sid, s in S.items()]
        D = rawwin.load(ROOT / "phase1/data" / side["raw_file"], need); G.setdefault("data", {})[st] = {}
        for sid in S:
            G["data"][st][sid] = {}
            for tx, (t, seq, csi) in D.get(sid, {}).items():
                t, seq, csi = clean(t, seq, csi); G["data"][st][sid][tx] = (t, seq, csi, align(csi).astype(np.complex64))
        del D
        b = SESS[st]["base"]; G.setdefault("rest", {})[st] = {}
        for tx in (1, 2, 3):
            t, seq, raw, al = G["data"][st][b][tx]; i = np.searchsorted(t, S[b]["t0"] + 60); G["rest"][st][tx] = al[i:].mean(0)
        walks = {r: [sid for sid, s in S.items() if s["kind"] == "walking" and s["room"] == r] for r in ROOMS}
        stands = {r: [sid for sid, s in S.items() if s["kind"] == "standing" and s["room"] == r] for r in ROOMS}
        nw = lambda sid, wins: [w for w in wins if w[1] <= S[sid]["dur"] + 1e-6]
        long_walks = {r: [sid for sid in walks[r] if S[sid]["dur"] >= 119] for r in ROOMS}
        empties = [(e, w) for e in SESS[st]["empty"] for w in E50]; e100 = [(e, w) for e in SESS[st]["empty"] for w in E100]; k = 0; k1 = 0
        for r in ROOMS:
            for sid in walks[r]:
                for i, w in enumerate(nw(sid, W50)):
                    jobs.append((("plain", st, r, sid, i, 50), ("raw", st, [(sid, *w)]), True))
                    jobs.append((("g aligned alone", st, r, sid, i, 50), ("aligned", st, [(sid, *w)]), True))
                    e, we = empties[k % len(empties)]; k += 1
                    jobs.append((("d walker + empty", st, r, sid, i, 50), ("sum", st, [(sid, *w), (e, *we)]), True))
                    if sid in long_walks[r]: jobs.append((("f walk + itself", st, r, sid, i, 50), ("sum", st, [(sid, *w), (sid, *w)]), True))
                for i, w in enumerate(nw(sid, W100)):
                    jobs.append((("plain", st, r, sid, i, 100), ("raw", st, [(sid, *w)]), False))
                    e, we = e100[k1 % len(e100)]; k1 += 1
                    jobs.append((("d walker + empty", st, r, sid, i, 100), ("sum", st, [(sid, *w), (e, *we)]), False))
            for x, y in itertools.combinations(walks[r], 2):
                for i, (wx, wy) in enumerate(zip(nw(x, W50), nw(y, W50))): jobs.append((("a two walkers, same room", st, r, (x, y), i, 50), ("sum", st, [(x, *wx), (y, *wy)]), True))
                for i, (wx, wy) in enumerate(zip(nw(x, W100), nw(y, W100))): jobs.append((("a two walkers, same room", st, r, (x, y), i, 100), ("sum", st, [(x, *wx), (y, *wy)]), False))
        for r1, r2 in itertools.combinations(ROOMS, 2):
            for x in long_walks[r1]:
                for y in long_walks[r2]:
                    for i, (wx, wy) in enumerate(zip(nw(x, W50), nw(y, W50))): jobs.append((("b two walkers, two rooms", st, (r1, r2), (x, y), i, 50), ("sum", st, [(x, *wx), (y, *wy)]), True))
        for r1 in ROOMS:
            for r2 in ROOMS:
                for x in long_walks[r1]:
                    for y in stands[r2]:
                        for i, (wx, wy) in enumerate(zip(nw(x, W50), nw(y, W50))):
                            jobs.append((("c walker + standing, " + ("same room" if r1 == r2 else "two rooms"), st, (r1, r2), (x, y), i, 50), ("sum", st, [(x, *wx), (y, *wy)]), True))
        E = SESS[st]["empty"]
        pairs = list(itertools.combinations(E, 2)) if len(E) > 1 else [(E[0], E[0])]
        for e1, e2 in pairs:
            for i in range(len(E50)):
                w1 = E50[i]; w2 = E50[(i + 2) % len(E50)] if e1 == e2 else E50[i]
                jobs.append((("e two empties", st, None, (e1, e2), i, 50), ("sum", st, [(e1, *w1), (e2, *w2)]), True))
    print(f"S34: {len(jobs)} synthetic or plain windows; aligned packets in memory for {sum(len(v) for v in G['data'].values())} recordings", flush=True)
    with get_context("fork").Pool(8) as pool: res = pool.map(work, jobs, chunksize=2)
    out = [(n, v) for n, spec, v in res if v is not None]; lost = [n for n, spec, v in res if v is None]
    print(f"  windows with every link: {len(out)}; left out (a link with too few packets): {len(lost)}")
    report(out)


def report(out):
    by = {}
    for n, v in out: by.setdefault((n[0], n[5]), []).append((n, v))
    # the quiet-second reference from the noise reference (e), per session
    ratio = {}
    for st in SESS:
        r = [v["quiet_parts"][2] for n, v in by.get(("e two empties", 50), []) if n[1] == st and "quiet_parts" in v]
        ratio[st] = np.median(r, 0) if r else None
    def q(n, v):
        if "quiet_parts" not in v or ratio[n[1]] is None: return np.nan
        P, FL, _ = v["quiet_parts"]; return float(np.mean(P.sum(0) < hs.E_QUIET_K * (ratio[n[1]] * FL).sum()))
    print("\n0. CHECKS OF THE CONSTRUCTION")
    pl = {(n[1], n[3], n[4]): v for n, v in by.get(("plain", 50), [])}; al = {(n[1], n[3], n[4]): v for n, v in by.get(("g aligned alone", 50), [])}
    for key in ("fast", "slow", "proj", "plane"):
        d = [abs(al[k][tx][key] - pl[k][tx][key]) for k in pl if k in al for tx in (1, 2, 3) if np.isfinite(pl[k][tx][key])]
        print(f"  (g) a recording through the alignment alone against the raw recording, {key}: largest difference {max(d):.2e} over {len(d)} link-windows")
    for tx in (1, 2, 3):
        p1 = [v[tx]["plane"] for n, v in by.get(("plain", 50), []) if OWN[n[2]] == tx]; pf = [v[tx]["plane"] for n, v in by.get(("f walk + itself", 50), []) if OWN[n[2]] == tx]
        if p1 and pf: print(f"  (f) a walk added to itself, own board {NAME[tx]}: plane share median {np.median(pf):.3f} against the plain walk's {np.median(p1):.3f}")
    for st in SESS:
        e = [v for n, v in by.get(("e two empties", 50), []) if n[1] == st]
        if e: print(f"  (e) two nobody-home windows ({st}, {len(e)}): plane share median orange/white/yellow " + "/".join(f"{np.median([x[tx]['plane'] for x in e]):.3f}" for tx in (1, 2, 3))
                    + "; quiet-second reference ratio " + "/".join(f"{x:.3f}" for x in ratio[st]))

    print("\n1. THE PLANE SHARE: two walkers in one room (a) against one walker plus an empty window (d); lower = two; per room and board")
    for wl in (50, 100):
        print(f"  {wl} s windows:")
        for r in ROOMS:
            for tx in (OWN[r],) + tuple(t for t in (1, 2, 3) if t != OWN[r]):
                a_ = [v[tx]["plane"] for n, v in by.get(("a two walkers, same room", wl), []) if n[2] == r]
                d_ = [v[tx]["plane"] for n, v in by.get(("d walker + empty", wl), []) if n[2] == r]
                p_ = [v[tx]["plane"] for n, v in by.get(("plain", wl), []) if n[2] == r]
                if not a_ or not d_: continue
                print(f"    {r} {NAME[tx]:6s}{' (own)' if tx == OWN[r] else '      '}: two walkers {len(a_):2d} windows median {np.median(a_):.3f} [{min(a_):.3f}, {max(a_):.3f}]; "
                      f"control {len(d_):2d} median {np.median(d_):.3f}; plain walk {np.median(p_):.3f}; drop {np.median(d_) - np.median(a_):+.3f}; AUC (lower = two) {sns.auc([-x for x in a_], [-x for x in d_]):.2f}")
    print("\n2. WHICH BOARDS SEE A MOVER (50 s windows): per scene, how often each set of boards is above the fast cut (0.05), and present by J1b-z (block C)")
    def sets(lst, key):
        c = {}
        for n, v in lst:
            s_ = tuple(NAME[tx] for tx in (1, 2, 3) if (v[tx]["fast"] > sns.WALK_FAST if key == "fast" else (v[tx]["zf"] > sns.J1_Z or v[tx]["zs"] > sns.J1_Z)))
            c[s_] = c.get(s_, 0) + 1
        return ", ".join(f"{'+'.join(k_) or 'none'} {c_}" for k_, c_ in sorted(c.items(), key=lambda kv: -kv[1]))
    for scene in ("plain", "d walker + empty", "a two walkers, same room", "b two walkers, two rooms", "c walker + standing, same room", "c walker + standing, two rooms", "e two empties"):
        lst = by.get((scene, 50), [])
        if lst: print(f"  {scene} ({len(lst)}): fast cut: {sets(lst, 'fast')} | J1b-z: {sets(lst, 'j')}")
    print("  two walkers in two rooms (b): both walkers' own boards above the fast cut / present by J1b-z, per room pair; the same rate in the one-walker control (d) for the second room's board")
    for r1, r2 in itertools.combinations(ROOMS, 2):
        b_ = [v for n, v in by.get(("b two walkers, two rooms", 50), []) if n[2] == (r1, r2)]
        if not b_: continue
        bf = sum(v[OWN[r1]]["fast"] > sns.WALK_FAST and v[OWN[r2]]["fast"] > sns.WALK_FAST for v in b_); bj = sum(all(v[OWN[r]]["zf"] > sns.J1_Z or v[OWN[r]]["zs"] > sns.J1_Z for r in (r1, r2)) for v in b_)
        d1 = [v for n, v in by.get(("d walker + empty", 50), []) if n[2] == r1]; d2 = [v for n, v in by.get(("d walker + empty", 50), []) if n[2] == r2]
        df = sum(v[OWN[r2]]["fast"] > sns.WALK_FAST for v in d1) + sum(v[OWN[r1]]["fast"] > sns.WALK_FAST for v in d2)
        dj = sum(v[OWN[r2]]["zf"] > sns.J1_Z or v[OWN[r2]]["zs"] > sns.J1_Z for v in d1) + sum(v[OWN[r1]]["zf"] > sns.J1_Z or v[OWN[r1]]["zs"] > sns.J1_Z for v in d2)
        print(f"    {r1} + {r2}: both own boards above the fast cut {bf} of {len(b_)}, present by J1b-z {bj} of {len(b_)} | one walker only: the other room's own board above the fast cut "
              f"{df} of {len(d1) + len(d2)}, present by J1b-z {dj} of {len(d1) + len(d2)}")
    print("\n3. THE REGISTERED BLOCK E FLOW: quiet-second share (median, windows) per scene; E2 against E1 = (a) against (d), AUC of fewer quiet seconds")
    for scene in ("plain", "d walker + empty", "a two walkers, same room", "b two walkers, two rooms", "c walker + standing, same room", "c walker + standing, two rooms", "e two empties"):
        lst = by.get((scene, 50), [])
        if lst:
            qs = [q(n, v) for n, v in lst]; print(f"  {scene} ({len(lst)}): quiet-second share median {np.nanmedian(qs):.2f} [{np.nanmin(qs):.2f}, {np.nanmax(qs):.2f}]")
    for r in ROOMS:
        qa = [q(n, v) for n, v in by.get(("a two walkers, same room", 50), []) if n[2] == r]; qd = [q(n, v) for n, v in by.get(("d walker + empty", 50), []) if n[2] == r]
        if qa and qd: print(f"    {r}: two walkers against one walker plus empty: AUC (fewer quiet seconds = two) {sns.auc([-x for x in qa], [-x for x in qd]):.2f} ({len(qa)} against {len(qd)} windows)")
    print("  per-link medians per scene (fast / plain slow / projection / plane share):")
    for scene in ("d walker + empty", "a two walkers, same room", "b two walkers, two rooms", "c walker + standing, same room", "c walker + standing, two rooms", "e two empties"):
        lst = by.get((scene, 50), [])
        if lst: print(f"    {scene}: " + "; ".join(f"{NAME[tx]} " + " / ".join(f"{np.nanmedian([v[tx][k_] for n, v in lst]):+.3f}" for k_ in ("fast", "slow", "proj", "plane")) for tx in (1, 2, 3)))
    print("\n4. THE REGISTERED RULES WITH A SECOND PERSON (J1b-z presence; walking if the best fast statistic is above 0.05; room = the strongest board by the fast statistic)")
    def calls(lst):
        out_ = {}
        for n, v in lst:
            pres = any(v[tx]["zf"] > sns.J1_Z or v[tx]["zs"] > sns.J1_Z for tx in (1, 2, 3)); best = max(v[tx]["fast"] for tx in (1, 2, 3))
            act = "not present" if not pres else ("walking" if best > sns.WALK_FAST else "still"); room = sns.BOARD_ROOM[max((1, 2, 3), key=lambda tx: v[tx]["fast"])]
            out_.setdefault(n[2], []).append((act, room))
        return out_
    for scene in ("plain", "d walker + empty", "a two walkers, same room", "b two walkers, two rooms", "c walker + standing, same room", "c walker + standing, two rooms"):
        for where, cl in sorted(calls(by.get((scene, 50), [])).items(), key=lambda kv: str(kv[0])):
            acts = {}; rooms = {}
            for a_, r_ in cl: acts[a_] = acts.get(a_, 0) + 1; rooms[r_] = rooms.get(r_, 0) + 1
            print(f"  {scene:32s} {str(where):24s} ({len(cl):2d}): activity " + ", ".join(f"{k_} {c_}" for k_, c_ in acts.items()) + " | room named " + ", ".join(f"{k_} {c_}" for k_, c_ in sorted(rooms.items())))


if __name__ == "__main__":
    main()
