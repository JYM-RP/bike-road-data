# Report context: bike road surface detection from smartphone sensors

This file is background for writing the academic report. It sums up what the project does, how the data and pipeline work, which results exist (with numbers), and what is still open. Status as of 23 Nov 2026, branch `subQ1`.

**Naming.** The two data collections are called **DC1** and **DC2** in the report. The code still uses the older names "pilot 1" and "pilot 2" (`load_pilot2_labels`, `PILOT2_*`, the `pilot` column). They mean the same thing.

---

## 1. Purpose

The goal is to find out how well a smartphone mounted on a bicycle's handlebar can recognise the **surface type** of a bike lane (asphalt, gravel, cobblestone) and the **road condition** (flat vs rough asphalt) from its built-in sensors. The long-term idea is crowdsourcing: many cyclists with ordinary phones collect data while riding, and a model builds a map of surface quality, for example for Copenhagen.

The project is organised around sub-questions:

| | Question | Status |
|---|---|---|
| **SQ1 / RQ1** | *What are the most significant smartphone sensors for detecting and classifying surface irregularities and road conditions in bike lanes?* | Main analysis done (notebooks 10, 12). Figures in `figures/sq1/`. |
| **RQ2** | Data validation (recognising non-normal riding) | Not started. Needs recordings of non-normal riding. |
| **RQ3** | How to make data from different riders/phones/mounts comparable | First analysis done (notebook 11). |

Scope of SQ1 for now: **surface type** is the main task, and **flat vs rough asphalt** is a second, smaller task. "Irregularities" (speed bumps, curbs, manholes) and comfort will be covered later through a comfort index (DCI), which is **not** part of the report yet. **Physical sensors** are the main unit of comparison; values the phone derives from them (gravity-free acceleration, orientation) come second.

---

## 2. Folder structure

```
bike-road-data/
├── labels.csv                 DC1 labels: one row per recording (uploadId, start_time, label)
├── setup.md                   how to install and download the data
├── requirements.txt           pandas, scikit-learn, torch, mlflow, folium, matplotlib, ...
├── data/raw/                  recordings as <uploadId>.zip + recordings.csv (NOT in git)
├── src/
│   ├── sync.py                downloads recordings from Sensor Logger Cloud
│   ├── surface_data.py        loading: labels (DC1 + DC2), reading sensor CSVs, trimming
│   ├── windows.py             2 s windows + the original 17 vibration features
│   ├── model.py               random forest, grouped cross-validation, scores
│   ├── nn_model.py            MLP, GRU, LSTM (same interface as the forest)
│   ├── sequences.py           raw signal per window for the GRU/LSTM (200 × 6)
│   ├── sensor_study.py        SQ1: same feature family for every sensor, CV, bootstrap test
│   ├── rider_norm.py          RQ3: "evening out" (normalisation) per rider
│   ├── tracking.py            MLflow logging helpers
│   ├── report_plots.py        one shared style for the report figures
│   └── route_map.py           draws a ride on a map coloured by predicted surface
├── notebooks/                 01–12, see the table below
├── figures/sq1/               report figures for SQ1 (PNG + PDF)
├── notes/                     group status notes (6 Nov, 13 Nov)
├── mlflow.db, notebooks/mlruns/   local MLflow results (not in git)
└── maps/                      saved HTML maps (not in git)
```

| Notebook | What it does |
|---|---|
| `01_explore` | First look at the raw Sensor Logger files |
| `02_surface_type_setup` | DC1: loads the 52 surface recordings, checks sampling rates and durations |
| `03_surface_model` | DC1: first random forest (baseline, speed only, vibration, vibration + speed) |
| `04_long_ride_map` | Predicts surface along a long ride and draws it on a map |
| `05_pilot2_setup` | DC2: loads 16 stretches, rides per stretch/speed/rider |
| `06_mlp` | MLP vs forest on DC1 |
| `07_pilot2_models` | Forest vs MLP on DC2, tested on unseen stretches |
| `08_pilot2_checks` | Split by ride vs by stretch, failing stretches, rider/setup effect, DC2 → DC1 |
| `09_gru` | GRU on the raw signal vs forest vs MLP |
| `10_sensor_comparison` | **SQ1 full analysis** (about 40 min to run) |
| `11_evening_out` | **RQ3**: ways of normalising per rider, stress tests (about 30 min) |
| `12_sq1_report_figures` | **SQ1 report run**: re-runs the parts the report needs, logs everything to MLflow, saves `figures/sq1/` |

---

## 3. The data

### 3.1 Recording app and format

