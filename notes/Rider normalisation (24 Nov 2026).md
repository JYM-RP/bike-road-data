# Rider normalisation: per-rider scaling with a label-free "smooth riding"-baseline

Nov 24, 2026 · @Johan

## What we learned in one minute

We tried to cancel out each rider's setup (phone, mount, bike) by dividing their vibration features by their own "smooth riding" level, estimated without labels. It **helps when the rider is new but the road is known**, and it **doesn't help when both the rider and the road are new**, which is the realistic crowdsourcing case.

- **The normal pilot 2 test doesn't suffer.** Balanced accuracy 0.65 → 0.68 when grouped by stretch.
- **A new rider on known roads improves clearly.** 0.66 → 0.72, and every rider gains.
- **A new rider on new roads doesn't improve.** 0.64 → 0.64. Asphalt gets better, but gravel and cobblestone get worse by about as much.
- **A4 is not fixed.** It is still called cobblestone (8% correct).
- **The setup is not one volume knob.** Even with a perfect baseline, the riders still differ more on rough roads than on smooth ones, and differently per frequency band. A setup behaves like a filter. That points to **equalising per frequency band** as the next step.

## The idea

The 6 Nov note showed that on the same day 2 roads at the same speed, the setup of Study Owner (R2) measures 1.4–1.7× the shaking of d39b06f3fa91 (R3), and that of 01a08c29db47 (R1) 0.55–0.8×. That explains the failing stretches A4, A8 and G5.

If a setup amplifies everything by a factor *k*, its smooth riding is amplified by *k* too. So, per rider:

1. **Baseline:** the 10th percentile (P10) of each amplitude feature over the rider's own windows at 5 km/h or faster. No labels are used, so it can also be computed for a new user from their own unlabelled rides.
2. **Scaling:** divide the rider's amplitude features by their baseline. The factor *k* cancels.

**Which features are scaled:** 15 of the 17 vibration features. These are everything with a unit (std, RMS, peak to peak, max, P90, per-axis spread, the four band energies, gyro std and max). For the band energies, which are powers, dividing by their own P10 still cancels the factor (*k*² over *k*²). Only skewness and kurtosis are left unchanged, because they have no unit. The vibration features have no ratios, shares or counts.

## Does the baseline land on flat asphalt?

Every rider has flat asphalt: their own day 1 stretch (A1, A3 or A5) plus A7 on day 2. On day 1 each rider rode one stretch of each kind:

| Rider        | Flat | Rough asphalt | Gravel | Cobblestone | Flat windows |
| ------------ | ---- | ------------- | ------ | ----------- | ------------ |
| Study Owner (R2)  | A3   | A4            | G2     | C2          | 627          |
| 01a08c29db47 (R1) | A1   | A2            | G1     | C1          | 396          |
| d39b06f3fa91 (R3) | A5   | A6            | G4     | C3          | 270          |

**P10 compared with each rider's actual median on flat asphalt** (`acc_std`). The ratio doesn't have to be 1, but it should be the same for every rider, so that it cancels:

| Rider        | P10 / flat median | Windows near P10 that are flat | ... that are gravel |
| ------------ | ----------------- | ------------------------------ | ------------------- |
| Study Owner (R2)  | 0.81              | 86%                            | 3%                  |
| 01a08c29db47 (R1) | 0.81              | 82%                            | 7%                  |
| d39b06f3fa91 (R3) | **0.92**          | 76%                            | 13%                 |

P10 mostly lands on flat asphalt, but less so for d39b06f3fa91 (R3), who has the fewest flat windows. For the band energies the mismatch between riders is bigger still, up to 1.56× (0.5–5 Hz).

## Day 2: does the setup difference disappear?

Measured shaking (`acc_std`) relative to d39b06f3fa91 (R3), on the same stretch and speed class, averaged over slow/normal/fast. 1.00 everywhere would mean the setups no longer differ.

| Rider        | Version                          | A7 (flat) | A8 (rough) | C4 (cobble) | G5 (gravel) |
| ------------ | -------------------------------- | --------- | ---------- | ----------- | ----------- |
| Study Owner (R2)  | raw                              | 1.36      | 1.42       | 1.70        | 1.60        |
|              | P10 scaling                      | 1.08      | 1.12       | 1.35        | 1.27        |
|              | expected (A7 as common baseline) | 1.00      | 1.04       | 1.25        | 1.18        |
|              | flat-asphalt median (uses labels) | 0.94      | 0.99       | 1.18        | 1.11        |
| 01a08c29db47 (R1) | raw                              | 0.55      | 0.74       | 0.80        | 0.60        |
|              | P10 scaling                      | 1.19      | 1.60       | 1.71        | 1.29        |
|              | expected (A7 as common baseline) | 1.00      | 1.35       | 1.45        | 1.09        |
|              | flat-asphalt median (uses labels) | 1.05      | 1.42       | 1.52        | 1.15        |

