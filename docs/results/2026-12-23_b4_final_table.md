# B4 version 2.1: the five questions, for this house and for a building never seen (2026-12-23; version 2 about 05:24, version 2.1 about 10:03)

**Exploratory.** Everything here comes from re-analysis of our four sessions and from public recordings. Nothing
registered changes. Version 1 (887f3f1) and its updates 1.1-1.4 are in git. Version 2 adds:
- WiMANS's three rooms;
- CSI-Bench's two homes of sleepers;
- the office set;
- the set-up routine (Part C with C6-C8) and the unlabelled line (Part D).

Version 2.1 adds:
- CSI-Bench's room homes E01, E04, E07 and E08;
- C9, a short walk per room at set-up;
- the ESP32-C3 home week, which has no labels;
- question 1's places counted again: 12 of 20 now, where version 2 said 12 of 18.

**Sources (each committed before or with its scoring):**
- A1 9f454b8; A2 b2bd317; B group 1 3278e42, group 2 4a0249d;
- WiMANS e12aacf and 77d4021; CSI-Bench da31b79, 8530fab and a2b3673; the office 4d53f12;
- B5 7fbedf1 and 0aff7cb; B6 9c97200; the ESP32-S2 lab 403f638;
- C 764cf85, 9ed46bc, f68f999, b634850, ee5bb41, 0722bce; D b24331b.
- **Version 2.1:**
  - question 2 on CSI-Bench: 5344151, 8195f55, b5113e8, 83051dd, 51e75fb;
  - C9: a4d02b8;
  - E07 and E08: 987a71b, e44bc93, bde2cc2;
  - the slow-statistic reading: 9f3e537, 6e95988, c4287ee, bde2cc2;
  - the home week: 26904f0, d10b2e4.

## The places

| Place | Hardware | Links and geometry | Rate |
|---|---|---|---|
| **Our house** | ESP32 | 3 links at doors, through doors, 1.9-5.9 m | 100/s |
| 3DO (3 days) | ESP32-S3 | 1 link, through a plasterboard wall, person on the link line | 100/s |
| TU Wien (LOS, NLOS) | ESP32 | 1 link; one room, or five rooms through walls | 100/s, 4 s images |
| Wallhack (LOS, NLOS) | ESP32-S3 | 1 link, 18 m; line of sight, or through five brick-walled rooms | 100/s |
| WiCount | ESP32-S3 | 1 link, 1.25 m | 87/s |
| Intel | Intel | 1 link at a computer | 60/s |
| Brescia (20/40/80 MHz) | Broadcom 802.11ax | 1 link inside an office; people at desks | 31/s |
| WiMANS (3 rooms, 2.4 and 5 GHz) | Intel 5300 | 1 link, 3x3 antennas, inside each room | thinned to 100/s; 3 s samples |
| CSI-Bench homes E09, E10 | smart speakers, mesh routers (5 GHz) | 4-6 device links to the home router; a person asleep | 30/s; 10 s samples |
| CSI-Bench room homes E01, E04 | smart speakers (2.4 and 5 GHz) | 3 device links per sample, one per labelled room; where they sit is not stated | 100/s; 5 s samples |
| CSI-Bench room homes E07, E08 | smart speakers (5 GHz) | the same | **30/s**; 5 s samples: the slow statistic only |
| The office ("Exposing the CSI" S6) | three Wi-Fi 6 routers (160 MHz) | 12 links inside the office | thinned to 75/s; 80 s per activity |
| ESP32-S2 lab (3 weeks) | ESP32-S2 sniffing an access point | 1 passive link | 0.8-3/s, uneven |
| ESP32-C3 home week (not scored) | 9-node ESP32-C3 mesh | 72 links; **no labels in the archive** | bursts of about 8 packets, 0.5-0.8 s apart |

## How a new place is set up (each step's value is measured below)

| Set-up | What the new place gives |
|---|---|
| T0 | nothing; our house's numbers |
| T1 | a short empty recording (here: the first 40 % of its empty data) |
| T1 + a walk | T1 plus one short unlabelled walk (C2, C7, C8) |
| T3 | nothing; a model learned on all OTHER places |

## 1. Can it tell if the place is empty?

