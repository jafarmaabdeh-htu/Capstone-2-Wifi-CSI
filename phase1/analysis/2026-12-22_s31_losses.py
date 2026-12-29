"""S31 (exploratory; plan docs/results/2026-12-22_s31_plan.md): the wall and the door from our own recordings, and how
S30's advice depends on them. The two-leg sketch's geometry and crossing test from 2026-12-22_l_two_leg_model.py
(printing suppressed); levels from the per-field cache (nobody-home recordings, four sessions) and Phase 0's documented
link checks.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s31_losses.py AMPCACHE
"""
import contextlib, importlib.util, io, json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)
import ampcache, corrections  # noqa: E402
ON_DOOR = {"orange": (0.05, 4.05), "white": (0.05, 0.75), "yellow": (3.75, 0.75)}; TX = {"orange": 1, "white": 2, "yellow": 3}
PINK = (3.05, -1.0); D_SPOT = (-2.2, -0.3); BACK = (0.0, -3.3)
PHASE0 = [-45.1, -44.4, -47.7, -45.8]; PHASE0_D = float(np.hypot(2.0, 2.0)); P0_UNC = 4.0
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]


def crossings(p, q):
    n = {"wall": 0, "door": 0}
    for s in L.W:
        if L.cross(p, q, s): n[s[4]] += 1
    return n


def loss(n, wall, door): return n["wall"] * wall + n["door"] * door


def main():
    assert os.environ.get("CSI_PERFIELD") == "1"; cache = Path(sys.argv[1])
    p0 = float(np.median(PHASE0)) + 20 * np.log10(PHASE0_D)
    print(f"S31 (exploratory; plan docs/results/2026-12-22_s31_plan.md)\n\nREFERENCE: Phase 0, 2.0 x 2.0 m room, opposite corners ({PHASE0_D:.1f} m), line of sight: median {np.median(PHASE0):.1f} dBm "
          f"-> level at 1 m P0 = {p0:.1f} dBm (+-{P0_UNC:.0f} dB)\n")
    lev = {b: {} for b in TX}
    for st in STAMPS:
        c = ampcache.load(cache, st); sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); rep = corrections.replaced(corrections.load(sp))
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None or g.get("t_stop") is None or g["id"] in rep: continue
            if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                for b, tx in TX.items():
                    t, seq, rssi, amp = ampcache.window(c, tx, g["t_start"] + 30, g["t_stop"])
                    if len(rssi): lev[b].setdefault(st, []).append(float(np.median(rssi)))
    print("20 AND 21 DECEMBER: each link's level per session (median of its nobody-home recordings), the model's line, the implied loss")
    implied = {}
    for b, pos in ON_DOOR.items():
        d = float(np.hypot(pos[0] - PINK[0], pos[1] - PINK[1])); n = crossings(pos, PINK); per = {st[:16]: float(np.median(v)) for st, v in lev[b].items()}
        m = float(np.median([x for v in lev[b].values() for x in v])); imp = p0 - 20 * np.log10(d) - m; implied[b] = (imp, n, d)
        pred = p0 - 20 * np.log10(d) - loss(n, 10, 3)
        print(f"  {b:6s}: {d:.1f} m, crosses {n['wall']} wall(s) and {n['door']} door(s); per session " + ", ".join(f"{k} {v:.0f}" for k, v in per.items())
              + f" dBm; overall {m:.0f} dBm; predicted with 10/3 dB {pred:.0f} dBm; implied loss {imp:.1f} dB (+-{P0_UNC:.0f})")
    walls = [imp for imp, n, d in implied.values() if n["wall"] == 1 and n["door"] == 0]; doors = [imp for imp, n, d in implied.values() if n["door"] >= 1 and n["wall"] == 0]
    print(f"\n(a) links crossing exactly one wall: implied {', '.join(f'{w:.1f}' for w in walls) or 'none'} dB; links crossing only a door: {', '.join(f'{x:.1f}' for x in doors) or 'none'}")
    if walls: print(f"    wall estimate {np.mean(walls):.1f} dB, range {min(walls) - P0_UNC:.1f} to {max(walls) + P0_UNC:.1f} dB (the reference's +-{P0_UNC:.0f} dB and the links' spread)")
    print("\n(b) S30 point 6: the own room's extra loss of a mount against 'in the door's plane' (plan view, line to the room's middle)")
    rooms = {"Room A": ("yellow", (6.3, 2.5)), "Room B": ("white", (-2.35, 1.75)), "Room C": ("orange", (-2.35, 6.0))}
    mounts = {}
    for room, (b, mid) in rooms.items():
        pos = ON_DOOR[b]; wall_x = 0.05 if pos[0] < 1 else 3.75; along = 1 if pos[1] < 2 else -1
        mounts[room] = {"door plane": crossings(mid, pos), "frame edge": crossings(mid, (wall_x, pos[1] + along * 0.45)), "wall beside": crossings(mid, (wall_x, pos[1] + along * 0.75))}
        print(f"  {room}: crossings door plane {mounts[room]['door plane']}, frame edge {mounts[room]['frame edge']}, wall beside {mounts[room]['wall beside']}")
    print("  extra loss (dB) per room A / B / C, frame edge | wall beside:")
    flips = []
    for wall in (5, 8, 10, 15):
        row = []
        for door in (2, 3, 5):
            fe = [loss(mounts[r]["frame edge"], wall, door) - loss(mounts[r]["door plane"], wall, door) for r in rooms]; wb = [loss(mounts[r]["wall beside"], wall, door) - loss(mounts[r]["door plane"], wall, door) for r in rooms]
            row.append(f"door {door}: " + "/".join(f"{x:+.0f}" for x in fe) + " | " + "/".join(f"{x:+.0f}" for x in wb))
            if max(fe + wb) <= 0: flips.append((wall, door, "flips"))
            elif max(fe) <= 3: flips.append((wall, door, "frame edge within 3 dB"))
        print(f"   wall {wall:2d}: " + ";  ".join(row))
    print("  where the advice flips or becomes small: " + (", ".join(f"wall {w}/door {d}: {k}" for w, d, k in flips) or "nowhere in this range"))
    print("\n(c) yellow's and orange's levels at block D's spot and 3 m straight back (from their measured 20-21 December levels)")
    for name, spot in (("block D", D_SPOT), ("3 m back", BACK)):
        for b in ("yellow", "orange"):
            pos = ON_DOOR[b]; m = float(np.median([x for v in lev[b].values() for x in v])); d0, d1 = np.hypot(pos[0] - PINK[0], pos[1] - PINK[1]), np.hypot(pos[0] - spot[0], pos[1] - spot[1])
            n0, n1 = crossings(pos, PINK), crossings(pos, spot); cells = []
            for wall in (5, 8, 10, 15):
                for door in (2, 3, 5):
                    v = m - 20 * np.log10(d1 / d0) - (loss(n1, wall, door) - loss(n0, wall, door)); cells.append((wall, door, v))
            print(f"  {name:8s} {b:6s} (crossings now {n0}, there {n1}): " + "; ".join(f"w{w}/d{dd} {v:.0f}{'*' if v < -69 else ''}" for w, dd, v in cells) + "  (* below -69 dBm)")


if __name__ == "__main__":
    main()
