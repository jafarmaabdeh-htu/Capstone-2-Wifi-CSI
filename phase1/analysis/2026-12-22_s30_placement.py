"""S30 (exploratory; plan docs/results/2026-12-22_s30_plan.md): where should pink sit, and how high the antennas, for
all three rooms? The two-leg sketch of 2026-12-22_l_two_leg_model.py unchanged (its printing suppressed); the data check
of "yellow's short direct path makes Room A the weakest room" from the per-field cache.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s30_placement.py AMPCACHE
"""
import contextlib, importlib.util, io, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)
ON_DOOR = {"orange": (0.05, 4.05), "white": (0.05, 0.75), "yellow": (3.75, 0.75)}; OWNB = {"Room A": "yellow", "Room B": "white", "Room C": "orange"}
ROOMS = {"Room A": (3.8, 8.8, 0.0, 5.0), "Room B": (-4.7, 0.0, 0.0, 3.5), "Room C": (-4.7, 0.0, 3.5, 8.5)}      # x0, x1, y0, y1 (sketch)
SPOTS = {"20-21 December (hallway door, 1 m in)": (3.05, -1.0), "block D (under Room B's bed)": (-2.2, -0.3)}
RMS = float(np.sqrt(62.0 / 9))                                                                                  # S27's fit error per value


def grid(room):
    x0, x1, y0, y1 = ROOMS[room]; return [(x, y) for x in np.arange(x0 + 0.5, x1 - 0.49, 0.5) for y in np.arange(y0 + 0.5, y1 - 0.49, 0.5)]


def value(person, pink, board):
    b = ON_DOOR[board]; d = np.hypot(b[0] - pink[0], b[1] - pink[1]); rt = np.hypot(b[0] - person[0], b[1] - person[1]); rr = np.hypot(person[0] - pink[0], person[1] - pink[1])
    return 20 * np.log10(d / (rt * rr)) - L.loss(person, b) - L.loss(person, pink) + L.loss(b, pink)


def spot_table(pink):
    out = {}
    for room in ROOMS:
        x0, x1, y0, y1 = ROOMS[room]; mid = ((x0 + x1) / 2, (y0 + y1) / 2); G = grid(room)
        own_mid = value(mid, pink, OWNB[room]); best_mid = max(value(mid, pink, b) for b in ON_DOOR)
        own_avg = float(np.median([value(p, pink, OWNB[room]) for p in G])); best_avg = float(np.median([max(value(p, pink, b) for b in ON_DOOR) for p in G]))
        out[room] = (own_mid, best_mid, own_avg, best_avg)
    dist = {b: float(np.hypot(ON_DOOR[b][0] - pink[0], ON_DOOR[b][1] - pink[1])) for b in ON_DOOR}
    return out, min(v[3] for v in out.values()), dist


def show(name, pink, ref=None):
    t, worst, dist = spot_table(pink)
    rel = (lambda r, k: t[r][k] - ref[0][r][k]) if ref else (lambda r, k: t[r][k])
    print(f"  {name:42s} ({pink[0]:+.2f}, {pink[1]:+.2f}): " + "; ".join(f"{r[-1]} own {rel(r, 0):+.1f} / best {rel(r, 1):+.1f} (room-averaged own {rel(r, 2):+.1f}, best {rel(r, 3):+.1f})" for r in ROOMS)
          + f"; worst room's best (averaged) {worst - (ref[1] if ref else 0):+.1f}; direct paths " + ", ".join(f"{b} {d:.1f} m{' (<3 m)' if d < 3 else ''}" for b, d in dist.items()))
    return t, worst, dist


def heights():
    print("\n2. ANTENNA HEIGHT (relative to 1.0 m; bed 2.5-4 m from the door; pink at 0.75 m, assumed)")
    postures = {"standing (1.2 m, sideways)": (1.2, "h"), "sitting on the 0.7 m bed (1.1 m, forwards)": (1.1, "h"), "lying on the 0.7 m bed (chest 0.9 m, vertical)": (0.9, "v")}
    for name, (hp, mode) in postures.items():
        row = []
        for ha in (1.0, 1.5, 2.0):
            vals = []
            for d in (2.5, 3.0, 4.0):
                r_t = np.hypot(d, ha - hp); r_r = np.hypot(5.0, hp - 0.75); e_t = np.arctan2(abs(ha - hp), d); e_r = np.arctan2(abs(hp - 0.75), 5.0)
                f = (np.cos(e_t) + np.cos(e_r)) if mode == "h" else (np.sin(e_t) + np.sin(e_r))
                vals.append(20 * np.log10(max(f, 1e-4)) - 20 * np.log10(r_t))
            row.append(np.mean(vals))
        base = row[0]; print(f"  {name:48s}: 1.0 m 0.0 dB; 1.5 m {row[1] - base:+.1f} dB; 2.0 m {row[2] - base:+.1f} dB")
    print("  where on the hallway side (plan view, line from the antenna to each room's middle):")
    for room, board in OWNB.items():
        b = ON_DOOR[board]; x0, x1, y0, y1 = ROOMS[room]; mid = ((x0 + x1) / 2, (y0 + y1) / 2)
        wall_x = 0.05 if b[0] < 1 else 3.75; along = 1 if b[1] < 2 else -1
        for label, pos in (("in the door's plane", b), ("on the frame, at the door's edge", (wall_x, b[1] + along * 0.45)), ("on the wall, 0.3 m beside the door", (wall_x, b[1] + along * 0.75))):
            print(f"     {room} ({board}) {label:34s}: loss on the line to the room's middle {L.loss(mid, pos):.0f} dB")