| Place | T0: balanced accuracy; false alarms | T1 | Note |
|---|---|---|---|
| **Our house** | **0.90; 0 of 24** (every 10 s: 0 of 144) | 0.83 | a still sitter or lyer is not found (0 of 12 each) |
| 3DO | 0.83-0.95; 3-10 of 30 | **1.00** | |
| TU Wien LOS / NLOS | 0.89 / 0.94; 17 of 75, 8 of 70 | **1.00 / 1.00** | |
| Wallhack LOS / NLOS | 0.50 / 0.53; nearly every empty window | **1.00 / 1.00** | |
| Brescia 20 / 40 / 80 MHz | 0.95 / 0.82 / 0.90 | **1.00** / 0.50 / 0.92 | 40 MHz: a busy empty recording made the line blind |
| WiMANS three rooms, 5 GHz | 0.96-1.00 | **0.96-0.99** | |
| WiMANS three rooms, 2.4 GHz | 0.50-0.51: nobody seen | 0.50 | packet noise about 10 times our boards' |
| Intel | 0.59 | 0.53 | a still person at a computer |
| CSI-Bench E09, a sleeper, 12 links | 0.65-0.91 | 0.50-0.94 | separable on most links (AUC 0.92-0.99 in two deployments); the lines place themselves poorly |
| CSI-Bench E10, a sleeper near the fridge, 6 links | 0.44-0.69 | 0.50-0.67 | the sleeper is hard to see from there (AUC 0.34-0.78) |
| CSI-Bench E07, walkers, 3 links (30/s, slow statistic only) | 0.71; 1 of 36 | 0.50 | separable (AUC 0.91); the line sits far too high |
| CSI-Bench E08, walkers, 3 links (30/s, slow statistic only) | **0.87**; 4 of 36 | 0.51 | separable (AUC 0.95); the line sits far too high |
| The office | 0.58 (5 of 6 empty windows fire) | 0.63 | its empty recording was short and not quiet |
| CSI-Bench homes with a pet, a robot vacuum or a fan and no person (R3) | the no-setup rule fires on 100 % of samples, the walking rule too | — (no empty class) | our rules see movement, not people: "empty?" means "nothing moving?" |

**This house:**
- Yes for a moving or standing person, with no false alarm in 20 minutes.
- No for a still sitter or lyer.