All data was recorded with the **Sensor Logger** app (iOS, app version 1.68) and uploaded to a Sensor Logger Cloud study. `src/sync.py` downloads each recording as `<uploadId>.zip` and keeps a list in `recordings.csv` (uploadId, name, userId, size).

Each zip holds one CSV per sensor, with columns `time` (ns epoch), `seconds_elapsed`, and the values:

| File | Content | Rate |
|---|---|---|
| `AccelerometerUncalibrated.csv` | acceleration incl. gravity, x/y/z, m/s² | 100 Hz |
| `Accelerometer.csv` | "user" acceleration, gravity removed (iOS fuses accelerometer + gyroscope) | 100 Hz |
| `Gravity.csv` | gravity vector x/y/z | 100 Hz |
| `GyroscopeUncalibrated.csv` / `Gyroscope.csv` | rotation rate x/y/z, rad/s (raw / drift-corrected) | 100 Hz |
| `MagnetometerUncalibrated.csv` / `Magnetometer.csv` | magnetic field, µT | 100 Hz |
| `Orientation.csv` | pitch, roll, yaw, quaternion | 100 Hz |
| `Barometer.csv` | air pressure, relative altitude | ~1 Hz |
| `Location.csv` | lat, lon, altitude, speed (m/s, −1 = unknown), bearing, accuracies | ~1 Hz |
| `Compass`, `Activity`, `Battery`, `Metadata`, `Annotation` | not used | |

The requested sampling interval is 10 ms (100 Hz) for the fast sensors (`sampleRateMs` in `Metadata.csv`); measured rates are 99.6–100.0 Hz.

### 3.2 Phones and mounting

All phones are **iPhones**, mounted on the handlebar. In DC2 each rider kept the same phone, mount and bike for the whole collection:

| userId | Phone | Note |
|---|---|---|
| `01a08c29db47` | iPhone 13 mini | measures the least shaking (0.55–0.80× the middle rider); phone tilt ~10° |
| `d39b06f3fa91` | iPhone 15 Pro Max | middle rider (1.0×); tilt 21–38° |
| `Study Owner` | iPhone (model id `iPhone19-2`) | looser mount, 1.36–1.70× more shaking; tilt ~31° |

The three riders are the report's authors. In DC2, **one userId = one rider + phone + mount + bike**; they can't be separated. In DC1, `Study Owner` and `01a08c29db47` were the **same person on two phones**, so userIds don't mean the same thing across DC1 and DC2.

### 3.3 DC1 (13 Oct 2026)

Short recordings, one stretch per label, ridden repeatedly. Labels in `labels.csv`.

| Label | Surface | Recordings |
|---|---|---|
| flat | asphalt | 13 |
| poor_pavement | asphalt | 13 |
| gravel | gravel | 14 |
| cobblestone | cobblestone | 12 |
| speed_bump, curb_up, curb_down, manhole, test, empty | not used for surface | 45 |

52 surface recordings, median 12–15 s each, mean speed 9–12 km/h, giving **609 windows**. The weakness: with only **one stretch per surface**, a model can learn to recognise the place instead of the surface.

### 3.4 DC2 (26, 28 and 30 Oct 2026) — the main dataset

Designed to fix DC1's weaknesses: **16 stretches** (4 per class), each ridden **slow, normal and fast** in **both directions**. Labels come from the recording name `<surface>_<stretch>_<speed>`, e.g. `gravel_G2_slow-2026-10-26_11-18-05`.

| Class | Stretches | One rider each (day 1) | All three riders (day 2) |
|---|---|---|---|
| Flat asphalt | A1, A3, A5, A7 | A1, A3, A5 | A7 |
| Rough asphalt (`poor_pavement`) | A2, A4, A6, A8 | A2, A4, A6 | A8 |
| Gravel | G1, G2, G4, G5 | G1, G2, G4 | G5 |
| Cobblestone | C1, C2, C3, C4 | C1, C2, C3 | C4 |

- Median GPS speed per speed class: about **11, 15 and 20 km/h**.
- **143 rides** that give windows, **5,191 windows** of 2 s, 3 riders.
- The four shared day-2 stretches (A7, A8, C4, G5) hold almost **60% of the windows**. C4 alone is ~75% of the cobblestone windows. That is why a second score where every stretch counts equally is reported (section 6).
- **Flat vs rough asphalt is the authors' own assessment** when choosing the stretches, not an independent measurement. There are no rider comfort ratings.

**Data quirks, all handled in code (raw files are never edited):**

