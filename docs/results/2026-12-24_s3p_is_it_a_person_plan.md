# Study "Is it a person?" plan (R3's follow-up): telling a walker from a pet, a robot vacuum or a fan (2026-12-24, fixed before any feature is computed)

**Exploratory.**
- **R3 found:** in CSI-Bench homes where only a pet, a robot vacuum or a fan moves, our presence and walking rules fire
  on 100 % of samples, and the level cannot tell a person from them (AUC 0.38-0.53).
- **This study:** features with a physical reason, each defined here before any is computed.

## Data

CSI-Bench's motion-source task, as drawn on 22-23 December:
- 1,680 samples of 5 s, one device (HP), 100 a second, amplitudes only;
- 80 per place and source;
- places E11-E20; sources Human, Pet, IRobot (robot vacuum), Fan.

The samples are read with the committed reader's scaling (`2026-12-23_b_features.py`, `scale1`).

## Features (per sample, all fixed now)

Let A be the scaled amplitudes (time x subcarriers). Each subcarrier's mean and linear trend over the sample are
removed, giving the fluctuation F.

- **(a) Cadence.**
  - The movement envelope e(t) is the root sum of squares of F across subcarriers, smoothed over 0.1 s.
  - The feature is the share of e's power at a walker's step rate, 1.4-2.5 Hz, against the bands beside it, 0.6-1.4 Hz
    and 2.5-4.0 Hz: P(1.4-2.5) / (P(0.6-1.4) + P(2.5-4.0)).
  - A person walking should be high.
- **(b) Periodicity.** From the first principal component p(t) of F across subcarriers:
  - (b1) spectral flatness of p's power spectrum over 2-49 Hz (geometric over arithmetic mean): a fan's narrow lines
    give low flatness;
  - (b2) peak-to-median of the same spectrum;
  - (b3) the highest autocorrelation of p at lags 0.02-0.5 s after its first zero crossing: a rotation repeats.
- **(c) Steadiness.** The sample is cut into ten 0.5 s sub-windows, and each sub-window's movement energy is the mean
  of e².
  - (c1) the coefficient of variation of the ten energies: a robot vacuum should be steady (low), a pet bursty (high);
  - (c2) the share of quiet sub-windows, below 1/4 of the sample's 90th-percentile sub-window energy.
- **(d) One-path share** (S5c's "top1"): the largest eigenvalue of the lag-1 covariance of F across subcarriers, over
  the sum of the absolute eigenvalues. A fan is one fixed reflector, while a walker's geometry changes. S5 found about
  0.99 for our walkers, so this one may not separate.

## Design (fixed now)

- **Split by place, never by sample:**
  - half 1: E11, E14, E16, E18, E20;
  - half 2: E12, E13, E15, E17, E19.
  - Each half holds every source. The vacuum is in E11 (half 1) and E19 (half 2); the fan in E11 (half 1), E12 and
    E13 (half 2).
- **Rule per feature and non-human source.** On the training half, the cut (and its direction) keeps at least 95 % of
  the human samples called "person" and removes as many of that source as it can. It is then scored on the other half.
  Both directions are run.
- **Reported per source on the test half:**
  - the share still called "person";
  - the share of persons lost;
  - beside them, the AUC human against that source per half (descriptive).
- **Combined rule:** every feature's cut chosen to keep 98 % of humans on the training half, all applied together. It
  is reported the same way.
- **Worth proposing:** a rule that removes at least half of a source's samples on the test half, in both directions,
  while losing at most 10 % of persons. Anything less is reported as "no".

## Predictions (before looking)

- **Fans:** (b) separates them. Over half removed, with few persons lost.
- **Robot vacuum:** (c1) or (a) removes some, about 20-50 %.
- **Pets:** little, under 30 %. Pets may stay unsolved.
- **One-path share:** it does not separate (walkers are also near one path).

## What is not done

- No trained model.
- Our own house has no pet, vacuum or fan recordings, so it gives no check here.
- **Script:** `phase1/analysis/2026-12-24_s3p_is_it_a_person.py`, written after this plan.
