# Part C5: what a new place should ask for at set-up, and what each minute buys (2026-12-23, about 02:48)

**Exploratory.** It puts together C1-C4 (764cf85, 9ed46bc) with Part B.
- All numbers were chosen leaving one data set out, except where marked.
- **PROPOSALS** for the second-place block are marked. Nothing registered changes.

## The routine, step by step

| Step at set-up | Minutes (as tested) | What it buys | Evidence | Status |
|---|---|---|---|---|
| 0. Nothing (our numbers) | 0 | Moving people found everywhere. But 10-37 % of empty time raises false alarms in other places (nearly all in Wallhack). In our house 0 of 24 empty windows. | B groups 1-3 | **our house only** |
| 1. An empty recording | about 2-10 (the first 40 % of each place's empty data) | "Is it empty?" 1.00 in 8 of 11 public places, false alarms removed. | B groups 1-3 | **PROPOSAL** (it is V1, already registered for our house) |
| 1+. How long step 1 stays valid (C6, our own boards) | 0 | A line from one session held in every other session up to 45 h apart: 0 false alarms within a day, at most 2 of 12 a day or two later, walking and standing found as with the session's own line. | C6 | **PROPOSAL**: record it again daily or after furniture or door changes |
| 1a. Check the empty recording's packet noise | 0 extra | Flags hardware or a place too noisy for our method. WiMANS 2.4 GHz: 0.48, against at most 0.13 elsewhere. | C1 (a) | **PROPOSAL**, cut about 0.2 (read off, not chosen leaving a set out) |
| 1b. Judge the empty recording as "busy" | 0 extra | Nothing. It does not predict whether the line will work (right in 7 of 18 places). | C1 (a) | fails |
| 1c. A different line from the empty recording | 0 extra | Nothing. k spreads or the quietest half repair at most one too-strict place and add false alarms in 3-6 others, our house included. | C1 (b) | fails; V1's five spreads stay |
| 2. One short unlabelled walk through the place | about 1-2 | The walking cut, halfway between the empty level and the walk's: mean balanced accuracy 0.93 against 0.85 for 0.05 (3DO 0.89-0.96 against 0.73-0.75; WiMANS 0.82 against 0.67; our house 0.93 against 0.97). Stable across our sessions (0.16-0.18), but at home it misses 1-8 walking windows per session that 0.05 finds (C7). Halfway (f 0.5) is a trade (C8). A quarter of the way (f 0.25, read off the curve) keeps our house as with 0.05 (0.95 against 0.96) and still repairs TU Wien, most of WiMANS and half of 3DO. | C2 (ii), C7, C8 | **PROPOSAL**, with C7-C8's caveat; the fraction is the user's choice (0.5 or 0.25) |
| 2a. The walking cut from the empty recording alone | 0 extra | Worse: 0.81. | C2 (i) | fails |
| 2b. One board per room, ranked on the same walk | as step 2 | Names the room of a still person in our house: standing 0.77 → 0.83, Room A 0.40 → 0.80. | A2.2 | **PROPOSAL, our house only** (no public set has a board per room) |
| 3. One person walking and standing for a minute | about 1 | Nothing for "one or several": balanced 0.69-0.70 at best, Brescia 0.34-0.50. | C3 | fails |
| 4. One person sitting and lying at their usual spots | about 2-4 | Finding a resting person: nothing (our house worse, 0.42-0.48 against 0.58-0.67). Naming sitting against lying once someone is there: partly (our house 0.75-0.83; 3DO 0.48-0.99, mean 0.74). | C4 | fails for presence; a lead for naming the posture |
| (none) Answer every 10 s | 0 | The answer comes every 10 s instead of every 50 s, with no false alarm in 144 empty windows. | A2.5 | **PROPOSAL, our house only** |

## Per question: what the set-up can and cannot buy

| Question | Bought by set-up | Not bought by any set-up tested | What would |
|---|---|---|---|
| 1. Empty? | the empty recording (step 1) and its noise check (1a) | a still person off every link's line (our house's sitter and lyer); too-strict lines where the person barely shows (Brescia 40 MHz, three CSI-Bench links) | a link that passes the person (B4: 3DO, Brescia, the CSI-Bench sleeper's best link) |
| 2. Which room? | one board per room + a walk (2b), our house only | a public test | our own second place |
| 3. Walking? | a short walk (step 2) | | |
| 4. Other postures? | naming sitting against lying, partly, once someone is found (step 4) | finding a still person who leaves no trace | a link through the bed or chair; then a planned test of several set-up occasions |
| 5. More than one? | nothing | a count; one against several where people sit | strong in-room links with several antennas (WiMANS 5 GHz, AUC 0.91 within a kind of action); counting beyond two needs another method |

## For the second-place block (all PROPOSALS, none applied)

1. An empty recording at set-up (V1, as for our house), with a packet-noise check that stops the set-up if the noise is
   far above our boards' (about 0.2, against our house's 0.047).
2. One short unlabelled walk at set-up, to set the walking cut halfway between the empty and walking levels.
3. In our house: the room of a still person by each board against its own empty level (A2.2), and an answer every
   10 s (A2.5).

**Named as failing:**
- a "busy" check of the empty recording;
- any other line from it;
- the walking cut from the empty recording alone;
- "several" from a one-person minute;
- a sit-and-lie set-up for finding a resting person.
