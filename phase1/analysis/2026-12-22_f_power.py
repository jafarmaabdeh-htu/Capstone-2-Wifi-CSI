"""How the marks behave (exploratory, a FORECAST): the chance that each pass mark of blocks C and F passes at the home rate
and at a clearly worse rate, so that a reader sees what a pass or a fail can and cannot say. Marks counted one at a time
(independent steps); home rates per field, Laplace (k+1)/(n+2), as in 2026-12-22_s12_power.py. A new place can only be
worse, so the home column is an upper bound for block F.

Home counts (per field, J1b-z unless named; s12_out from pf_j1.json of 2026-12-22_j1_cold_start.py): walking windows
called walking (present and best fast > 0.05) 36 of 39; the walker's room by the strongest board 29 of 32 (a walk counts
for a room mark only if it is also called walking: rate = walking x room); standing windows present 27 of 28, called
still 23 of 28; nobody-home windows not present 39 of 39 (V1 38 of 39); rule H 25 of 28 walks
(2026-12-22_h_labelfree_room.py). Clearly worse (chosen 2026-12-22 about 10:00): 0.70 for every
per-step rate; for the Empty tests a per-window false-alarm rate of 20 %.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_f_power.py
"""
from math import comb
import itertools
def ge(p, n, k): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
def lap(k, n): return (k + 1) / (n + 2)
def h_pass(p, per=4, need_total=12, need_each=2):
    pk = [comb(per, j) * p ** j * (1 - p) ** (per - j) for j in range(per + 1)]
    return sum(pk[a] * pk[b] * pk[c] * pk[d] for a, b, c, d in itertools.product(range(per + 1), repeat=4) if a + b + c + d >= need_total and min(a, b, c, d) >= need_each)
WORSE, FA_WORSE = 0.70, 0.20
pw, pr = lap(36, 39), lap(29, 32); prm = pw * pr; pp, ps = lap(27, 28), lap(23, 28); pe_j, pe_v = lap(39, 39), lap(38, 39); ph = lap(25, 28)
rows = [  # (block, mark, home rate, P at home, worse rate, P at worse)
    ("C", "walks called walking, at least 5 of 6", pw, ge(pw, 6, 5), WORSE, ge(WORSE, 6, 5)),
    ("C", "standing present, at least 5 of 6", pp, ge(pp, 6, 5), WORSE, ge(WORSE, 6, 5)),
    ("C", "standing called still, at least 4 of 6", ps, ge(ps, 6, 4), WORSE, ge(WORSE, 6, 4)),
    ("C", "Empty tests not present, 3 of 3 (J1b-z)", pe_j, pe_j ** 3, 1 - FA_WORSE, (1 - FA_WORSE) ** 3),
    ("C", "Empty tests not present, 3 of 3 (V1)", pe_v, pe_v ** 3, 1 - FA_WORSE, (1 - FA_WORSE) ** 3),
    ("C", "room, at least 5 of 6 walks (called walking and named right)", prm, ge(prm, 6, 5), WORSE, ge(WORSE, 6, 5)),
    ("F", "walks called walking, at least 14 of 16 (amended)", pw, ge(pw, 16, 14), WORSE, ge(WORSE, 16, 14)),
    ("F", "   the replaced mark, at least 15 of 16 (90 %)", pw, ge(pw, 16, 15), WORSE, ge(WORSE, 16, 15)),
    ("F", "room, at least 9 of 12 walks (called walking and named right)", prm, ge(prm, 12, 9), WORSE, ge(WORSE, 12, 9)),
    ("F", "both Empty tests not present (J1b-z)", pe_j, pe_j ** 2, 1 - FA_WORSE, (1 - FA_WORSE) ** 2),
    ("F", "both Empty tests not present (V1)", pe_v, pe_v ** 2, 1 - FA_WORSE, (1 - FA_WORSE) ** 2),
    ("F", "rule H, at least 12 of 16 and 2 of 4 in every place", ph, h_pass(ph), WORSE, h_pass(WORSE))]
print("| Block | Mark | Home rate | Passes at the home rate | Clearly worse rate | Passes at the worse rate |")
print("|---|---|---|---|---|---|")
for b, m, r1, p1, r2, p2 in rows: print(f"| {b} | {m} | {r1:.2f} | {100 * p1:.0f} % | {r2:.2f} | {100 * p2:.0f} % |")
print()
print("checks of the amendment's numbers (exact binomial):")
for p in (0.90, pw):
    print(f"  p = {p:.3f}: at least 15 of 16 {100 * ge(p, 16, 15):.1f} %; at least 14 of 16 {100 * ge(p, 16, 14):.1f} %; at least 13 of 16 {100 * ge(p, 16, 13):.1f} %")
print(f"  p = 0.70: at least 15 of 16 {100 * ge(0.7, 16, 15):.1f} %; at least 14 of 16 {100 * ge(0.7, 16, 14):.1f} %; at least 13 of 16 {100 * ge(0.7, 16, 13):.1f} %")
