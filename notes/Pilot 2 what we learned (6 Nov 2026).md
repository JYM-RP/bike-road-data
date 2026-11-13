# Pilot 2: what we learned (6 Nov 2026)

Nov 6, 2026 · @Johan

## What we learned in one minute

On a road it has never seen, our vibration-only random forest reaches **0.65 balanced accuracy** (guessing = 0.33). The two biggest sources of error are rough asphalt and differences between the riders' phone/mount/bike setups.

- **Testing on unseen road matters.** The same model scores 0.79 when tested on rides from roads it has already seen, but 0.65 on new roads. So pilot 1's 0.75 was probably too optimistic.
- **Rough asphalt is the hard class, not asphalt in general.** Smooth asphalt is recognised 85% of the time, rough asphalt only 47% (it shakes like gravel).
- **The setup changes how much shaking is measured.** On the same road at the same speed, Study Owner's setup measures 40–70% more shaking than the middle rider, and 01a08c29db47's 20–45% less. This explains A4, A8 and G5 failing.
- **Speed is no longer a shortcut on its own**, thanks to the slow/normal/fast design (from the earlier leave-one-stretch-out run: speed only scored 0.29, below guessing).
- **Gravel transfers badly to pilot 1** (11% correct), while asphalt and cobblestone transfer well (87% and 94%).

## The pilot 2 data

Pilot 2 gives us **143 usable rides on 16 stretches**, about 5,200 windows of 2 s. The three user IDs are three different riders, each with a fixed phone, mount and bike for the whole test.

| Surface       | Stretches      | Ridden on day 1 (one rider each) | Ridden on day 2 (all three riders) |
| ------------- | -------------- | -------------------------------- | ---------------------------------- |
| Flat asphalt  | A1, A3, A5, A7 | A1, A3, A5                       | A7                                 |
| Rough asphalt | A2, A4, A6, A8 | A2, A4, A6                       | A8                                 |
| Gravel        | G1, G2, G4, G5 | G1, G2, G4                       | G5                                 |
| Cobblestone   | C1, C2, C3, C4 | C1, C2, C3                       | C4                                 |

Each stretch was ridden slow, normal and fast, in both directions. The speed classes worked: median GPS speed was about 11, 15 and 20 km/h. The day 2 stretches (A7, A8, C4, G5) hold almost 60% of all windows, because three riders rode them.

**Data quirks, all handled in code (raw files are never renamed or edited):**

| Quirk                                                                  | How many      | How it's handled                                             |
| ---------------------------------------------------------------------- | ------------- | ------------------------------------------------------------ |
| Typos in names (`cobbleestone`, `medium`)                              | 4 rides       | Fixed by `NAME_FIXES` in `surface_data.py`                   |
| Same ride uploaded twice (same name, rider and file size)              | 7 rides       | Copy dropped, so a ride can't be in both training and test   |
| Empty recordings (0-byte sensor files, all from d39b06f3fa91 on day 1) | 6 rides       | Give no windows. The `_2`, `_3` names are re-recordings      |
| G3 excluded (group decision)                                           | 5 rides       | `EXCLUDED_STRETCHES` in `surface_data.py`                    |
| Commutes and test routes (not `<surface>_<stretch>_<speed>`)           | 40 recordings | Left out of training. Test routes can be used for maps later |

## Shared setup (use these so our numbers match)

Everyone uses the same settings for pilot 2. They live in `src/`, so nobody has to remember them.

| Setting                      | Value                                                                            | Where                                                   |
| ---------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Window length                | 2 s, new window every 1 s                                                        | `WINDOW_S`, `STEP_S` in `windows.py`                    |
| Cross-validation for pilot 2 | Grouped by stretch, 4 folds                                                      | `m.PILOT2_GROUP_COL`, `m.PILOT2_N_SPLITS` in `model.py` |
| Cross-validation for pilot 1 | Grouped by ride, 5 folds (unchanged default)                                     | `model.py`                                              |
| Excluded stretches           | G3                                                                               | `EXCLUDED_STRETCHES` in `surface_data.py`               |
| Asphalt labels               | `flat` (A1, A3, A5, A7), `poor_pavement` (A2, A4, A6, A8), same names as pilot 1 | `PILOT2_ASPHALT_LABELS` in `surface_data.py`            |
| Main model                   | Random forest, vibration features only (no speed)                                | `model.py`                                              |