| Quirk | Count | Handling |
|---|---|---|
| Typos in names (`cobbleestone`, `medium`) | 4 rides | `NAME_FIXES` in `surface_data.py` |
| Same ride uploaded twice | 7 rides | dropped (same name, rider, file size), so a ride can't be in train and test |
| Empty recordings (0-byte sensor files) | 6 rides | give no windows; `_2`, `_3` names are re-recordings |
| Stretch G3 | 5 rides | excluded by group decision (`EXCLUDED_STRETCHES`) |
| Commutes and test routes | 40 recordings | not named by the pattern, left out of training |

---

## 4. The pipeline, step by step

### 4.1 Loading and labelling

DC1 labels come from `labels.csv`; DC2 labels are parsed from the recording name. Both get the same columns, and the four original labels are grouped into three surfaces in one place:

```python
# src/surface_data.py
SURFACE_MAP = {
    "flat": "asphalt",
    "poor_pavement": "asphalt",
    "gravel": "gravel",
    "cobblestone": "cobblestone",
}

PILOT2_NAME = re.compile(
    r"^(?P<surface>[a-z]+)_(?P<stretch>[a-z]\d+)_(?P<speed_class>[a-z]+)"
    r"(?:_\d+)?"     # optional repeat number, e.g. asphalt_A5_fast_2
    r"-(?P<date>\d{4}-\d\d-\d\d)_(?P<time>\d\d-\d\d-\d\d)",
    re.IGNORECASE,
)

PILOT2_ASPHALT_LABELS = {
    "A1": "flat", "A3": "flat", "A5": "flat", "A7": "flat",
    "A2": "poor_pavement", "A4": "poor_pavement", "A6": "poor_pavement", "A8": "poor_pavement",
}
```

So each window carries two targets: `surface` (3 classes) and `label` (4 classes; flat/poor_pavement inside asphalt).

### 4.2 Preprocessing

`load_recording()` reads the accelerometer, gyroscope and GPS, renames `seconds_elapsed` to `t`, computes the acceleration magnitude, and **cuts 2 s from the start and end** of every ride (pushing off, braking):

```python
# src/surface_data.py
TRIM_S = 2

if trim_s and "acc" in out and len(out["acc"]):
    start = out["acc"].t.iloc[0] + trim_s
    end = out["acc"].t.iloc[-1] - trim_s
    for key in out:
        s = out[key]
        out[key] = s[(s.t >= start) & (s.t <= end)].reset_index(drop=True)
```

No filtering or resampling is applied to the feature pipeline; features are computed directly on the ~100 Hz samples. (The GRU input is resampled onto an exact 100 Hz grid, see 5.3.)

### 4.3 Windowing

Rides are cut into **2 s windows with a 1 s step (50% overlap)**. A window is dropped if it is **slower than 5 km/h** (standing, walking the bike; also dropped when GPS speed is unknown) or has **fewer than 90% of the expected samples**.

```python
# src/windows.py
WINDOW_S = 2.0        # length of one window in seconds
STEP_S = 1.0          # 50% overlap
MIN_SPEED_KMH = 5.0   # windows slower than this are dropped
MIN_FILL = 0.9        # a window needs at least 90% of the samples it should have
FREQ_BANDS = [(0.5, 5), (5, 10), (10, 20), (20, 50)]
```

GPS speed per window is the mean of valid GPS points inside the window, or interpolated at the window's middle if there are none (GPS is ~1 Hz and writes −1 when unknown).

Every window keeps its `uploadId`, `stretch`, `speed_class` and `userId`, which the cross-validation needs to keep rides/stretches/riders apart.

### 4.4 Feature extraction

There are two feature sets.

**(a) The original 17 vibration features** (`windows.py`, used in notebooks 03–09). Computed on the gravity-free `Accelerometer` magnitude plus 2 gyroscope features: mean, std, RMS, peak-to-peak, max, 90th percentile, skewness, kurtosis, std per axis (x, y, z), band energy in 4 frequency bands, gyro std and gyro max. GPS speed is computed but **not** used as a feature in the main model (see 7.1 for why). *In notebook 12 and the figures this set is labelled "current 15 features" / "Earlier 15 features", but it actually has 17 columns.*

**(b) The SQ1 sensor study features** (`sensor_study.py`, notebooks 10–12). To compare sensors fairly, **every fast sensor gets exactly the same feature family**, computed on the raw (`…Uncalibrated`) signals, on the **same windows** as above:

