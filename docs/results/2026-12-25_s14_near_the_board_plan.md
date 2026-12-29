# S14 (why the distance measure stops growing near the board) and S15 (the whole chain with two distance classes): plan fixed before their numbers (2026-12-25, about 01:17)

**Status:** exploratory and POST HOC. Existing data only. Script:
`phase1/analysis/2026-12-25_s14_s15.py 14|15`, outputs beside it.

**Data available per packet** (firmware 0.4.0, format 4): RSSI (integer dBm), noise floor, flags and the raw CSI
(int8 I/Q per subcarrier, after the receiver's gain control). The gain itself is not logged.

## S14. Near the board

**The fact:** from mark 2 to mark 1 the fast level grows by only 0.6-2.1 dB of m, against a two-leg forecast of 10-15 dB
(S9.0).

**The hypothesis M2 (the coordinator's):**
- Near the board, the echo's extra path is short, so the echo moves all subcarriers together.
- The per-field scaling divides that common change out.
- So the lost information should sit in the per-packet level itself.

**0. The shape first.** Per step, the scaled series' lag-k autocorrelation for k = 1, 2 and 3 (200-packet windows,
step 50, built like the fast statistic, median over 10-55 s), and the ratios rho2/rho1 and rho3/rho1 per mark. If the
correlation falls much faster at mark 1 than at mark 3, a ceiling of the movement's own correlation explains the fact,
and M2 is not needed.

**(a) The level series** of the own board, on DM's moving 10-55 s (the Empty tests from 60 s and the far marks as the
null). Three series:
- the per-packet RSSI;
- each field's raw level (10 log10 of the mean |H|^2 over its good subcarriers, unscaled), and their mean;
- the **rebuilt fine level:** raw level + c(RSSI), where c(R) is, per recording and link, the median of (RSSI - raw
  level) over its packets with that RSSI value. It agrees with the RSSI on average and is finer within each 1 dB step.

**Per series and step:**
- inside 200-packet windows: the SD in dB, and the lag-1 autocorrelation built like the fast statistic (mean and trend
  removed, consecutive packets only);
- the median over the step's windows;
- shown per room, mark and round.

**M2's prediction:** the level's fluctuation clearly larger at mark 1 than at mark 2 (about 10 dB in power), and at mark
2 than at mark 3, while the fast level is nearly equal at marks 1 and 2. If the common part does not rise at mark 1, M2
is wrong.

**The door caveat:** side steps 0.5 m from an unlatched door may shake the door and its antenna. To separate the two:
- the other two boards' level fluctuation (lag-1 of their RSSI) in the same steps;
- the frequency of the largest peak in the own board's fine-level spectrum (10-55 s), against the walking cadence.

**(b) The estimators,** fixed now:
- **L1:** the lag-1 autocorrelation of the own board's per-packet RSSI (200-packet windows, step 50, median over 10-55
  s).
- **L2:** the same on the rebuilt fine level.
- **One combined rule only:** "very close" if L is above a cut, otherwise the fast level decides close against far.
  - L's cut is the midpoint of the mark-1 and mark-2 means of L.
  - The fast level's cut is the midpoint of the mark-2 and mark-3 means.
  - Cuts always come from rounds or rooms that are not scored.

**(c) The fair tests,** each beside the number it has to beat:
- three classes, leave one round out (21/30: A 12/12, C 7/12, B 2/6);
- very close against close in spreads (gap of means / pooled within-mark SD; A 6.4, B 0.5, C 0.5);
- across rooms (19/30);
- one cut for the house, leave one round out (21/30);
- across nights with 21 December's circles, both ways (14/30, 6/9). 21 December's L comes from its circle steps, as
  plan T's --before selects them.
- Orange's door: Room C's L deviation from its mark's mean against orange's RSSI (the fast level gave -0.69).

**(d) Public data:** CSI-Bench's files carry amplitudes only (no RSSI or gain), so no public check is possible. This is
said.

**"Helps", fixed now:** three classes at least 24/30 with no room worse than now, AND very close against close at least 2
spreads apart in at least two rooms. Anything less is "does not help".
- If the RSSI is too coarse or too jittery, that is reported with the resolution it would need. For example, the fine
  level's step-to-step SD against the 1 dB RSSI step.

## S15. The whole chain with two distance classes

S8a's flow unchanged (presence by V1 at L from main step 2, activity, strongest-board room, carried still minutes), with
the distance output near / far (mark 3 = far):
- **(i)** the per-room cut, leaving one round out (the midpoint of the other rounds' mark-2 and mark-3 means of the named
  room);
- **(ii)** one house-wide cut, leaving one round out.

**Reported** at L = 10, 30 and 60 s, per group as in S8a:
- the full answer right;
- the first failing stage of each wrong answer;
- the per-step most frequent answer.

**Beside it,** S8a's three-class 15/24.
