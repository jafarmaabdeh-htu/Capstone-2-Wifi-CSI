# Part B, group 4 adaptation note: "Exposing the CSI" S6, the office, structure only (2026-12-23, about 05:20)

**Exploratory.** Written before scoring. No statistic split by label has been looked at. What was looked at:
- the README;
- one file's variable list, shape and type, and its non-zero subcarriers in the first 200 packets.

How it will be scored for the walking cut is fixed in 4161167.

## The set

- **Source:** Zenodo 7751909, `S6.zip`, 11,095,088,264 bytes, md5 equal to Zenodo's (downloaded 2026-12-23,
  02:08-05:19). CC BY-SA 4.0. Cite: Cominelli, Gringoli, Restuccia, "Exposing the CSI: A Systematic Investigation of
  CSI-based Wi-Fi Sensing Capabilities and Limitations", IEEE PerCom 2023.
- **Place and hardware:**
  - scenario 6: person 1, an office at the University of Brescia, day 2;
  - three Asus RT-AX86U routers as receivers (AX-CSI), files a, b, c, four antennas each;
  - 802.11ax at 160 MHz (2,048 subcarriers, 1,990 non-zero);
  - **150 CSI a second, 12,000 per file, so 80 s per activity.**
  - The node positions are in the paper's map, which we do not have.
- **Twelve activities, one 80 s recording each per receiver:** A walk, B run, C jump, D sitting, E empty room,
  F standing, G wave hands, H clapping, I lay down, J wiping, K squat, L stretching. "Lay down" may be the movement or
  the posture; the README does not say.
- **Files:** MATLAB 5 (read with scipy), one variable `csi`, complex, (12,000, 2,048, 4). Nothing in them is run.

## Adaptation (fixed now)

- **Links:** each receiver's four antennas are four links, so 12 links. Our rules take the best of them.
- **Amplitude:** every 16th subcarrier (128 of 2,048), each packet divided by its mean per antenna.
- **Rate:** 150 a second thinned by keeping every 2nd packet, to 75 a second (the nearest to about 100 that keeping
  every k-th packet allows).
- **Windows: 10 s, non-overlapping, from 10 s, so 7 per activity per receiver.** The plan's 50 s windows would give
  one window per recording; 10 s is A2.5's proposed answer length.
- **Statistics:** fast (at 75 a second), plain slow, projection, and their J1b-z z.
- **Place:** one place (the office). T1 is the first 40 % of its empty windows, which is only a few windows; this is
  said with the results.
- **Labels:** "nobody" (E), "walking" (A), "sitting" (D), "standing" (F), "lying" (I, as labelled). The other seven
  activities are "other movement", not resting.

## Questions it scores

- **1:** empty against any activity, at T0 and T1.
- **3:** walking against everything else (as fixed in 4161167: 0.05, f 0.5, f 0.25). Also, labelled secondary,
  walking against the resting postures and empty only.
- **4:** sitting, standing and lying against empty: found, AUC.
- **Not scored here:**
  - 2: one room;
  - 5: one person;
  - C4: one occasion only;
  - Part D: too few empty windows.
