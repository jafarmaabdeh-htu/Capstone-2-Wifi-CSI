"""S35b (POST HOC, added after S35's first output, which held only 1 such window in its halves): why S34's registered room
rule named the empty Room A with walkers in Rooms B and C. S34's own 20 windows rebuilt exactly as S34 built them (its
long walks in B and C, same session, window i with window i), with each board's fast statistic, beside the median fast
statistic of each board for ONE walker alone in each room (the plain one-walker windows of the same session, 50 s from
10 s) and for one walker plus a nobody-home window (S34's control, the same doubled noise).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s35b_room_a.py
"""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import rawwin  # noqa: E402
_m = importlib.util.spec_from_file_location("s34", HERE / "2026-12-22_s34_synthetic.py"); s34 = importlib.util.module_from_spec(_m); sys.modules["s34"] = s34; _m.loader.exec_module(s34)
sns = s34.sns; NAME = {1: "orange", 2: "white", 3: "yellow"}; ROOMS = ("Room A", "Room B", "Room C")
for st in s34.SESS:
    side, S = s34.steps(st); s34.G.setdefault("steps", {})[st] = S
    need = [(sid, s["t0"] + (10 if s["kind"] != "empty" else 60) - 1, s["t0"] + min(s["dur"], 160 if s["kind"] != "empty" else 260) + 1) for sid, s in S.items()]
    D = rawwin.load(ROOT / "phase1/data" / side["raw_file"], need); s34.G.setdefault("data", {})[st] = {}
    for sid in S:
        s34.G["data"][st][sid] = {tx: (lambda c: (c[0], c[1], c[2], s34.align(c[2]).astype(np.complex64)))(s34.clean(*v)) for tx, v in D.get(sid, {}).items()}
    del D; b = s34.SESS[st]["base"]; s34.G.setdefault("rest", {})[st] = {}
    for tx in (1, 2, 3):
        t, seq, raw, al = s34.G["data"][st][b][tx]; i = np.searchsorted(t, S[b]["t0"] + 60); s34.G["rest"][st][tx] = al[i:].mean(0)
    walks = {r: [sid for sid, s in S.items() if s["kind"] == "walking" and s["room"] == r] for r in ROOMS}
    longw = {r: [sid for sid in walks[r] if S[sid]["dur"] >= 119] for r in ROOMS}
    nw = lambda sid: [w for w in s34.W50 if w[1] <= S[sid]["dur"] + 1e-6]
    def fast(spec):
        out = []
        for tx in (1, 2, 3):
            t, seq, csi, A, B = s34.build(spec, tx); out.append(sns.fast_stat(sns.perfield(csi), seq) if len(t) >= sns.FAST_PKTS else np.nan)
        return np.array(out)
    E = [(e, w) for e in s34.SESS[st]["empty"] for w in s34.E50]
    plain = {r: np.array([fast(("raw", st, [(sid, *w)])) for sid in walks[r] for w in nw(sid)]) for r in ROOMS}
    ctrl = {r: np.array([fast(("sum", st, [(sid, *w), (E[k % len(E)][0], *E[k % len(E)][1])])) for k, (sid, w) in enumerate([(sid, w) for sid in walks[r] for w in nw(sid)])]) for r in ROOMS}
    print(f"\n{st}: median fast statistic orange / white / yellow for one walker in each room (plain | plus a nobody-home window):")
    for r in ROOMS: print(f"  {r}: " + " / ".join(f"{x:+.3f}" for x in np.median(plain[r], 0)) + "  |  " + " / ".join(f"{x:+.3f}" for x in np.median(ctrl[r], 0)))
    print("  S34's windows with walkers in Room B and Room C (window i with window i): fast orange / white / yellow; the registered rule's room")
    nA = n = 0
    for x in longw["Room B"]:
        for y in longw["Room C"]:
            for i, (wx, wy) in enumerate(zip(nw(x), nw(y))):
                f = fast(("sum", st, [(x, *wx), (y, *wy)])); room = sns.BOARD_ROOM[int(np.nanargmax(f)) + 1]; n += 1; nA += room == "Room A"
                print(f"    #{x} {wx[0]:.0f}-{wx[1]:.0f} s + #{y} {wy[0]:.0f}-{wy[1]:.0f} s: " + " / ".join(f"{v:+.3f}" for v in f) + f" -> {room}" + ("   <- the empty room" if room == "Room A" else ""))
    print(f"  Room A named in {nA} of {n}")