**A new building:**
- With nothing (T0): false alarms in 10-100 % of empty time (CSI-Bench's E07 and E08: 1 and 4 of 36).
- **With a quiet empty recording of a few minutes (T1): 0.92 or more in 12 of 20 public places.**
  - Version 2 said 12 of 18. E07 and E08 are now in, and both fail.
  - The CSI-Bench sleepers are counted per link: 1 of their 18 links reaches 0.92. With every link counted, it is
    13 of 38.
- **Where it fails, and why:**

| Place | T1 | Why |
|---|---|---|
| Brescia 40 MHz | 0.50 | its empty recording was busy: the line sits above everyone, though two groups exist (Part D) |
| WiMANS 2.4 GHz, three rooms | 0.50 each | packet noise about 10 times our boards': nobody is seen |
| Intel | 0.53 | a still person at a computer barely changes the signal |
| The office | 0.63 | its empty recording was short and not quiet |
| CSI-Bench E07 | 0.50 | walkers separate (AUC 0.91), but the empty samples vary widely and the line sits far too high |
| CSI-Bench E08 | 0.51 | the same (AUC 0.95) |
| CSI-Bench E09 sleepers, 11 of 12 links | 0.50-0.91 | separable on most links (AUC 0.92-0.99 in two deployments); the line sits too high for a still sleeper |
| CSI-Bench E10 sleepers, all 6 links | 0.50-0.67 | the sleeper is hard to see from near the fridge (AUC 0.34-0.78) |

- **In four places the separation is there but the five-spread line sits far too high:** Brescia 40 MHz, E09's
  sleepers, and E07's and E08's walkers. That is a failure of the line, not of the signal.
- On our own boards one empty recording holds for a day or two (C6: 0-2 of 12 false alarms up to 45 h later).
- No better line from the empty recording was found:
  - other spreads or its quietest half: C1;
  - its maximum: B6;
  - the place's own unlabelled hours: Part D. It helps where two groups exist (Brescia 40 MHz 0.50 → 0.80) but adds
    false alarms elsewhere;
  - watch time, the median of N consecutive windows: Part E. A line on N-window medians needs an empty recording N
    times longer. Where it could be tried, it gave no reliable gain: the one repair, Brescia 40 MHz, came from a chance
    collapse of the spread, and 3DO gained a false alarm.

**What limits it: the method's line, and the empty recording's quality; not line of sight or the chip.** Line of sight
against walls, ESP32 against Broadcom or Intel: no difference with a good T1.

## 2. Can it tell which room has the person?

| Place | Walking | Standing | Sitting | Lying |
|---|---|---|---|---|
| **Our house** | **0.73** (A 1.00, B 0.75, C 0.94; the Hallway has no board) | 0.77, or **0.83** with each board against its own empty level (A2.2, proposal) | 0.33 (0.75 if found present) | 0.25 |
| **CSI-Bench home E01** (3 rooms, one device link per room; installer-style assignment from 40 % of samples; **where the devices sit is not stated: "positioned freely by users"**) | **our untrained rule 0.84-0.85** (chance 0.33); rule H 0.79-0.84; a model trained there 0.89-0.96 (ceiling); both rooms of two walkers 0.70-0.98 **when told there are two**; deciding one or two rooms by itself: both right 0.37-0.74 with 39-42 % false second rooms | — | — | — |
| **CSI-Bench home E04** (a small one-bedroom apartment; same rules and cut) | **our rule 0.46-0.58**; rule H 0.55-0.62; trained there 0.94-0.96 (ceiling); one or two rooms by itself: false second rooms 0.56-0.80 | — | — | — |
| A short walk per room at set-up (C9, nearest centre) | small flat 0.46-0.58 → 0.74-0.82; large house about the same (2.4 GHz) or worse (5 GHz); **our house across sessions 0.64-0.79, below our rule's 0.88**; it can name the Hallway (77-98 %) at a cost to rooms | — | — | — |
| **CSI-Bench homes E07, E08** (a two-bedroom flat; a two-floor house; **they record 30 a second, so our registered rule cannot be computed**) | **a slow-statistic reading (not the registered rule; a slow-statistic reading fixed on 23 December before scoring): one walker's room E07 0.85, E08 0.70** (rule H on it 0.80 and 0.73); both rooms of two walkers when told there are two, E08 0.52-0.71. **These are floors, not estimates:** where both could be scored, the slow reading was clearly worse than our rule (our house 0.69 against 0.87; E01 0.33-0.36 against 0.84-0.85; E04 0.26-0.59 against 0.46-0.58). Trained in each home on the slow statistics: 0.95 and 0.84 | — | — | — |

- Every sample in CSI-Bench's room set holds three device links side by side. Our strongest-link rule and rule H
  apply, with the device-to-room assignment set from the first 40 % of one-person samples. That is the counterpart of
  noting which board sits at which room's door.
- A model trained in each home is reported as an upper bound only. All of this was fixed before scoring.
- Our page's live blind tests: 9 of 9 rooms and 3 of 3 Hallway, but 4 of 4 Empty tests named a room.

**What limits it: boards and layout.** It needs one board per room, the Hallway included. With that, the rule carries to
a home it has never seen (CSI-Bench E01, walking only). That shows our RULE with one link per room, not our LAYOUT
(boards outside the rooms at closed doors): the paper does not say where its devices sit. In a small apartment
(E04) the same rule drops to 0.46-0.58, while a model trained in the home stays at 0.94-0.96. In two more homes
(E07, E08) the devices record only 30 a second. Our rule cannot be computed there, and a slower statistic still names
the room at 0.70-0.85, as a floor. The room rule needs a fast enough link: about 50 packets a second or more.

## 3. Can it tell walking?

| Place | Ours (0.05) | A cut from one short walk at set-up: halfway / a quarter of the way | The place's own best (hindsight) |
|---|---|---|---|
| **Our house** (across sessions, C8) | **0.96** | 0.87 / **0.95** | 0.98 |
| 3DO | 0.74 | 1.00 / 0.86 | 1.00 |
| TU Wien | 0.89 | 0.98 / 0.98 | 1.00 |
| Wallhack | 1.00 | 1.00 / 1.00 | 1.00 |
| WiMANS three rooms, 5 GHz | 0.70 | 0.81 / 0.79 | 0.85-0.87 |
| **The office (first fair test of the quarter)** | 0.52; against rest and empty 0.55 | 0.66 / **0.66**; against rest and empty 0.84 / **0.84** | — |
| CSI-Bench activity set (7 homes, 10 devices, walking at 0.5-3.5 m; walking against sitting still) | 0.79 (walks found 0.91, to 0.84 at 3.5 m; sitters called walking 0.32) | cannot be set: no empty recording | — |

- **Walking carries to new buildings, but our fixed 0.05 does not.** In the office the empty level itself is at 0.45.
- **A cut from one short unlabelled walk at set-up does carry.**
  - Halfway between the empty and walking levels is best where resting people move on the link line (3DO), but costs
    our house some walks.
  - A quarter of the way keeps our house as it is and gives most of the gain elsewhere. It was read off a curve; its
    first fair test (the office) supports it. A second fair test could not be run: CSI-Bench's only homes with empty
    samples (E07, E08) record 30 a second, too slow for the fast statistic.

## 4. Can it tell postures other than walking?

| Place | Standing | Sitting | Lying or asleep |
|---|---|---|---|
| **Our house** | found 29 of 30 | **0 of 12** | **0 of 12** |
| 3DO (person on the link line, moving) | — | 49 of 49 | 13 of 13 |
| Brescia (in the room with the link, at a desk) | — | 46 of 46 (AUC 1.00) | — |
| Intel (at a computer) | — | 2 of 9 | — |
| WiMANS three rooms, 5 GHz | standing still: 6, 9 and 9 of 10 (AUC 0.93-1.00) | — | — |
| CSI-Bench home E09 (asleep) | — | — | AUC 0.92-0.99 on every link in two deployments; 0.68-1.00 in the third |
| CSI-Bench home E10 (asleep; devices near the fridge) | — | — | AUC 0.34-0.78: hard to see |
| CSI-Bench activity set (seated, 1.5 m from a device; 7 homes) | — | found 63 of 192 by the no-setup rule (no empty class, so no false-alarm rate) | — |
| The office | AUC 0.78 | **AUC 0.97** | 0.33 (quieter than its empty recording) |

**Finding a resting person:**
- It is possible where a link passes them or they are in the room with the devices: 3DO, Brescia, the office's
  sitter, WiMANS, the first CSI-Bench home.
- It is not possible where the links are far from them: our house behind doors, the second CSI-Bench home near the
  fridge, Intel's computer.

**Naming the posture:**
- From other buildings' examples, it does not carry (B5, features and a small network).
- From a sit-and-lie set-up in the same place, scored on another occasion, it works partly: our house 0.75-0.83,
  3DO 0.48-0.99 (C4).
- A planned test would need about 7 short sessions (an option).

**What limits it: layout (link placement) and signal size, not the lack of examples.**

## 5. Can it tell more than one person?

| Place | Result |
|---|---|
| **Our house** | built scenes only: quiet-second share, balanced 0.66-0.85 (A2.4) |
| **WiMANS three rooms, 5 GHz (0-5 people)** | **one against several people standing still: AUC 0.90-0.92 in all three rooms**; walkers 0.69-0.91; 2-5 not told apart (saturates) |
| Brescia (1-5 people at desks) | not counted: one person already gives the full change |
| WiCount (0-3 moving) | more people, more movement: AUC 0.94 |
| A rule from a one-person set-up minute (C3) | fails (0.54-0.70) |

**What limits it: mostly the method, partly the link.**
- Our statistics measure movement, not heads.
- One against several works on a strong in-room link with several antennas, even when people stand still. A count
  beyond two never does.

## The set-up routine for a new place (all PROPOSALS for the second-place block; none applied)

| Step | Minutes | What it buys |
|---|---|---|
| A quiet empty recording | 2-10 | "Empty?" 0.92 or more in 12 of 20 public places. Where the empty recording varies, its line sits too high (four places). Holds a day or two on our boards (C6). |
| Its packet-noise check | 0 | Flags hardware too noisy for our method (WiMANS 2.4 GHz). |
| One short unlabelled walk | 1-2 | The walking cut from the place's own levels. A quarter of the way keeps our house as now and repairs most elsewhere (C2, C7, C8; first fair test passed). |
| One board per room, ranked on that walk | — | The still person's room, our house only (A2.2). |

The second-place sheet already holds both the empty recording and the walk (F1, F2). The draft amendment
adds only analysis.

**Tested and not proposed:**
- other lines from the empty recording, or a "busy" check of it (C1, B6);
- the line from the place's unlabelled hours (D), which adds false alarms;
- "several" from a one-person minute (C3);
- a sit-and-lie set-up for finding a resting person (C4).

## What a better layout or board would buy

1. **A link whose line passes the chair and the bed** (within D-033: through the doorway).
   - Public evidence: resting people on or near a link's line, or in the room with the devices, are found (3DO,
     Brescia, the office, CSI-Bench home E09).
   - Where the devices are far from them, they are not (our house, CSI-Bench home E10).
2. **One board per room, the Hallway included.**
3. **A quiet empty recording at set-up, long enough** (several minutes), repeated daily or after any change of
   furniture or doors.
4. **A dedicated sender at a steady rate**, not a sniffed access point (the ESP32-S2 lab).
5. **More antennas on one link**: the one setting where "one or several people" worked (WiMANS 3x3, 5 GHz).
6. A higher packet rate is not needed for presence: 31 a second works with the slow statistics. **It is needed for
   the room:** at 30 a second our fast statistic cannot be computed, and the slow one names rooms far worse where both
   exist (CSI-Bench E07, E08).

## What only a different method could do

1. **Count people beyond "one or several", or count people who sit still.** It needs locating people: several antennas
   or links, angle or delay, wider bandwidth.
2. **Place the line where the separation exists but the empty recording cannot place it** (Brescia 40 MHz, CSI-Bench
   E09's sleepers, E07's and E08's walkers).
   - An unlabelled method that does not add false alarms elsewhere: Part D is a lead, with hours-long streams.
   - Or a short labelled "someone here" step at set-up.
3. **Name a posture in a new building without its own examples.** The patterns do not carry (B5).