**Why grouped by stretch, 4 folds?** All rides on a stretch (every rider, speed and direction) stay in the same fold, so the model is always tested on a road it has never seen. With 4 gravel and 4 cobblestone stretches, 4 folds give exactly one of each in every test fold.

The pilot 2 evaluation call:

```
m.evaluate(win, vibration, "name", group_col=m.PILOT2_GROUP_COL, n_splits=m.PILOT2_N_SPLITS)
```

**Notebooks:**

| Notebook                 | What it does                                                                                           |
| ------------------------ | ------------------------------------------------------------------------------------------------------ |
| `05_pilot2_setup.ipynb`  | Loads pilot 2, shows rides per stretch/speed/rider, speed per class, windows per stretch               |
| `06_mlp.ipynb`           | MLP (neural network) on pilot 1                                                                        |
| `07_pilot2_models.ipynb` | Random forest vs MLP on unseen stretches (still being worked on)                                       |
| `08_pilot2_checks.ipynb` | By ride vs by stretch, failing stretches, flat vs rough asphalt, rider/setup effect, pilot 2 → pilot 1 |

New: `load_pilot2_labels()` in `surface_data.py` reads surface, stretch and speed class from the recording name (`<surface>_<stretch>_<speed>`). `requirements.txt` now includes `torch`, but no code uses it yet, so you can skip the large install for now.

## Model results

Tested on roads it has never seen, the vibration-only random forest scores **0.65 balanced accuracy**. Grouping by ride, like we did in pilot 1, makes the same model look 0.14 better.

| Same model, two ways of testing                 | Balanced accuracy | Asphalt | Gravel | Cobblestone |
| ----------------------------------------------- | ----------------- | ------- | ------ | ----------- |
| Grouped by ride (the road may already be known) | 0.79              | 0.77    | 0.71   | 0.89        |
| Grouped by stretch (always a new road)          | **0.65**          | 0.66    | 0.48   | 0.80        |

How to read it: balanced accuracy is the average of the three per-surface scores, so each surface counts equally (0.33 = guessing). The per-surface columns (recall) show the share of that surface's windows the model got right.

**Flat vs rough asphalt.** Rows are the true label, columns what the model said. Each row adds up to 1.

| True label                    | Called asphalt | Called gravel | Called cobblestone |
| ----------------------------- | -------------- | ------------- | ------------------ |
| Flat asphalt                  | **0.85**       | 0.15          | 0.01               |
| Rough asphalt (poor_pavement) | **0.47**       | 0.34          | 0.20               |
| Gravel                        | 0.44           | **0.49**      | 0.07               |
| Cobblestone                   | 0.10           | 0.10          | **0.80**           |

Smooth asphalt is easy. Rough asphalt and gravel shake about the same amount, so the model mixes them up in both directions.

&#91;embedded content: notebook 08_pilot2_checks.ipynb, run 6 Nov 2026 · 16 pilot 2 stretches, 5,191 windows\]

Each bar comes from the fold where that stretch was the unseen test road. The spread between stretches of the same surface (0.07 to 0.97 for asphalt) is the real uncertainty: a new stretch can land anywhere in that range. The `balanced_accuracy_std` in the notebook (0.00) only measures reshuffling the same 16 stretches, so it does not mean the result is certain.

## The rider/phone/bike setup changes the measured shaking

On the day 2 stretches, all three riders rode the same road at almost the same GPS speed, yet measured very different amounts of shaking. Each rider here means the whole setup (person, phone, mount, bike), since these never changed during the test.

**Measured shaking (`acc_std`) compared with the middle rider** (same stretch and speed class, averaged over slow/normal/fast; 1.0 = the same, 1.5 = 50% more):

| Stretch            | 01a08c29db47 | Study Owner | d39b06f3fa91 |
| ------------------ | ------------ | ----------- | ------------ |
| A7 (flat asphalt)  | 0.55         | 1.36        | 1.0          |
| A8 (rough asphalt) | 0.74         | 1.42        | 1.0          |
| C4 (cobblestone)   | 0.80         | 1.70        | 1.0          |
| G5 (gravel)        | 0.60         | 1.60        | 1.0          |

The pattern is the same on all four stretches and at all three speeds, so it is unlikely to be chance. Speed doesn't explain it: at normal speed the riders were within about 2 km/h of each other on every stretch (G5: 14.9 vs 17.2 km/h).

**This explains the failing stretches:**

