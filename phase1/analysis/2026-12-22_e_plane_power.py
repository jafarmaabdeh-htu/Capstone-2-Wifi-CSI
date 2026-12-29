"""Power forecast for block E's plane-share reading (amendment of 2026-12-22 about 22:35, before any block E recording):
how much the slow plane share (score_next_session.plane_share_window, frozen) varies over our own ONE-walker recordings,
per room and link, on 50 s windows, and from that the drop that "E2 against E1" (six 50 s windows each, one recording
each, AUC of -plane at least 0.70) can show.

Windows: every walking step in a room (not replaced) of 2026-12-20 01:39, 02:07 and 2026-12-21, non-overlapping 50 s
windows from 10 s after the step's start. Spread split into within a recording (windows around their step's mean) and
between recordings (the step means). Simulation: E1 = mu + offset1 + window noise, E2 = mu - drop + offset2 + window
noise, offsets N(0, between), window noise N(0, within), 6 windows each, 20,000 draws per drop.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_e_plane_power.py
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections, rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
NAME = {1: "orange", 2: "white", 3: "yellow"}; ROOMS = ("Room A", "Room B", "Room C")
STAMPS = ("2026-12-20_013941", "2026-12-20_020702", "2026-12-21_223210"); WIN, FROM = 50.0, 10.0
DROPS = np.round(np.arange(0.0, 0.401, 0.01), 2); NDRAW = 20000; NWIN = 6; E_AUC = 0.70   # block E's registered pass mark (345f5fa)


def walks(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr)
    relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
        if g["kind"] == "teach" and relab.get(g["id"], g.get("activity")) == "walking" and g.get("place") in ROOMS:
            out.append((g["id"], g["place"], g["t_start"], g["t_stop"]))
    return side, out


def main():
    vals = {}                      # (room, tx) -> {(st, id): [values]}
    for st in STAMPS:
        side, W = walks(st); jobs = []
        for sid, room, t0, t1 in W:
            a = t0 + FROM
            while a + WIN <= t1 + 1e-6: jobs.append(((sid, room, round(a - t0)), a, a + WIN)); a += WIN
        D = rawwin.load(ROOT / "phase1/data" / side["raw_file"], jobs)
        for (sid, room, off), a, b in jobs:
            for tx, (t, seq, csi) in D.get((sid, room, off), {}).items():
                if len(t) < sns.FAST_PKTS: continue
                v = sns.plane_share_window(t, csi, a, b, tx); vals.setdefault((room, tx), {}).setdefault((st, sid), []).append(v)
    print("Slow plane share (frozen) on our one-walker recordings, 50 s windows from 10 s; per room and link:")
    print(f"  {'room':7s} {'link':7s} {'recordings':>10s} {'windows':>8s}  median  [lowest, highest]   within-recording SD  between-recording SD")
    P = {}
    for room in ROOMS:
        for tx in (1, 2, 3):
            d = vals.get((room, tx), {}); allv = np.array([x for v in d.values() for x in v], float)
            means = np.array([np.mean(v) for v in d.values()]); res = np.concatenate([np.array(v) - np.mean(v) for v in d.values() if len(v) >= 2]) if d else np.array([])
            nwr = sum(len(v) - 1 for v in d.values() if len(v) >= 2); sw = float(np.sqrt(np.sum(res ** 2) / max(nwr, 1)))
            nper = np.mean([len(v) for v in d.values()]); sb2 = max(float(np.var(means, ddof=1)) - sw ** 2 / nper, 0.0) if len(means) > 1 else np.nan; sb = float(np.sqrt(sb2))
            P[(room, tx)] = (float(np.median(allv)), sw, sb)
            print(f"  {room:7s} {NAME[tx]:7s} {len(d):>10d} {len(allv):>8d}  {np.median(allv):.3f}  [{allv.min():.3f}, {allv.max():.3f}]   {sw:.3f}               {sb:.3f}")
    print(f"\nPower of 'E2 below E1' (AUC of -plane over {NWIN} x {NWIN} windows at least 0.70), drop in plane-share units, one recording per condition:")
    rng = np.random.default_rng(5)
    for room in ROOMS:
        for tx in (1, 2, 3):
            mu, sw, sb = P[(room, tx)]; pw = []
            o1 = rng.normal(0, sb, NDRAW); o2 = rng.normal(0, sb, NDRAW); e1 = rng.normal(0, sw, (NDRAW, NWIN)); e2 = rng.normal(0, sw, (NDRAW, NWIN))
            for dr in DROPS:
                x1 = o1[:, None] + e1; x2 = o2[:, None] + e2 - dr
                auc = ((x1[:, :, None] > x2[:, None, :]).mean((1, 2)))          # P(E1 window > E2 window) = AUC of -E2 against -E1
                pw.append(float(np.mean(auc >= E_AUC - 1e-12)))
            pw = np.array(pw); d50 = DROPS[np.argmax(pw >= 0.5)] if (pw >= 0.5).any() else np.nan; d80 = DROPS[np.argmax(pw >= 0.8)] if (pw >= 0.8).any() else np.nan
            print(f"  {room} {NAME[tx]:7s}: pass chance with no drop {pw[0]:.2f}; drop for a 50 % chance {d50:.2f}, for 80 % {d80:.2f}; "
                  f"chance at a drop of 0.05 / 0.10 / 0.15: {pw[5]:.2f} / {pw[10]:.2f} / {pw[15]:.2f}")
    print("  (the pass mark AUC 0.70 equals the registered E_AUC; S33's WiCount drop from one mover to two: 0.09 at packet rate, 0.15 slow, 10 s medians)")


if __name__ == "__main__":
    main()