```python
# src/sensor_study.py — the shared family for one ~100 Hz signal in one window
x = x - x.mean()
f = {
    f"{prefix}_std": x.std(),
    f"{prefix}_ptp": x.max() - x.min(),
    f"{prefix}_iqr": q75 - q25,
    f"{prefix}_skew": s.skew(),
    f"{prefix}_kurt": s.kurt(),
    f"{prefix}_jerk": np.diff(x).std() * fs,
}
power = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2 / len(x)
freqs = np.fft.rfftfreq(len(x), d=1 / fs)
for lo, hi in w.FREQ_BANDS:
    band = (freqs >= lo) & (freqs < hi)
    f[f"{prefix}_band_{lo:g}_{hi:g}hz"] = power[band].mean()           # energy per band
    f[f"{prefix}_share_{lo:g}_{hi:g}hz"] = power[band].sum() / total   # share of total: scale-free
f[f"{prefix}_centroid"] = (freqs[used] * power[used]).sum() / total
f[f"{prefix}_peak_hz"] = freqs[used][power[used].argmax()]
```

This 16-feature family is computed on the magnitude of each 3-axis sensor, plus the std of each axis, giving **19 features** each for accelerometer, gyroscope and magnetometer. The slow sensors only give ~2 samples per 2 s window, so they use a 10 s context around the window's middle: **barometer 2 features** (pressure slope, residual wobble), **GPS 4 features** (speed, speed std, speed slope, turn rate).

Design rule: features describe how a signal **changes** inside the window, never its absolute level. Absolute pressure, magnetic field, altitude, position and GPS accuracy are left out, because they identify the place or the phone rather than the surface.

Sensors compared:

| Level 1 (main): physical, raw | Level 2 (secondary): derived by the phone |
|---|---|
| `acc` AccelerometerUncalibrated | `acc_user` Accelerometer (gravity removed) |
| `gyro` GyroscopeUncalibrated | `acc_vh` vertical / horizontal split using Gravity |
| `mag` MagnetometerUncalibrated | `gyro_cal` Gyroscope |
| `baro` Barometer | `mag_cal` Magnetometer |
| `gps` Location (speed, heading) | `orient` Orientation (pitch, roll) |

### 4.5 Evening out per rider (normalisation, RQ3)

On the same road at the same speed, the three setups measure very different amounts of shaking. "Evening out" rescales each rider's features using only that rider's own windows and **no labels**, so an app could do the same:

```python
# src/rider_norm.py
def normalise_features(win, features, by="userId"):
    out = win.copy()
    grouped = win.groupby(by, observed=True)[features]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    out[features] = ((win[features] - mean) / std).fillna(0.0)
    return out
```

In notebook 12, every SQ1 result is computed on two versions: **as recorded** and **evened out**. A sensor only counts as significant if the result holds in both.

---

## 5. Models and why they were chosen