| Stretch            | Rider(s)                   | What happens                                                                                |
| ------------------ | -------------------------- | ------------------------------------------------------------------------------------------- |
| A4 (rough asphalt) | Study Owner (day 1)        | Rough asphalt + amplified shaking looks like cobblestone. Only 7% correct                   |
| A8 (rough asphalt) | Study Owner on day 2       | 30% correct for Study Owner (mostly called gravel), vs 65% and 84% for the others           |
| G5 (gravel)        | 01a08c29db47, d39b06f3fa91 | Gravel measured as smoother looks like asphalt: 39% and 29% correct, vs 64% for Study Owner |

We don't know which part of the setup causes it. Things to check in the field log: mount stiffness, phone position on the handlebar, tyre pressure and width, frame or suspension, phone case.

**Why it matters beyond the model:** with crowdsourcing, every cyclist has a different setup. If the raw amount of shaking depends this much on the setup, so will the comfort index (DCI). This is a central question for the thesis. Caveat: only 4 shared stretches, so it is a strong hint, not a proven effect.

## Train on pilot 2, test on pilot 1

Trained on all of pilot 2 and tested on pilot 1, the model reaches **0.64 balanced accuracy**. Asphalt and cobblestone transfer well, but gravel almost fails. Pilot 1 is a hard test: other mounts, slower rides (9 to 13 km/h) and other stretches.

| Pilot 1 label | Called asphalt | Called gravel | Called cobblestone |
| ------------- | -------------- | ------------- | ------------------ |
| Flat          | **0.94**       | 0.06          | 0.00               |
| Poor pavement | **0.82**       | 0.05          | 0.13               |
| Gravel        | 0.89           | **0.11**      | 0.00               |
| Cobblestone   | 0.05           | 0.01          | **0.94**           |

Pilot 1's gravel looks like asphalt to a model trained on pilot 2. Together with G2 and G5, this makes gravel our weakest surface. Possible reasons: gravel paths differ a lot from place to place, and pilot 1 was ridden slowly, which lowers the shaking.

## Next steps

The first priority is making the model less dependent on the rider's setup. That is both the biggest error source and the biggest risk for crowdsourcing.

**Proposed steps, in order:**

1. **Setup-independent features + leave-one-rider-out test (notebook 09).** Train on two riders, test on the third. That is a realistic crowdsourcing test. Compare:
   1. Scale-free features, e.g. frequency bands as shares of the total, or `acc_p90 / acc_std`. They describe the shape of the shaking, which stays the same if a setup amplifies everything by 1.5×.
   2. Per-rider normalisation: divide each rider's features by their own typical level.
2. **Rough asphalt vs gravel.** Check which features separate them, and whether the frequency bands help (e.g. gravel may have more low-frequency rumble).
3. **Gravel on pilot 1.** Re-run the pilot 2 → pilot 1 test after steps 1 and 2. If gravel still fails, look at speed (pilot 1 was slow) and at how different the gravel paths are.
4. **DCI per stretch vs the riders' 1–5 comfort ratings.** Only after step 1, since DCI will inherit the setup effect.

**Open questions for the group:**

- [ ] Why does Study Owner's setup measure more shaking? Check the field log for mount, phone position, tyres and bike.
- [ ] Where are the comfort ratings (1–5) and the field log stored? They are not in the repo.
- [ ] Do we have photos of A4, A8, G2 and G5? They would help explain the errors.
- [ ] Should the commute rides and test routes get their own loader for maps and later checks?
- [ ] Does anyone need `torch` yet, or can we wait with the install?

## How to reproduce

All numbers in this document come from `08_pilot2_checks.ipynb` on branch `exploring/first-model-new-data` (Run All takes a few minutes). The flat/rough asphalt labels and the rider comparison table are the newest additions, so pull the latest version first.

1. `git pull` and `python src/sync.py` (only the computer that syncs to OneDrive needs the sync).
2. Open `05_pilot2_setup.ipynb` and Run All. Check that the list of left-out recordings only has commutes and test routes. A stretch ride there means a new typo in a name, which goes into `NAME_FIXES`.
3. Open `08_pilot2_checks.ipynb` and Run All. What to look at:
   1. Section 1: by ride vs by stretch.
   2. Section 2: the per-stretch table, the flat/rough asphalt table and the shaking-per-stretch boxplot.
   3. Section 3: the per-rider tables, especially the shaking ratio on day 2.
   4. Section 4: pilot 2 → pilot 1.

Notebooks are committed without outputs, so no data or GPS positions go into git. Clear outputs before committing if you have run a notebook.
