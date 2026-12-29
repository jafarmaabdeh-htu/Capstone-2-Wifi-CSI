"""L (exploratory, physics sketch): why does movement in Room A lift all three links alike?
Two-leg scattering model: the moving part of link k relative to its own direct path scales like
   (d_k / (r_Tk * r_R))^2 * wall factors,
with d_k board k to pink, r_Tk board k to the person, r_R the person to pink (shared by all links), and each crossing of a
wall or door on a leg costing a fixed loss (15 cm concrete 10 dB, wooden door 3 dB, both FIXED from typical 2.4 GHz values;
a wall on the direct path counts the other way, since the measurement is relative to the direct path).
Positions are NOT recorded: they come from the user's sketch (not to scale), +-1 m, and pink's east-west position in the
Entrance is unknown, so it is scanned. The only number chosen by comparison with the data is pink's x.
Measured profiles: walking, m = lag1/(1 - lag1) of the fast statistic's median per link (tonight's walks)."""
import numpy as np
LOSS = {"wall": 10.0, "door": 3.0}
# walls as segments (x1, y1, x2, y2, kind); origin at the hallway's south-west corner, x east, y north
W = []
def wall(x1, y1, x2, y2, doors=()):
    """A straight wall with door gaps given as (start, end) along it (fraction-free, in metres along x or y)."""
    horiz = y1 == y2; a, b = (x1, x2) if horiz else (y1, y2); cuts = sorted(doors); pos = a
    for s, e in cuts:
        W.append(((pos, y1, s, y2) if horiz else (x1, pos, x2, s)) + ("wall",)); W.append(((s, y1, e, y2) if horiz else (x1, s, x2, e)) + ("door",)); pos = e
    W.append(((pos, y1, b, y2) if horiz else (x1, pos, x2, b)) + ("wall",))
wall(0, 0, 0, 4.7, doors=[(0.3, 1.2), (3.6, 4.5)])      # hallway west wall: Room B's and Room C's doors
wall(3.8, 0, 3.8, 5.0, doors=[(0.3, 1.2)])             # hallway east wall: Room A's door
wall(0, 0, 3.8, 0, doors=[(2.6, 3.5)])                 # hallway south wall: the Entrance door
wall(0, 4.7, 3.8, 4.7)                                 # hallway north wall
wall(-4.7, 3.5, 0, 3.5)                                # between Room B and Room C
wall(-4.7, 0, 0, 0)                                    # Room B's south wall (Entrance below)
wall(3.8, 0, 8.8, 0)                                   # Room A's south wall
BOARDS = {"orange": (0.3, 4.0), "white": (0.3, 0.75), "yellow": (3.5, 0.75)}
PEOPLE = {"Room A": (6.3, 2.5), "Room B": (-2.35, 1.75), "Room C": (-2.35, 6.0), "Hallway": (1.9, 2.35)}
MEAS = {"Room A": (0.081, 0.094, 0.105), "Room B": (0.138, 0.404, 0.011), "Room C": (0.235, 0.0, 0.0)}   # walking, m per link
def cross(p, q, s):
    (x1, y1), (x2, y2) = p, q; x3, y3, x4, y4 = s[:4]
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-12: return False
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den; u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den
    return 0 < t < 1 and 0 <= u <= 1
def loss(p, q):
    return sum(LOSS[s[4]] for s in W if cross(p, q, s))
def profile(person, pink):
    out = []
    for name, b in BOARDS.items():
        d = np.hypot(b[0] - pink[0], b[1] - pink[1]); rt = np.hypot(b[0] - person[0], b[1] - person[1]); rr = np.hypot(person[0] - pink[0], person[1] - pink[1])
        dB = 20 * np.log10(d / (rt * rr)) - loss(person, b) - loss(person, pink) + loss(b, pink)
        out.append(dB)
    return np.array(out)
print("predicted moving power per link (dB, relative; orange / white / yellow), person in the middle of each space")
best = None
for xp in (-3.5, -2.0, -0.5, 1.0, 2.5, 3.3):
    pink = (xp, -1.0); line = []; err = 0
    for room, person in PEOPLE.items():
        pr = profile(person, pink); rel = pr - pr.max(); line.append(f"{room}: " + "/".join(f"{v:+.0f}" for v in rel))
        if room in MEAS:
            m = 10 * np.log10(np.maximum(MEAS[room], 1e-3)); m = m - m.max()
            err += np.sum((np.clip(rel, -20, 0) - np.clip(m, -20, 0)) ** 2)
    print(f"  pink at x = {xp:+.1f} m: " + "; ".join(line) + f"  | squared error against the walks (dB^2, floor -20) {err:.0f}")
    if best is None or err < best[0]: best = (err, xp)
print("measured walking (m, dB relative to the highest link): " + "; ".join(f"{r}: " + "/".join(f"{v:+.0f}" for v in (10 * np.log10(np.maximum(np.array(m), 1e-3)) - 10 * np.log10(max(m)))) for r, m in MEAS.items()))
print(f"closest pink position along the Entrance (the one number chosen): x = {best[1]:+.1f} m")
print("\nprediction for the placement test, pink at the Entrance's west end (x = -4.0 m):")
for room, person in PEOPLE.items():
    pr = profile(person, (-4.0, -1.0)); print(f"  {room}: " + "/".join(f"{v:+.0f}" for v in pr - pr.max()) + "  (orange / white / yellow, dB below the strongest)")