P10 scaling removes much of the gap for Study Owner (R2), and overshoots for 01a08c29db47 (R1): their setup goes from reading too low to reading too high. It lands 8% (Study Owner (R2)) to 18% (01a08c29db47 (R1)) above what we expected, because P10 sits higher for d39b06f3fa91 (R3) (previous section). Even the flat-asphalt median, which uses labels, leaves A8 and C4 well above 1.

## Model results

Same random forest, vibration features only, three ways of testing:

- **a. By stretch:** the shared pilot 2 cross-validation (4 folds, whole stretches kept together).
- **b. New rider:** train on two riders, test on the third. The test rider's day 2 roads are still in training, ridden by the others.
- **c. New rider + new road:** as b, but every stretch the test rider rode is also left out of training. The most realistic test for crowdsourcing.

| Test                   | Version     | Balanced accuracy | Per stretch | Asphalt | Gravel | Cobblestone |
| ---------------------- | ----------- | ----------------- | ----------- | ------- | ------ | ----------- |
| a. by stretch          | raw         | 0.65              | 0.67        | 0.66    | 0.48   | 0.80        |
|                        | P10 scaling | **0.68**          | 0.70        | 0.67    | 0.53   | 0.83        |
| b. new rider           | raw         | 0.66              | 0.61        | 0.71    | 0.51   | 0.75        |
|                        | P10 scaling | **0.72**          | 0.71        | 0.76    | 0.55   | 0.86        |
| c. new rider + new road | raw        | 0.64              | 0.64        | 0.61    | 0.47   | 0.84        |
|                        | P10 scaling | **0.64**          | 0.63        | 0.78    | 0.40   | 0.75        |

How to read it: balanced accuracy is the average of the three per-surface scores (0.33 = guessing). "Per stretch" is the same, but every stretch counts equally, so C4 (75% of the cobblestone windows) doesn't dominate. Averages over 5 repeats. The spread between repeats is at most 0.006, but that only covers the forest's randomness, not which 3 riders and 16 stretches we happened to have.

**Per test rider** (balanced accuracy, raw → P10 scaling):

| Rider        | b. new rider | c. new rider + new road |
| ------------ | ------------ | ----------------------- |
| Study Owner (R2)  | 0.63 → 0.72  | 0.72 → **0.64**         |
| 01a08c29db47 (R1) | 0.64 → 0.74  | 0.52 → 0.61             |
| d39b06f3fa91 (R3) | 0.70 → 0.74  | 0.71 → 0.69             |

**Flat vs rough asphalt, new rider + new road** (rows are the true label and add up to 1, raw → P10 scaling):

| True label                    | Called asphalt  | Called gravel   | Called cobblestone |
| ----------------------------- | --------------- | --------------- | ------------------ |
| Flat asphalt                  | 0.70 → **0.91** | 0.28 → 0.09     | 0.01 → 0.00        |
| Rough asphalt (poor_pavement) | 0.56 → **0.65** | 0.18 → 0.20     | 0.26 → 0.15        |
| Gravel                        | 0.46 → 0.55     | 0.47 → **0.39** | 0.07 → 0.06        |
| Cobblestone                   | 0.14 → 0.14     | 0.02 → 0.12     | 0.84 → **0.74**    |

After scaling, the model calls more things asphalt: good for asphalt, bad for gravel.

**The failing stretches** (share of windows correct, raw → P10 scaling):

| Stretch            | Rider        | a. by stretch | b. new rider | c. new rider + new road |
| ------------------ | ------------ | ------------- | ------------ | ----------------------- |
| A4 (rough asphalt) | Study Owner (R2)  | 0.07 → 0.08   | 0.58 → 0.36  | 0.34 → 0.49             |
| A8 (rough asphalt) | Study Owner (R2)  | 0.30 → 0.34   | 0.62 → 0.82  | 0.50 → 0.78             |
| A8 (rough asphalt) | 01a08c29db47 (R1) | 0.84 → 0.74   | 0.95 → 0.79  | 0.98 → 0.83             |
| A8 (rough asphalt) | d39b06f3fa91 (R3) | 0.65 → 0.73   | 0.63 → 0.77  | 0.39 → 0.64             |
| G5 (gravel)        | 01a08c29db47 (R1) | 0.39 → 0.58   | 0.30 → 0.58  | 0.02 → 0.23             |
| G5 (gravel)        | d39b06f3fa91 (R3) | 0.29 → 0.40   | 0.65 → 0.78  | 0.68 → 0.76             |
| G5 (gravel)        | Study Owner (R2)  | 0.64 → 0.57   | 0.83 → 0.61  | 0.89 → 0.45             |

