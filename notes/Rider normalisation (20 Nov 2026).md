# Rider normalisation: does per-rider scaling fix the setup effect? (20 Nov 2026)

Nov 20, 2026 · @Johan · notebook `11_rider_normalisation.ipynb`, code in `src/normalise.py`

## What we learned in one minute

Each rider's phone, mount and bike setup changes how much shaking is measured (notes of 6 Nov). We tested a simple fix, **variant B**: divide each rider's amplitude features by their own "smooth riding" level, estimated **without labels** as the 10th percentile (P10) of their windows.

- **It helps when the setup is new but the road may be known.** Leave-one-rider-out: balanced accuracy 0.66 → **0.72**.
- **It doesn't help on a new setup and a new road.** Leave-one-rider-out + unseen stretch: 0.64 → 0.64. Even a baseline that uses labels (the "oracle") only reaches 0.66.
- **It doesn't hurt the normal case.** Shared stretch CV: 0.65 → 0.68.
- **The setup effect is not one simple factor.** After scaling, riders still differ, and the difference depends on the surface and on the frequency band. Next step: spectral equalisation per frequency band, plus scale-free features.

## The idea

If a setup amplifies everything by a factor k, its smooth riding is amplified by k too. So we divide by a per-rider baseline and k cancels.

- **Baseline:** the P10 of each feature over the rider's own windows at 5 km/h or faster. No labels are used, so the baseline is also computed for the test rider. A new app user's baseline would come from their own unlabelled rides in the same way.
- **Which features:** the 15 amplitude-type vibration features are divided (`acc_mean/std/rms/ptp/max/p90`, `acc_std_x/y/z`, the four band powers, `gyro_std/max`). For the band powers (amplitude²) this still works, since k² cancels too. `acc_skew` and `acc_kurt` have no unit and are left unchanged.
- **Usage:** `win_b, baselines = nz.normalise_per_rider(win, nz.amplitude_features(vibration))`

## Is P10 a good label-free baseline?

Every rider has flat asphalt (their own stretch plus A7). Almost all of their windows below P10 are flat asphalt (93–98%). So P10 does find smooth riding, but it doesn't land at the same point for everyone:

| Rider        | P10 acc_std | Median acc_std on flat asphalt | P10 / flat median |
| ------------ | ----------- | ------------------------------ | ----------------- |
| 01a08c29db47 | 0.72        | 0.88                           | 0.81              |
| Study Owner  | 1.94        | 2.41                           | 0.81              |
| d39b06f3fa91 | 1.54        | 1.68                           | 0.92              |

The middle rider's baseline is relatively too high. One possible cause: P10 depends on how much of a rider's riding is smooth (d39b06f3fa91 has the smallest share of flat windows: 21%, vs 24% and 27%). The flat stretches themselves also differ (d39b06f3fa91: A5 median 1.39, A7 1.80). With real users, who ride very different mixes of surfaces, this will matter more.

## The day 2 ratio table, before and after

Median `acc_std` relative to the middle rider (d39b06f3fa91), same stretch and speed class, averaged over slow/normal/fast. 1.0 = the same shaking as the middle rider.

| Stretch            | 01a08c29db47 raw | 01a08c29db47 after B | Study Owner raw | Study Owner after B |
| ------------------ | ---------------- | -------------------- | --------------- | ------------------- |
| A7 (flat asphalt)  | 0.55             | 1.19                 | 1.36            | 1.08                |
| A8 (rough asphalt) | 0.74             | 1.60                 | 1.42            | 1.12                |
| C4 (cobblestone)   | 0.80             | 1.71                 | 1.70            | 1.35                |
| G5 (gravel)        | 0.60             | 1.29                 | 1.60            | 1.27                |

With A7 set to 1.0, the rows become exactly what a pure "flat asphalt baseline" predicts: Study Owner 1.04 / 1.25 / 1.18 and 01a08c29db47 1.35 / 1.44 / 1.09 for A8 / C4 / G5. **Scaling removes the overall level, but the setups differ more on rough surfaces than on smooth ones.**

## Results: raw vs B

Same random forest, same 17 vibration features. Only the feature values differ.

- **a. Stretch CV:** the shared pilot 2 scheme (by stretch, 4 folds).
- **b. Leave one rider out (LORO):** train on two riders, test on the third. The test rider's road may still be in training (day 2 stretches).
- **c. LORO + unseen stretch:** as b, and every stretch the test rider rode is also removed from training. This is the hardest and most realistic test.

| Scheme                   | Variant              | Balanced accuracy | Recall asphalt | Recall gravel | Recall cobblestone |
| ------------------------ | -------------------- | ----------------- | -------------- | ------------- | ------------------ |
| a. Stretch CV            | raw                  | 0.65              | 0.66           | 0.48          | 0.80               |
|                          | B (P10)              | 0.68              | 0.67           | 0.53          | 0.83               |
| b. LORO                  | raw                  | 0.66              | 0.71           | 0.51          | 0.75               |
|                          | B (P10)              | **0.72**          | 0.76           | 0.55          | 0.86               |
|                          | oracle (flat median) | 0.74              | 0.78           | 0.55          | 0.89               |
| c. LORO + unseen stretch | raw                  | 0.64              | 0.61           | 0.47          | 0.84               |
|                          | B (P10)              | 0.64              | 0.78           | 0.40          | 0.75               |
|                          | oracle (flat median) | 0.66              | 0.79           | 0.41          | 0.79               |