All models plug into the same cross-validation code (they're passed as a function `seed -> untrained model`), so they're tested on exactly the same folds and scored the same way.

### 5.1 Random forest (main model)

```python
# src/model.py
def make_model(seed=0):
    return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                  random_state=seed, n_jobs=-1)
```

Why: works well on small tabular datasets, needs no feature scaling, handles correlated features, and gives feature importances. `class_weight="balanced"` makes errors on the smaller classes (gravel, cobblestone) count as much as asphalt. It is the model used for all SQ1 sensor comparisons, because the question is about the sensors, so the model is kept fixed.

### 5.2 MLP

`StandardScaler` + `MLPClassifier`, 2 hidden layers (64, 32), L2 penalty `alpha=1e-3`, balanced sample weights, softmax output. Added on the supervisor's suggestion to check whether a simple neural network beats the forest on the same features. It is also used as a robustness check in SQ1 ("is it the sensor or the model?").

### 5.3 GRU / LSTM on the raw signal

A single-layer GRU (hidden size 32) reads the raw window (resampled to **200 steps × 6 channels**: accelerometer x/y/z and gyroscope x/y/z), followed by a linear output layer. Trained with Adam (lr 1e-3), 20 epochs, batch 64, class-weighted cross-entropy, channels standardised on the training fold only. Added to test whether the temporal pattern of the shaking holds information that summary features miss.

```python
# src/nn_model.py
class SeqNet(tnn.Module):
    def __init__(self):
        super().__init__()
        rnn = tnn.GRU if cell == "gru" else tnn.LSTM
        self.rnn = rnn(n_channels, hidden, batch_first=True)
        self.out = tnn.Linear(hidden, n_classes)

    def forward(self, x):
        _, h = self.rnn(x)
        if cell == "lstm":
            h = h[0]
        return self.out(h[-1])
```

Practical note: `SEQ_THREADS = 4`, because PyTorch's default (all cores) was ~100× slower for this small network.

### 5.4 Baselines

- **Majority class**: always predict the most common surface (balanced accuracy 0.33).
- **Speed only**: GPS speed as the only feature, to check whether the model just learns "people ride slower on cobblestone".

---

## 6. Evaluation

### 6.1 Cross-validation that never tests on a known road

The key rule: windows from the same group are never in both training and test data. Neighbouring windows overlap and look almost identical, so a random split would inflate the score.

- **DC1:** grouped by **ride**, 5 folds, repeated 5×.
- **DC2 (main):** grouped by **stretch**, **4 folds**, repeated 5× with different groupings. All rides on a stretch (every rider, speed and direction) stay in the same fold, so the model is always tested on a road it has never seen. 4 folds because there are 4 gravel and 4 cobblestone stretches: every test fold gets exactly one of each.

```python
# src/model.py
folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
for train, test in folds.split(X, y, groups=groups):
    assert not set(groups[train]) & set(groups[test])   # no ride/stretch in both
    clf = build(seed).fit(X[train], y[train])
    pred[test] = clf.predict(X[test])
```

- **New rider + new road** (`run_cv_new_rider`): inside each stretch fold, each rider takes a turn as test rider; the model trains only on the *other* riders' windows on the training stretches. A control model trains on a random sample of the **same size** that may include the test rider, so the gap measures the rider effect, not the loss of a third of the training data. 3 repeats.

### 6.2 Scores

- **Balanced accuracy** (main): mean of per-class recall, so each surface counts equally. Chance = 0.33 for 3 surfaces, 0.50 for flat vs rough.
- **Per-class recall**: share of each surface's windows predicted correctly.
- **Per-stretch balanced accuracy** (`stretch_bal_acc`, used in all SQ1 figures): share correct per stretch → mean over stretches per surface → mean over surfaces. Every stretch counts equally, so C4 doesn't dominate cobblestone.

```python
# src/model.py
def balanced_accuracy_equal_groups(y_true, y_pred, groups, classes):
    df = pd.DataFrame({"surface": y_true, "group": groups, "correct": y_true == y_pred})
    per_group = df.groupby(["surface", "group"])["correct"].mean()
    per_surface = per_group.groupby(level="surface").mean()
    return per_surface.reindex(classes).mean()
```

### 6.3 Significance: paired bootstrap over stretches

The main uncertainty is *which roads we happened to ride*, not the random seed. So two sensor sets are compared on the same stretches, and stretches are resampled with replacement **within each surface** (8 asphalt, 4 gravel, 4 cobblestone), 5,000 times. A difference is called significant if the 95% interval excludes 0.

```python
# src/sensor_study.py
for i in range(n_boot):
    sa, sb = [], []
    for idx in blocks.values():                         # one block per surface
        pick = rng.choice(idx, size=len(idx), replace=True)
        sa.append(av[pick].mean())
        sb.append(bv[pick].mean())
    diffs[i] = np.mean(sa) - np.mean(sb)
lo, hi = np.percentile(diffs, [2.5, 97.5])
```

Other SQ1 analyses: single-sensor models, leave-one-sensor-out from all 5, greedy forward selection, and grouped **permutation importance** (all of one sensor's features shuffled together in the test fold, so correlated features can't cover for each other).

### 6.4 Tracking

Notebook 12 logs every model (params, metrics, per-stretch table, feature list) and every bootstrap comparison to **MLflow** (experiment `SQ1 sensor comparison`, local `mlflow.db`), tagged with the git commit. Report figures are also saved as files in `figures/sq1/` so the report doesn't depend on MLflow. Browse with `mlflow ui --backend-store-uri sqlite:///mlflow.db`.

---

## 7. Results

All DC2 numbers: 16 stretches, 5,191 windows, random forest, grouped by stretch, unless stated otherwise.

### 7.1 Model development (notebooks 03–09)

**DC1** (grouped by ride, 609 windows):

| Model | Balanced acc. | Asphalt | Gravel | Cobble |
|---|---|---|---|---|
| Majority baseline | 0.33 | 1.00 | 0.00 | 0.00 |
| Speed only | 0.48 | 0.57 | 0.27 | — |
| Vibration only | 0.75 | 0.67 | 0.68 | 0.90 |
| Vibration + speed | 0.83 | 0.84 | 0.73 | — |
| MLP, vibration | 0.77 | | | |

Speed alone scored well above chance in DC1 because riders went slower on rough surfaces, so speed was a shortcut. DC2's slow/normal/fast design removes that: **speed alone scores 0.29–0.33 in DC2**, at chance. Speed is therefore not used as a feature.

**DC1 was too optimistic.** The same DC2 forest scored three ways:

| Test windows come from | Balanced acc. |
|---|---|
| DC1: other rides on the same single stretch | 0.75 |
| DC2 split by ride: the stretch was seen in training (other direction/speed) | 0.79 |
| DC2 split by stretch: never-seen stretches | **0.65** |

**Model comparison on DC2** (vibration features; "per stretch" = every stretch counts equally):

| Model | Balanced acc. | Per stretch | Asphalt | Gravel | Cobble |
|---|---|---|---|---|---|
| *As recorded* | | | | | |
| Random forest | 0.65 | 0.67 | 0.66 | 0.48 | 0.80 |
| MLP (64, 32) | 0.67 | 0.69 | 0.67 | 0.61 | 0.72 |
| GRU (raw signal) | 0.51 | 0.57 | 0.34 | 0.36 | 0.82 |
| *Evened out per rider* | | | | | |
| Random forest | 0.70 | 0.71 | 0.69 | 0.55 | 0.85 |
| MLP | 0.69 | 0.71 | 0.69 | 0.60 | 0.78 |
| GRU | 0.58 | 0.58 | 0.46 | 0.41 | 0.89 |
| *Without Study Owner (loose mount), 12 stretches, 3 folds* | | | | | |
| Random forest | 0.71 | 0.71 | 0.77 | 0.53 | 0.83 |
| MLP | 0.72 | 0.71 | 0.80 | 0.56 | 0.80 |
| GRU | 0.58 | 0.54 | 0.50 | 0.34 | 0.92 |

Take-aways: MLP and forest tie (differences ≤ 0.02 are ties). The GRU is clearly worse; with 16 stretches there is too little data to learn everything from raw signals. Evening out recovers about what dropping the loose-mount rider gains, without discarding a third of the data.

**Where it goes wrong (forest, as recorded):**

| True label | → asphalt | → gravel | → cobblestone |
|---|---|---|---|
| Flat asphalt | **0.85** | 0.15 | 0.01 |
| Rough asphalt | **0.47** | 0.34 | 0.20 |
| Gravel | 0.44 | **0.49** | 0.07 |
| Cobblestone | 0.10 | 0.10 | **0.80** |

- Rough asphalt and gravel shake about the same, so they're confused both ways. Gravel is the hardest surface.
- Accuracy falls with speed: 0.69 slow, 0.65 normal, 0.58 fast.
- Large spread between stretches of the same surface: C3 1.00, A3 0.97, A1 0.89 vs A4 0.07, G2 0.35, G5 0.44.

**Setup effect.** On the four shared stretches, measured shaking (`acc_std`) relative to the middle rider:

| Stretch | 01a08c29db47 | Study Owner | d39b06f3fa91 |
|---|---|---|---|
| A7 flat asphalt | 0.55 | 1.36 | 1.0 |
| A8 rough asphalt | 0.74 | 1.42 | 1.0 |
| C4 cobblestone | 0.80 | 1.70 | 1.0 |
| G5 gravel | 0.60 | 1.60 | 1.0 |

The pattern holds at all three speeds; riders were within ~2 km/h of each other. It explains failing stretches: A4 (Study Owner, amplified rough asphalt → looks like cobblestone, 7% correct) and G5 (smoother-measuring setups → gravel looks like asphalt).

**DC2 → DC1 transfer** (train on all DC2, test on DC1): balanced accuracy **0.64**. Flat 0.94, poor pavement 0.82 and cobblestone 0.94 transfer well; **gravel only 0.11** (called asphalt 89% of the time).

### 7.2 SQ1: which sensors matter (notebook 12, `figures/sq1/`)

**One sensor at a time** (`1_single_sensor`), per-stretch balanced accuracy:

| Sensor(s) | As recorded | Evened out |
|---|---|---|
| Accelerometer (raw) | **0.70** | **0.76** |
| Gyroscope | 0.55 | 0.54 |
| Magnetometer | 0.54 | 0.57 |
| GPS | 0.38 | 0.34 |
| Barometer | 0.34 | 0.32 |
| Earlier 17-feature set (labelled "15") | 0.67 | 0.71 |

**Drop when one sensor is removed from all 5** (`2_leave_one_out`; positive = the sensor added something unique):

| Removed | As recorded | Evened out | 95% interval (as rec.) | Significant |
|---|---|---|---|---|
| Accelerometer | +0.117 | +0.158 | 0.027 to 0.211 | yes (both) |
| Gyroscope | −0.009 | +0.008 | −0.039 to 0.019 | no |
| Magnetometer | +0.019 | +0.018 | −0.009 to 0.051 | no |
| Barometer | −0.009 | −0.004 | −0.019 to −0.002 | as recorded only: model is slightly *better without* it |
| GPS | −0.005 | +0.001 | −0.067 to 0.034 | no |

**Forward selection** (`3_forward_selection`): accelerometer first in both versions (0.703 / 0.756). Adding more sensors never adds more than +0.012 and the full 5-sensor model ends lower (0.685 / 0.757).

**Permutation importance in the all-5 model** (`4_permutation_importance`, score drop when the sensor is shuffled): accelerometer **0.33 / 0.38**, magnetometer 0.08 / 0.05, GPS 0.04 / 0.05, gyroscope 0.02 / 0.04, barometer ~0.

**Paired bootstrap vs the accelerometer alone** (`5a_vs_accelerometer`, difference A − acc, 95% interval):

| A | As recorded | Evened out |
|---|---|---|
| Gyroscope | −0.155 [−0.283, −0.045] ✱ | −0.217 [−0.332, −0.106] ✱ |
| Magnetometer | −0.158 [−0.271, −0.043] ✱ | −0.183 [−0.289, −0.073] ✱ |
| Barometer | −0.366 [−0.451, −0.270] ✱ | −0.433 [−0.514, −0.342] ✱ |
| GPS | −0.319 [−0.461, −0.186] ✱ | −0.412 [−0.540, −0.268] ✱ |
| Acc + gyro | −0.009 [−0.060, 0.031] | −0.004 [−0.044, 0.034] |
| All 5 | −0.018 [−0.116, 0.065] | −0.000 [−0.032, 0.035] |
| Earlier 17 features | −0.035 [−0.079, 0.008] | −0.045 [−0.088, −0.009] ✱ |

✱ = significant. Every single other sensor is significantly worse than the accelerometer; no combination is significantly better.

**New rider and new road** (`6_new_rider`, the crowdsourcing case):

| Sensor set | As recorded | Evened out |
|---|---|---|
| Accelerometer | 0.66 | **0.76** |
| Acc + gyro | 0.67 | 0.76 |
| All 5 | 0.59 | 0.73 |
| Earlier 17 features | 0.68 | 0.70 |
| Gyroscope | 0.48 | 0.54 |

After evening out, a new rider costs nothing compared with a seen rider on the same amount of data (accelerometer: +0.001, [−0.028, 0.032]). Evened out, the gyroscope (−0.22) and the earlier 17-feature set (−0.05) are significantly worse than the raw accelerometer for a new rider.

**Robustness checks** (notebook 10): with an MLP instead of the forest, accelerometer 0.69 vs gyroscope 0.45 (evened out). Gyroscope with the full family on each axis: 0.56 vs 0.55, no gain. The phone's processed accelerometer (gravity removed) scores 0.69 vs 0.70 for the raw one, so raw is enough. Gravity can be recovered from the raw accelerometer within 1–2° of the phone's own estimate. The magnetometer only senses shaking second-hand (the phone tilting in the earth's field) and finds almost no gravel for a new rider (0.02).

**Road condition: flat vs rough asphalt** (`7_rough_asphalt`, 8 asphalt stretches, chance 0.50):

| Sensor(s) | As recorded | Evened out |
|---|---|---|
| Accelerometer | 0.81 | 0.81 |
| Gyroscope | 0.83 | 0.71 |
| Acc + gyro | 0.81 | 0.83 |
| All 5 | 0.82 | 0.86 |
| Magnetometer | 0.55 | 0.61 |
| Barometer / GPS | 0.47–0.48 | 0.46–0.47 |

Evened out, acc + gyro (+0.020, [0.008, 0.032]) and all 5 (+0.043, [0.008, 0.075]) are significantly better than the accelerometer alone; as recorded they are not. Treat this as a **hint**: it rests on 8 stretches, it doesn't hold in both versions, and it is one of many comparisons.

**SQ1 answer in one sentence:** the accelerometer is the only sensor that carries significant, unique information about surface type; gyroscope, magnetometer, barometer and GPS add nothing measurable on top of it, while for flat vs rough asphalt the gyroscope may help slightly.

### 7.3 RQ3: making riders comparable (notebook 11)

New rider test, raw accelerometer: **0.66 as recorded → 0.76 evened out** (same as a rider the model already knows).

| Way of evening out | New rider score |
|---|---|
| z-score per rider (used) | 0.76 |
| Robust (median / IQR) | 0.77 |
| Divide by rider's median level | 0.76 |
| Divide by rider's calm level (20th percentile) | 0.75 |
| z-score per rider and speed band | 0.75 |
| z-score per ride (no user ID) | 0.47 |
| Scale-free features only, no evening out | 0.52 |
| Nothing | 0.66 |

**Stress test** — what if the rider's statistics come from a one-sided sample, as in an app?

| New rider's known data | z-score | Median level | Calm level | Nothing |
|---|---|---|---|---|
| Fair mix (all DC2) | 0.76 | 0.76 | 0.75 | 0.66 |
| 80% asphalt | 0.73 | 0.75 | 0.72 | 0.66 |
| 80% gravel | 0.72 | 0.77 | 0.74 | 0.66 |
| 80% cobblestone | 0.49 | 0.36 | 0.35 | 0.66 |
| First 2 minutes only | 0.58 | 0.64 | 0.66 | 0.66 |
| First 10 minutes only | 0.65 | 0.55 | 0.62 | 0.66 |

Which method matters less than what data the rider's level is computed from. A workable app rule: use the data as recorded at first, switch to evening out once the rider has enough varied riding.

---

## 8. Not done yet and known problems

### Limitations to state in the report

- **Small sample**: 16 stretches (4 gravel, 4 cobblestone), 3 riders, 2 phone models + 1, all **iPhones**. Results may not hold for Android.
- **Rider, phone, mount and bike are confounded** in DC2 (one userId = all four). We know the setup matters, not which part. DC1 (one person, two phones) is a partial check that hasn't been done.
- **Uncertainty is dominated by the stretches.** `balanced_accuracy_std` in the notebooks (0.00–0.04) only reshuffles the same 16 stretches and understates the uncertainty. Report results as "about 0.70–0.76, with large differences between stretches" and use the bootstrap intervals.
- **Many comparisons, no multiple-testing correction.** About 1 in 20 tests can look significant by chance; borderline results (barometer, flat vs rough gains) should be worded carefully.
- **Flat vs rough labels are the authors' own judgement**, not an independent roughness measurement. There are no rider comfort ratings.
- **Evening out uses all of a rider's windows**, including those in the test fold. No labels are used, so it isn't label leakage, but it assumes the app has already seen a fair mix of that rider's riding; the stress test shows it fails when that's not true.
- **Gravel is weak and doesn't transfer**: 0.48–0.55 recall on DC2, 0.11 on DC1.
- **Unbalanced windows per stretch**: shared day-2 stretches have ~3× the windows; handled with the per-stretch score.
- The GRU wasn't tuned beyond one configuration; "forest on summary features beats GRU on raw signal with this little data" is the honest framing.

### Open work

- **DCI (comfort index)** and "irregularities" (speed bumps, curbs, manholes in DC1) are not analysed and not in the report yet.
- **RQ2 (data validation)** not started; needs recordings of non-normal riding.
- Optional SQ1 checks: lower sampling rate (50 / 25 Hz, for battery), DC2 → DC1 test of the sensor ranking, more asphalt stretches to confirm/reject the gyroscope hint for roughness.
- RQ3 gaps: separating rider vs phone vs bike; a direct "are the riders now comparable?" measure on A7/A8/C4/G5 rather than only the model score; rotating the phone axes into vertical/forward/sideways (phones sat at 10–38°); a concrete rule for when to switch on evening out for a new user; more riders.
- Stretch A4 (7% correct) should be checked against photos or the field log.

### Housekeeping

- Notebook 12's "What this shows" section is empty, and notebooks 06, 07 and 09 end with empty summaries. These are natural places to draft report text.
- Notebook 12, `src/tracking.py`, `src/report_plots.py` and `figures/` are not committed yet (branch `subQ1`).
- The feature set labelled **"current 15 features"** in notebook 12 and **"Earlier 15 features"** in the figures has **17** columns (15 accelerometer + 2 gyroscope). The 13 Nov note also says "13 + 2". Fix the label in `report_plots.NAMES` and re-run, or describe it as 17 features in the text.
- The A/B/C model comparison table (forest vs MLP vs GRU, section 7.1) was run as a script and isn't in a notebook yet.
- Code identifiers still say "pilot"; the report says DC1/DC2.

### Reproducing

```
python src/sync.py                                  # download recordings (needs .env)
# then Run All in notebooks/12_sq1_report_figures.ipynb  → figures/sq1/ + MLflow
mlflow ui --backend-store-uri sqlite:///mlflow.db   # browse every logged model and test
```