def data_check(cache):
    import ampcache, json, corrections  # noqa: E401
    print("\n3b. DATA CHECK: each link's level against its own room's person-to-static ratio (four sessions)")
    STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]; TX = {"orange": 1, "white": 2, "yellow": 3}
    _s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
    lev = {b: [] for b in TX}; ratio = {(b, a): [] for b in TX for a in ("walking", "standing")}
    for st in STAMPS:
        c = ampcache.load(Path(cache), st); sp = HERE.parents[1] / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); rep = corrections.replaced(corrections.load(sp))
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None or g.get("t_stop") is None or g["id"] in rep: continue
            empty = g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")
            for b, tx in TX.items():
                if empty:
                    t, seq, rssi, amp = ampcache.window(c, tx, g["t_start"] + 30, g["t_stop"]); lev[b].append(float(np.median(rssi))) if len(rssi) else None
                elif g["kind"] == "teach" and g.get("place") == [r for r, o in OWNB.items() if o == b][0] and g.get("activity") in ("walking", "standing"):
                    t, seq, rssi, amp = ampcache.window(c, tx, g["t_start"] + 10, g["t_start"] + 60); o = np.argsort(np.asarray(seq), kind="stable"); t, seq, amp = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(amp, float)[o]
                    if len(t) < 200: continue
                    if g["activity"] == "walking": r = sns.fast_stat(amp, seq)
                    else: X = sns.blocks(t, amp, g["t_start"] + 10, g["t_start"] + 60); r = sns.lag1_mean(sns.highpass(X))
                    if np.isfinite(r) and r < 0.999: ratio[(b, g["activity"])].append(10 * np.log10(max(r / (1 - r), 1e-4)))
    for b in TX:
        print(f"  {b:6s} ({[r for r, o in OWNB.items() if o == b][0]}): level median {np.median(lev[b]):.0f} dBm ({len(lev[b])} nobody-home recordings); own-room walking m {np.median(ratio[(b, 'walking')]):+.1f} dB ({len(ratio[(b, 'walking')])}), standing m {np.median(ratio[(b, 'standing')]):+.1f} dB ({len(ratio[(b, 'standing')])})")


def main():
    print(f"S30 (exploratory; plan docs/results/2026-12-22_s30_plan.md). Model values in dB (the moving part relative to each link's direct path); typical model error per value about {RMS:.1f} dB (S27's fit)\n")
    print("1. PINK OVER THE ENTRANCE (relative to the spot of 20 and 21 December)")
    ref = spot_table(SPOTS["20-21 December (hallway door, 1 m in)"])
    print("  absolute at the 20-21 December spot: " + "; ".join(f"{r} own {ref[0][r][0]:+.1f} best {ref[0][r][1]:+.1f} (averaged own {ref[0][r][2]:+.1f}, best {ref[0][r][3]:+.1f})" for r in ROOMS))
    best = None; rows = []
    for x in np.arange(-4.5, 3.51, 0.5):
        for y in np.arange(-0.3, -3.31, -0.5):
            t, worst, dist = spot_table((x, y)); rows.append(((x, y), worst, min(dist.values())))
            if best is None or worst > best[1]: best = ((x, y), worst)
    for name, pink in SPOTS.items(): show(name, pink, ref)
    show("best for the worst room (room-averaged best link)", best[0], ref)
    far = [r for r in rows if r[2] >= 3.0]; bf = max(far, key=lambda r: r[1])
    show("best for the worst room, at least 3 m from every board", bf[0], ref)
    W = np.array([r[1] for r in rows]); print(f"  over the {len(rows)} spots the worst room's value spans {W.min() - ref[1]:+.1f} to {W.max() - ref[1]:+.1f} dB relative to 20-21 December")
    heights()
    if len(sys.argv) > 1: data_check(sys.argv[1])


if __name__ == "__main__":
    main()