Scores are averaged over 5 forest seeds, which vary by only about 0.003. With 3 riders and 8–16 training stretches the real uncertainty is much larger, so differences below about 0.03 are probably noise.

**Flat vs rough asphalt** (share of windows called asphalt):

| Scheme                   | Flat, raw → B | Rough, raw → B |
| ------------------------ | ------------- | -------------- |
| a. Stretch CV            | 0.85 → 0.87   | 0.47 → 0.47    |
| b. LORO                  | 0.74 → 0.89   | 0.68 → 0.64    |
| c. LORO + unseen stretch | 0.70 → 0.91   | 0.56 → 0.65    |

**The failing stretches** (share of windows correct, raw → B):

| Stretch, rider     | a. Stretch CV | b. LORO     | c. LORO + unseen |
| ------------------ | ------------- | ----------- | ---------------- |
| A4, Study Owner    | 0.07 → 0.08   | 0.58 → 0.36 | 0.34 → 0.49      |
| A8, Study Owner    | 0.30 → 0.34   | 0.62 → 0.82 | 0.50 → 0.78      |
| G5, 01a08c29db47   | 0.39 → 0.58   | 0.30 → 0.58 | 0.02 → 0.23      |
| G5, d39b06f3fa91   | 0.29 → 0.40   | 0.65 → 0.78 | 0.68 → 0.76      |

**What improved**

- Transfer to a new setup (scheme b), mostly cobblestone (0.75 → 0.86) and flat asphalt.
- A8 for Study Owner, and G5 for both 01a08c29db47 and d39b06f3fa91.
- Flat asphalt is recognised far better whenever the setup is new (0.70 → 0.91 in scheme c).

**What didn't improve**

- **Scheme c overall.** Asphalt goes up, but gravel and cobblestone go down by about as much. 01a08c29db47's gravel is still mostly called asphalt (97% raw, 72% with B). In scheme c the only gravel in training is G2 and G4, and G2 is itself mostly called asphalt in every scheme. So part of this is about the gravel stretches, not the setup.
- **A4 (Study Owner)** is still almost always wrong in the standard scheme, called cobblestone or gravel about half each. After B, and with A7 as 1.0, Study Owner's setup still reads rough surfaces 1.04–1.25× higher than the middle rider. That is enough to push rough asphalt towards cobblestone.

## Which baseline? (sensitivity)

| Baseline             | b. LORO | c. LORO + unseen stretch |
| -------------------- | ------- | ------------------------ |
| raw (no scaling)     | 0.66    | 0.64                     |
| q = 0.05             | 0.73    | 0.65                     |
| q = 0.10 (P10)       | 0.72    | 0.64                     |
| q = 0.25             | 0.76    | 0.66                     |
| q = 0.50 (median)    | 0.76    | 0.67                     |
| oracle (flat median) | 0.74    | 0.66                     |

The choice of quantile hardly matters, and the median even beats the oracle. That's probably because all riders rode the same mix of surfaces by design. With real users a low quantile should be safer, but the P10 offset above shows it isn't independent of the mix either. In scheme c no baseline gets past 0.67: **scaling each rider by one number per feature cannot fix scheme c.**

## Is the remaining error a gain that depends on the surface?

Yes, and it also depends on the frequency band. This is the day 2 ratio after B and relative to A7 (flat = 1.0), per band power:

| Feature          | 01a08c29db47 A8 / C4 / G5 | Study Owner A8 / C4 / G5 |
| ---------------- | ------------------------- | ------------------------ |
| band 0.5–5 Hz    | 2.29 / 3.10 / 1.39        | 1.61 / 3.10 / 2.38       |
| band 5–10 Hz     | 1.62 / 2.00 / 1.01        | 0.72 / 1.10 / 1.05       |
| band 10–20 Hz    | 1.25 / 1.07 / 0.99        | 0.66 / 0.86 / 0.79       |
| band 20–50 Hz    | 1.57 / 1.83 / 1.08        | 0.98 / 1.36 / 1.13       |
| gyro_std         | 1.10 / 1.03 / 1.13        | 1.53 / 2.20 / 1.39       |

(Band powers are squared amplitudes, so 1.44 means 1.2× in amplitude.)

- The low band (0.5–5 Hz) differs most between setups, and the 10–20 Hz band is the most stable.
- Study Owner's gyroscope (raw 6–14× the middle rider) still grows much more from flat to rough than the others'. This looks like mount wobble that increases with roughness.
- Within one band the ratio still changes with the surface, so part of the setup response is not linear: it depends on how hard the road shakes.

## Next steps

1. **Spectral equalisation per frequency band:** one gain per rider and band. This should handle the band differences, though not the non-linear part.
2. **Scale-free features:** band shares of the total, `acc_p90 / acc_std`.
3. **Try leaving out the 0.5–5 Hz band and the gyroscope**, which differ most between setups.
4. Compare every new idea against this note's numbers with the same three schemes (a, b, c).

**Open questions for the group:**

- [ ] Do the field log or photos say anything about Study Owner's mount? The gyroscope suggests it wobbles.
- [ ] Should we pick scheme c as the main "realistic" test from now on?