- **A8 for Study Owner (R2)** improves a lot once the rider is new (b and c).
- **G5 for 01a08c29db47 (R1) and d39b06f3fa91 (R3)** improves in every test.
- **A4 stays the problem.** Only Study Owner (R2) rode it, and it still looks rougher than the other riders' rough asphalt after scaling.
- **G5 for Study Owner (R2) gets worse** in every test. After dividing, their gravel looks like asphalt.

## Which baseline works best?

The same tests b and c with other quantiles as the baseline, plus each rider's median on flat asphalt. That last one uses labels, so a new user wouldn't have it. It shows what a single per-rider factor can do when it lands on the same road type for everyone.

| Baseline                  | b. new rider | c. new rider + new road |
| ------------------------- | ------------ | ----------------------- |
| none (raw)                | 0.66         | 0.64                    |
| P5                        | 0.73         | 0.65                    |
| **P10**                   | **0.72**     | **0.64**                |
| P25                       | 0.76         | 0.66                    |
| median (P50)              | 0.76         | 0.67                    |
| flat-asphalt median (labels) | 0.74      | 0.66                    |

- **P10 is not the best choice here.** The median does best in both tests, even better than the flat-asphalt median.
- **The differences on new roads are small** (0.64–0.67). With only 3 riders, we can't tell them apart with confidence.
- **The median is riskier for an app.** The higher the quantile, the more it reflects the rough surfaces the rider happens to ride. Notebook 11 showed that a user who rides mostly cobblestone breaks every per-rider method it tested.

## What's left: a gain that depends on surface and frequency

Even scaled by their own flat asphalt (so A7 ≈ 1), the riders still differ on the rougher roads. The difference also depends on the frequency band (day 2 ratio relative to d39b06f3fa91 (R3)):

| Rider        | Feature           | A7   | A8   | C4   | G5   |
| ------------ | ----------------- | ---- | ---- | ---- | ---- |
| 01a08c29db47 (R1) | `acc_std`         | 1.05 | 1.42 | 1.52 | 1.15 |
|              | band 0.5–5 Hz     | 0.85 | 1.93 | 2.63 | 1.17 |
|              | band 5–10 Hz      | 1.55 | 2.51 | 3.11 | 1.56 |
|              | band 10–20 Hz     | 0.96 | 1.20 | 1.03 | 0.95 |
|              | band 20–50 Hz     | 1.54 | 2.41 | 2.81 | 1.67 |
| Study Owner (R2)  | `acc_std`         | 0.94 | 0.99 | 1.18 | 1.11 |
|              | band 0.5–5 Hz     | 0.68 | 1.09 | 2.11 | 1.62 |
|              | band 5–10 Hz      | 1.02 | 0.73 | 1.12 | 1.07 |
|              | band 10–20 Hz     | 0.81 | 0.53 | 0.70 | 0.64 |
|              | band 20–50 Hz     | 0.91 | 0.89 | 1.24 | 1.03 |

One factor per rider can make flat asphalt agree, but not rough asphalt and cobblestone at the same time. Each setup boosts some frequencies more than others, for example through a mount resonance, and rough roads put more energy into those frequencies. The 10–20 Hz band is the most similar across setups.

## Next steps

1. **Equalise per frequency band.** Give each band its own baseline instead of one factor per feature. Or add features that describe the shape of the spectrum (each band's share of the total) next to the overall level.
2. **Test the 10–20 Hz band on its own.** It looks the most stable across setups, so check how much it separates the surfaces.
3. **Look at A4 separately.** Scaling doesn't fix it, so check the photos: is it rougher than the other rough asphalt stretches?
4. **Keep test c as the main test** for setup ideas. Test b looks good too easily, because the road is already known from the other riders.

**Open questions for the group:**

- [ ] Should we pick the baseline quantile now (P10 vs median), or wait until per-band equalisation is tested?
- [ ] How much unlabelled riding would a new app user need before their baseline is stable? Notebook 11 says the first 2–10 minutes aren't enough.

## How to reproduce

All numbers come from `notebooks/12_rider_normalisation.ipynb` on branch `subQ3-rider-normalisation`, run on 23 Nov 2026 (Run All takes about 3 minutes). The scaling is in `src/normalise.py` (`normalise_per_rider`).

This replaces the 20 Nov test on branch `exploring/rider-normalisation` (notebook 11), which was built on an older branch. The numbers came out the same, because the random forest and folds didn't change.

Notebooks are committed without outputs, so no data or GPS positions go into git. Clear outputs before committing if you have run a notebook.
