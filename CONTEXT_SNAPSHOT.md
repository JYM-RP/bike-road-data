# Project Data & Code Snapshot

## 1. Metadata & Labels
### `labels.csv` (rows=97)
- Columns: `['uploadId', 'start_time', 'label']`
| uploadId                             | start_time          | label   |
|:-------------------------------------|:--------------------|:--------|
| e7a4bd3a-7d14-4097-82d4-e716e7764be7 | 2026-10-13 07:46:19 | test    |
| c4c25e8c-fb6f-4cf5-bce6-f5bbecd3ce04 | 2026-10-13 07:56:19 | test    |

### `data/raw/recordings.csv` (rows=107)
- Columns: `['uploadId', 'name', 'userId', 'size', 'downloaded_at']`
| uploadId                             | name                    | userId       |   size | downloaded_at       |
|:-------------------------------------|:------------------------|:-------------|-------:|:--------------------|
| e7a4bd3a-7d14-4097-82d4-e716e7764be7 | 2026-10-13_07-46-19.zip | 6937b83e3fa5 |  52268 | 2026-10-23T14:20:57 |
| c4c25e8c-fb6f-4cf5-bce6-f5bbecd3ce04 | 2026-10-13_07-56-19.zip | Study Owner  | 348383 | 2026-10-23T14:20:59 |

### Label Distribution (filtered)
```
label
gravel           14
flat             13
poor_pavement    13
manhole          13
speed_bump       12
cobblestone      12
curb_down         8
curb_up           7
```

## 2. Inside Sensor Zip (`0652f16d-a978-4cbb-b275-b05257bbf960.zip`)
- **Accelerometer.csv** (`123.2 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'z': 0.062205404022336, 'y': 0.37959874429553747, 'x': 0.00502184675000608}`
- **AccelerometerUncalibrated.csv** (`119.7 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.791880059973831e+18, 'seconds_elapsed': 0.056830810546875, 'z': 9.072976828765869, 'y': 4.206313041687012, 'x': 0.8759785324096679}`
- **Activity.csv** (`0.1 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), activity (str)`
  - Row 0: `{'time': 1791880059974000000, 'seconds_elapsed': 0.057000244140625, 'activity': 'unknown'}`
- **Annotation.csv** (`0.0 KB`): *[EMPTY FILE - DO NOT READ]*
- **Barometer.csv** (`0.9 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), relativeAltitude (float64), pressure (float64)`
  - Row 0: `{'time': 1.791880059402134e+18, 'seconds_elapsed': -0.514865966796875, 'relativeAltitude': 0.0, 'pressure': 1022.9989624023438}`
- **Battery.csv** (`0.7 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), batteryLevel (float64), batteryState (str), lowPowerMode (bool)`
  - Row 0: `{'time': 1791880060922000000, 'seconds_elapsed': 1.004999755859375, 'batteryLevel': 0.75, 'batteryState': 'unplugged', 'lowPowerMode': False}`
- **Compass.csv** (`71.7 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), magneticBearing (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'magneticBearing': 225.395735856287}`
- **Gravity.csv** (`120.0 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'z': 8.983387743255495, 'y': 3.8385353758275507, 'x': 0.8571900261137634}`
- **Gyroscope.csv** (`127.2 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'z': 0.04141326993703842, 'y': 0.057685863226652145, 'x': 0.015045255422592163}`
- **GyroscopeUncalibrated.csv** (`127.2 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'z': 0.04915449768304825, 'y': 0.057312559336423874, 'x': 0.018366755917668343}`
- **Location.csv** (`3.2 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), altitude (float64), speedAccuracy (float64), bearingAccuracy (int64), latitude (float64), altitudeAboveMeanSeaLevel (float64), bearing (float64), horizontalAccuracy (float64), verticalAccuracy (float64), longitude (float64), speed (float64)`
  - Row 0: `{'time': 1.7918800589998917e+18, 'seconds_elapsed': -0.9171083984375, 'altitude': 46.37114806845784, 'speedAccuracy': 1.4341879136272622, 'bearingAccuracy': 180.0, 'latitude': 55.69105597461407, 'altitudeAboveMeanSeaLevel': 10.781147915869951, 'bearing': 251.22259969246136, 'horizontalAccuracy': 14.245954581407807, 'verticalAccuracy': 10.907169095665902, 'longitude': 12.56417571965469, 'speed': 0.19268408393655898}`
- **Magnetometer.csv** (`120.8 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'z': -44.40283203125, 'y': -7.391685485839844, 'x': 7.494504451751709}`
- **MagnetometerUncalibrated.csv** (`121.4 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), z (float64), y (float64), x (float64)`
  - Row 0: `{'time': 1.791880059975439e+18, 'seconds_elapsed': 0.058439208984375, 'z': -419.8328857421875, 'y': 108.79635620117188, 'x': 4.625457763671875}`
- **Metadata.csv** (`0.5 KB`)
  - Schema: `version (int64), device name (str), recording epoch time (int64), recording time (str), recording timezone (str), platform (str), appVersion (float64), device id (str), sensors (str), sampleRateMs (str), standardisation (bool), platform version (str)`
  - Row 0: `{'version': 3, 'device name': 'iPhone 15 Pro Max', 'recording epoch time': 1791880059917, 'recording time': '2026-10-13_08-27-39', 'recording timezone': 'Europe/Copenhagen', 'platform': 'ios', 'appVersion': 1.68, 'device id': 'c4b17196-578f-49e2-a8ad-4e816556a262', 'sensors': 'Accelerometer|Gravity|Gyroscope|Orientation|Magnetometer|Compass|Barometer|Location|Activity|Battery|Annotation|MagnetometerUncalibrated|GyroscopeUncalibrated|AccelerometerUncalibrated', 'sampleRateMs': '10|10|10|10|10|10|0|0|0|1000||10|10|10', 'standardisation': True, 'platform version': '18.7.8'}`
- **Orientation.csv** (`227.8 KB`)
  - Schema: `time (int64), seconds_elapsed (float64), yaw (float64), qx (float64), qz (float64), roll (float64), qw (float64), qy (float64), pitch (float64)`
  - Row 0: `{'time': 1.7918800599713308e+18, 'seconds_elapsed': 0.054330810546875, 'yaw': 0.8219813296498515, 'qx': 0.1642821607289628, 'qz': -0.3997306927103681, 'roll': -0.09513144174194121, 'qw': -0.8934432218836121, 'qy': 0.12241757365457177, 'pitch': -0.4021760450831727}`

## 3. Existing Notebooks Code Skeleton
### `01_explore.ipynb`
```python
# [Cell 3]
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# The notebook runs from the notebooks/ folder, so the repo is one level up
REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW = REPO / "data" / "raw"

print("Repo folder:", REPO)
print("Zips found:", len(list(RAW.glob("*.zip"))))

# [Cell 5]
labels = pd.read_csv(REPO / "labels.csv")
recordings = pd.read_csv(RAW / "recordings.csv")

df = labels.merge(recordings[["uploadId", "name", "userId", "size"]], on="uploadId", how="left")
df = df[~df["label"].isin(["test", "empty"])].reset_index(drop=True)

print("Recordings to use:", len(df))
print("Missing zips:", (~df["uploadId"].apply(lambda u: (RAW / f"{u}.zip").exists())).sum())
df["label"].value_counts()

# [Cell 7]
example_id = df[df["label"] == "gravel"]["uploadId"].iloc[0]

with zipfile.ZipFile(RAW / f"{example_id}.zip") as z:
    for info in z.infolist():
        print(f"{info.file_size / 1000:>8.1f} KB   {info.filename}")

# [Cell 9]
def read_sensor(upload_id, sensor):
    with zipfile.ZipFile(RAW / f"{upload_id}.zip") as z:
        matches = [n for n in z.namelist() if n.lower().startswith(sensor.lower()) and n.endswith(".csv")]
        if not matches:
            raise FileNotFoundError(f"No {sensor} file in {upload_id}")
        with z.open(min(matches, key=len)) as f:
            return pd.read_csv(f)

acc = read_sensor(example_id, "Accelerometer")
print(acc.shape[0], "rows")
acc.head()

# [Cell 12]
def summarise(upload_id):
    a = read_sensor(upload_id, "Accelerometer")
    t = a["seconds_elapsed"]
    duration = t.iloc[-1] - t.iloc[0]
    return pd.Series({"duration_s": duration, "samples": len(a), "rate_hz": (len(a) - 1) / duration})

stats = df["uploadId"].apply(summarise)
df = pd.concat([df, stats], axis=1)

df.groupby("label")[["duration_s", "rate_hz"]].describe().round(1)

# [Cell 14]
df.groupby("userId")["rate_hz"].describe().round(1)

# [Cell 16]
def magnitude(a):
    return np.sqrt(a["x"] ** 2 + a["y"] ** 2 + a["z"] ** 2)

surfaces = ["flat", "gravel", "cobblestone", "poor_pavement"]

fig, axes = plt.subplots(len(surfaces), 1, figsize=(12, 9), sharex=True, sharey=True)
for ax, label in zip(axes, surfaces):
    upload_id = df[df["label"] == label]["uploadId"].iloc[0]
    a = read_sensor(upload_id, "Accelerometer")
    ax.plot(a["seconds_elapsed"], magnitude(a), linewidth=0.5)
    ax.set_title(label, loc="left")
    ax.set_ylabel("m/s²")
axes[-1].set_xlabel("seconds since start")
plt.tight_layout()
plt.show()

# [Cell 19]
events = ["speed_bump", "curb_up", "curb_down", "manhole"]

fig, axes = plt.subplots(len(events), 1, figsize=(12, 9), sharex=True, sharey=True)
for ax, label in zip(axes, events):
    upload_id = df[df["label"] == label]["uploadId"].iloc[0]
    a = read_sensor(upload_id, "Accelerometer")
    ax.plot(a["seconds_elapsed"], magnitude(a), linewidth=0.5)
    ax.set_title(label, loc="left")
    ax.set_ylabel("m/s²")
axes[-1].set_xlabel("seconds since start")
plt.tight_layout()
plt.show()

# [Cell 21]
label = "speed_bump"

ids = df[df["label"] == label]["uploadId"]
fig, axes = plt.subplots(len(ids), 1, figsize=(12, 1.6 * len(ids)), sharey=True)
for ax, upload_id in zip(np.atleast_1d(axes), ids):
    a = read_sensor(upload_id, "Accelerometer")
    ax.plot(a["seconds_elapsed"], magnitude(a), linewidth=0.5)
    ax.set_title(upload_id[:8], loc="left", fontsize=9)
plt.tight_layout()
plt.show()

# [Cell 23]
df["std_magnitude"] = df["uploadId"].apply(lambda u: magnitude(read_sensor(u, "Accelerometer")).std())

order = df.groupby("label")["std_magnitude"].median().sort_values().index
fig, ax = plt.subplots(figsize=(10, 4))
ax.boxplot([df.loc[df["label"] == l, "std_magnitude"] for l in order])
ax.set_xticks(range(1, len(order) + 1), order)
ax.set_ylabel("std of magnitude (m/s²)")
ax.set_title("How much the signal varies, per label", loc="left")
plt.xticks(rotation=30)
plt.tight_layout()
plt.show()

```

### `02_surface_type_setup.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Find the repo root (the folder with labels.csv) and make src/ importable
root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w

RAW = sd.raw_data_dir(root)
print("Repo root:", root)
print("Raw data: ", RAW)

# [Cell 5]
labels = sd.load_surface_labels(root, RAW)
labels[["uploadId", "start_time", "label", "surface", "userId", "zip_exists"]].head(10)

# [Cell 7]
pd.crosstab(labels["label"], labels["surface"], margins=True, margins_name="total")

# [Cell 9]
missing = labels[~labels["zip_exists"]]
print(f"{len(missing)} of {len(labels)} zips missing")
labels = labels[labels["zip_exists"]].reset_index(drop=True)
missing[["uploadId", "label"]]

# [Cell 11]
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

summary = pd.DataFrame([sd.summarise_recording(recs[u]) for u in labels["uploadId"]])
data = pd.concat([labels, summary], axis=1)
data[["label", "surface", "userId", "duration_s", "acc_rate_hz", "gyro_rate_hz", "mean_speed_kmh", "acc_std_mag"]].round(2).head(10)

# [Cell 13]
data.groupby("surface", observed=True).agg(
    recordings=("uploadId", "count"),
    total_seconds=("duration_s", "sum"),
    median_duration_s=("duration_s", "median"),
    acc_rate_hz=("acc_rate_hz", "median"),
    mean_speed_kmh=("mean_speed_kmh", "mean"),
).round(1)

# [Cell 15]
pd.crosstab(data["userId"].fillna("unknown"), data["surface"])

# [Cell 17]
odd = data[(data["duration_s"] < 5) | (data["acc_rate_hz"] < 90) | data["duration_s"].isna()]
print(f"{len(odd)} recordings look odd (durations are after trimming {sd.TRIM_S} s at each end)")
odd[["uploadId", "label", "duration_s", "acc_rate_hz"]]

# [Cell 19]
fig, axes = plt.subplots(len(sd.LABEL_ORDER), 1, figsize=(10, 8), sharex=True, sharey=True)
for ax, lab in zip(axes, sd.LABEL_ORDER):
    rows = data[data["label"] == lab]
    if rows.empty:
        ax.set_title(f"{lab}: no recordings"); continue
    acc = recs[rows.iloc[0]["uploadId"]]["acc"]
    part = acc[acc.t < acc.t.iloc[0] + 10]  # first 10 s (start/end already trimmed when loading)
    ax.plot(part.t - part.t.iloc[0], part.mag, lw=0.6)
    ax.set_title(f"{lab}  ({rows.iloc[0]['surface']})", loc="left", fontsize=10)
    ax.set_ylabel("m/s²")
axes[-1].set_xlabel("seconds")
plt.tight_layout()

# [Cell 21]
fig, ax = plt.subplots(figsize=(8, 4))
colors = {"asphalt": "tab:blue", "gravel": "tab:orange", "cobblestone": "tab:red"}
for i, lab in enumerate(sd.LABEL_ORDER):
    vals = data.loc[data["label"] == lab, "acc_std_mag"]
    surf = sd.SURFACE_MAP[lab]
    ax.scatter(np.full(len(vals), i) + np.random.uniform(-0.1, 0.1, len(vals)), vals,
               color=colors[surf], alpha=0.7, label=surf)
ax.set_xticks(range(len(sd.LABEL_ORDER)), sd.LABEL_ORDER)
ax.set_ylabel("std of acceleration magnitude (m/s²)")
handles, names = ax.get_legend_handles_labels()
ax.legend(dict(zip(names, handles)).values(), dict(zip(names, handles)).keys())
plt.tight_layout()

# [Cell 22]
show = ["acc_std", "acc_kurt", "acc_band_5_10hz", "acc_band_20_50hz", "gyro_std"]
fig, axes = plt.subplots(1, len(show), figsize=(15, 3.5))
for ax, col in zip(axes, show):
    ax.boxplot([win.loc[win["label"] == l, col].dropna() for l in sd.LABEL_ORDER], showfliers=False)
    ax.set_xticks(range(1, 5), sd.LABEL_ORDER, rotation=30)
    ax.set_title(col, fontsize=10)
    if "band" in col:
        ax.set_yscale("log")
plt.tight_layout()

# [Cell 25]
win_all = w.build_window_table(data, recs)
print(f"{len(win_all)} windows from {win_all['uploadId'].nunique()} rides")
win_all[["uploadId", "surface", "window", "t_start", "speed_kmh", "keep", "acc_std", "gyro_std"]].round(2).head(20)

# [Cell 27]
win_all.groupby("surface", observed=True).agg(
    windows=("keep", "size"),
    too_slow=("too_slow", "sum"),
    too_short=("too_short", "sum"),
    kept=("keep", "sum"),
)

# [Cell 29]
win = win_all[win_all["keep"]].reset_index(drop=True)
features = w.feature_columns(win)
print(f"{len(win)} windows, {len(features)} features:")
print(", ".join(features))
pd.crosstab(win["userId"].fillna("unknown"), win["surface"], margins=True, margins_name="total")

# [Cell 31]
win.groupby("surface", observed=True)["speed_kmh"].describe()[["count", "mean", "min", "25%", "50%", "75%", "max"]].round(1)

# [Cell 33]
show = ["acc_std", "acc_ptp", "acc_band_20_50hz", "gyro_std", "speed_kmh"]
surfaces = [s for s in sd.SURFACE_ORDER if s in set(win["surface"])]
fig, axes = plt.subplots(1, len(show), figsize=(15, 3.5))
for ax, col in zip(axes, show):
    ax.boxplot([win.loc[win["surface"] == s, col].dropna() for s in surfaces], showfliers=False)
    ax.set_xticks(range(1, len(surfaces) + 1), surfaces, rotation=30)
    ax.set_title(col, fontsize=10)
    if "band" in col:
        ax.set_yscale("log")
plt.tight_layout()

```

### `03_surface_model.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m

RAW = sd.raw_data_dir(root)

# [Cell 4]
# Same steps as notebook 02: labels -> rides -> windows
labels = sd.load_surface_labels(root, RAW)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

win_all = w.build_window_table(labels, recs)
win = win_all[win_all["keep"]].reset_index(drop=True)

features = w.feature_columns(win)
vibration = [f for f in features if f != "speed_kmh"]

print(f"{len(win)} windows from {win['uploadId'].nunique()} rides (trim {sd.TRIM_S} s, windows {w.WINDOW_S} s)")
win["surface"].value_counts()

# [Cell 7]
results, preds = [], {}
for name, cols, kind in [
    ("baseline (always most common)", vibration, "majority"),
    ("speed only", ["speed_kmh"], "forest"),
    ("vibration only", vibration, "forest"),
    ("vibration + speed", features, "forest"),
]:
    summary, pred = m.evaluate(win, cols, name, model=kind)
    results.append(summary)
    preds[name] = pred

results = pd.concat(results)
results.round(2)

# [Cell 10]
pred = preds["vibration only"]
cm = pd.crosstab(win["surface"], pred, normalize="index").reindex(columns=sd.SURFACE_ORDER, fill_value=0)
cm.round(2)

# [Cell 12]
pd.crosstab(win["label"], pred, normalize="index").reindex(columns=sd.SURFACE_ORDER, fill_value=0).round(2)

# [Cell 14]
rides = m.ride_level(win, pred)
print(f"Rides correct: {rides['correct'].sum()} of {len(rides)} ({rides['correct'].mean():.0%})")
print(f"Windows correct: {(pred == win['surface'].astype(str)).mean():.0%}")
rides[~rides["correct"]].sort_values("label")

# [Cell 16]
CLEAN_PHONE = "d39b06f3fa91"
one_phone = win[win["userId"] == CLEAN_PHONE].reset_index(drop=True)
print(one_phone.groupby("surface", observed=True)["uploadId"].agg(windows="size", rides="nunique"))

phone_check, _ = m.evaluate(one_phone, vibration, "vibration only, one phone",
                            n_splits=min(5, one_phone.groupby("surface", observed=True)["uploadId"].nunique().min()))
pd.concat([results.loc[["vibration only"]], phone_check]).round(2)

# [Cell 18]
imp = m.feature_importance(win, vibration)
fig, ax = plt.subplots(figsize=(7, 5))
imp.sort_values().plot.barh(ax=ax)
ax.set_xlabel("importance (share of the forest's decisions)")
plt.tight_layout()

```

### `04_long_ride_map.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m
import route_map as rm

RAW = sd.raw_data_dir(root)

# [Cell 5]
RIDE = "1fed410c-01f9-4c38-aa2c-3ec06ccb8440"

recordings = pd.read_csv(RAW / "recordings.csv")
match = recordings[(recordings["uploadId"] == RIDE) | recordings["name"].str.contains(RIDE, regex=False, na=False)]
match[["uploadId", "name", "userId", "size"]]

# [Cell 6]
assert len(match) == 1, f"Found {len(match)} rides. Make RIDE more specific so it matches exactly one."
ride = match.iloc[0]
ride_zip = RAW / f"{ride.uploadId}.zip"
print("Ride: ", ride["name"])
print("Phone:", ride["userId"], "" if ride["userId"] in set(recordings["userId"]) else "(new phone)")

# [Cell 8]
labels = sd.load_surface_labels(root, RAW)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
labels = labels[labels["uploadId"] != ride.uploadId].reset_index(drop=True)   # never train on the test ride
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}
train = w.build_window_table(labels, recs)
train = train[train["keep"]].reset_index(drop=True)

FEATURES = [f for f in w.feature_columns(train) if f != "speed_kmh"]
clf = m.train_final(train, FEATURES)
print(f"Trained on {len(train)} pilot windows from {train['uploadId'].nunique()} rides, {len(FEATURES)} features")

# [Cell 10]
STEP_S = 1.0

rec = sd.load_recording(ride_zip)
assert "loc" in rec and "latitude" in rec["loc"].columns, "This ride has no GPS positions, so it can't go on a map."

ride_win = w.windows_for_ride(rec, step_s=STEP_S)
duration = rec["acc"].t.iloc[-1] - rec["acc"].t.iloc[0]
print(f"Ride length: {duration/60:.1f} minutes, {len(ride_win)} windows")
print(f"Kept: {ride_win['keep'].sum()}, dropped as too slow: {ride_win['too_slow'].sum()}, too short: {ride_win['too_short'].sum()}")
print(f"Windows without GPS position: {ride_win['lat'].isna().sum()}")

# [Cell 12]
pilot_max = train["speed_kmh"].max()
kept = ride_win[ride_win["keep"]]
print(f"Pilot speeds: {train['speed_kmh'].min():.1f} to {pilot_max:.1f} km/h")
print(f"This ride:    median {kept['speed_kmh'].median():.1f} km/h, "
      f"{(kept['speed_kmh'] > pilot_max).mean():.0%} of windows faster than anything in the pilot")

# [Cell 14]
pred = m.predict(clf, ride_win[ride_win["keep"]], FEATURES)
pred = pd.concat([pred, ride_win[~ride_win["keep"]]]).sort_values("t_start").reset_index(drop=True)

print("Share of the ride (kept windows) per predicted surface:")
pred.loc[pred["keep"], "predicted"].value_counts(normalize=True).round(2)

# [Cell 16]
t = pred["t_start"] + w.WINDOW_S / 2
fig, axes = plt.subplots(3, 1, figsize=(14, 6), sharex=True, gridspec_kw={"height_ratios": [1, 2, 1.5]})

colors = pred["predicted"].map(rm.SURFACE_COLORS).where(pred["keep"], rm.DROPPED_COLOR).fillna(rm.DROPPED_COLOR)
axes[0].bar(t, 1, width=STEP_S, color=colors)
axes[0].set_yticks([]); axes[0].set_title("predicted surface", loc="left", fontsize=10)

for s, c in rm.SURFACE_COLORS.items():
    if f"prob_{s}" in pred:
        axes[1].plot(t, pred[f"prob_{s}"], color=c, lw=1, label=s)
axes[1].set_ylim(0, 1); axes[1].set_ylabel("likelihood"); axes[1].legend(loc="upper right", fontsize=8)

axes[2].plot(t, pred["speed_kmh"], color="black", lw=1)
axes[2].axhline(pilot_max, color="grey", ls="--", lw=1)
axes[2].text(t.iloc[0], pilot_max, " fastest pilot speed", va="bottom", fontsize=8, color="grey")
axes[2].set_ylabel("km/h"); axes[2].set_xlabel("seconds into the ride")
plt.tight_layout()

# [Cell 18]
fmap = rm.surface_map(pred)
fmap

# [Cell 20]
out = root / "maps" / f"{ride['name'].replace('.zip', '')}.html"
out.parent.mkdir(exist_ok=True)
fmap.save(out)
print("Saved:", out)

# [Cell 21]
import webbrowser
webbrowser.open(out.as_uri())

```

### `05_pilot2_setup.ipynb`
```python
# [Cell 2]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Find the repo root (the folder with labels.csv) and make src/ importable
root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w

RAW = sd.raw_data_dir(root)
print("Raw data:", RAW)
print("Window length:", w.WINDOW_S, "s, step:", w.STEP_S, "s")

# [Cell 4]
labels = sd.load_pilot2_labels(root, RAW)
print("zips missing:", (~labels["zip_exists"]).sum())
labels[["name", "surface", "stretch", "speed_class", "userId"]].head()

# [Cell 6]
pd.crosstab([labels["surface"], labels["stretch"]], labels["speed_class"], margins=True, margins_name="total")

# [Cell 7]
# Who rode which stretch
pd.crosstab(labels["stretch"], labels["userId"])

# [Cell 9]
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

summary = pd.DataFrame([sd.summarise_recording(recs[u]) for u in labels["uploadId"]])
data = pd.concat([labels, summary], axis=1)

empty = data[data["duration_s"].isna()]
print(f"{len(empty)} empty recordings:")
empty[["name", "userId"]]

# [Cell 11]
data.groupby(["surface", "speed_class"], observed=True)["mean_speed_kmh"].median().unstack().round(1)

# [Cell 13]
win_all = w.build_window_table(data, recs)
print(f"{len(win_all)} windows, {win_all['keep'].sum()} kept")
win_all.groupby("surface", observed=True)[["too_slow", "too_short", "keep"]].sum()

# [Cell 14]
win = win_all[win_all["keep"]].reset_index(drop=True)
features = w.feature_columns(win)
print(len(features), "features:", features)

# [Cell 16]
per_stretch = win.groupby(["surface", "stretch"], observed=True).size().rename("windows")
per_stretch.plot.bar(figsize=(10, 3), title="Kept windows per stretch")
plt.ylabel("windows")
plt.tight_layout()
plt.show()
per_stretch.to_frame().T

# [Cell 17]
# Speed per window, by surface and speed class
fig, ax = plt.subplots(figsize=(8, 3.5))
groups = [(s, c) for s in sd.SURFACE_ORDER for c in sd.SPEED_ORDER]
ax.boxplot([win.loc[(win.surface == s) & (win.speed_class == c), "speed_kmh"] for s, c in groups],
           showfliers=False)
ax.set_xticks(range(1, len(groups) + 1), [f"{s}\n{c}" for s, c in groups], fontsize=8)
ax.set_ylabel("GPS speed (km/h)")
ax.set_title("Speed per window")
plt.tight_layout()
plt.show()

```

### `06_mlp.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import pandas as pd

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m
import nn_model as nn

RAW = sd.raw_data_dir(root)

# [Cell 4]
# Same steps as notebooks 02 and 03: labels -> rides -> windows
labels = sd.load_surface_labels(root, RAW)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

win_all = w.build_window_table(labels, recs)
win = win_all[win_all["keep"]].reset_index(drop=True)

features = w.feature_columns(win)
vibration = [f for f in features if f != "speed_kmh"]

print(f"{len(win)} windows from {win['uploadId'].nunique()} rides "
      f"(windows {w.WINDOW_S} s, step {w.STEP_S} s), {len(vibration)} vibration features")

# [Cell 6]
results, preds = [], {}
for name, cols, kind in [
    ("baseline (always most common)", vibration, "majority"),
    ("RF vibration only", vibration, "forest"),
    ("MLP 2 layers, vibration only", vibration, nn.make_mlp((64, 32))),
    ("MLP 3 layers, vibration only", vibration, nn.make_mlp((64, 32, 16))),
    ("RF vibration + speed", features, "forest"),
    ("MLP 2 layers, vibration + speed", features, nn.make_mlp((64, 32))),
]:
    summary, pred = m.evaluate(win, cols, name, model=kind)
    results.append(summary)
    preds[name] = pred

results = pd.concat(results)
results.round(2)

# [Cell 9]
def confusion(pred):
    return (pd.crosstab(win["label"], pred, normalize="index")
              .reindex(columns=sd.SURFACE_ORDER, fill_value=0).round(2))

print("Random forest, vibration only")
display(confusion(preds["RF vibration only"]))
print("MLP 2 layers, vibration only")
display(confusion(preds["MLP 2 layers, vibration only"]))

# [Cell 12]
for name in ["RF vibration only", "MLP 2 layers, vibration only"]:
    rides = m.ride_level(win, preds[name])
    print(f"{name}: {rides['correct'].sum()} of {len(rides)} rides correct ({rides['correct'].mean():.0%})")

```

### `07_pilot2_models.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import pandas as pd

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m
import nn_model as nn

RAW = sd.raw_data_dir(root)

# [Cell 4]
labels = sd.load_pilot2_labels(root, RAW, verbose=False)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

win_all = w.build_window_table(labels, recs)
win = win_all[win_all["keep"]].reset_index(drop=True)

features = w.feature_columns(win)
vibration = [f for f in features if f != "speed_kmh"]

print(f"{len(win)} windows from {win['uploadId'].nunique()} rides on {win['stretch'].nunique()} stretches "
      f"(windows {w.WINDOW_S} s, step {w.STEP_S} s)")

# [Cell 6]
(win.groupby(["surface", "stretch"], observed=True)
    .agg(rides=("uploadId", "nunique"), riders=("userId", "nunique"),
         windows=("window", "size"), median_kmh=("speed_kmh", "median"))
    .round(1).T)

# [Cell 8]
cv = dict(group_col=m.PILOT2_GROUP_COL, n_splits=m.PILOT2_N_SPLITS)

results, preds = [], {}
for name, cols, kind in [
    ("baseline (always most common)", vibration, "majority"),
    ("speed only", ["speed_kmh"], "forest"),
    ("RF vibration only", vibration, "forest"),
    ("MLP 2 layers, vibration only", vibration, nn.make_mlp((64, 32))),
    ("MLP 3 layers, vibration only", vibration, nn.make_mlp((64, 32, 16))),
    ("RF vibration + speed", features, "forest"),
    ("MLP 2 layers, vibration + speed", features, nn.make_mlp((64, 32))),
]:
    summary, pred = m.evaluate(win, cols, name, model=kind, **cv)
    results.append(summary)
    preds[name] = pred

results = pd.concat(results)
results.round(2)

# [Cell 11]
def confusion(pred):
    return (pd.crosstab(win["surface"], pred, normalize="index")
              .reindex(columns=sd.SURFACE_ORDER, fill_value=0).round(2))

print("Random forest, vibration only")
display(confusion(preds["RF vibration only"]))
print("MLP 2 layers, vibration only")
display(confusion(preds["MLP 2 layers, vibration only"]))

# [Cell 13]
def share_correct(pred, by):
    ok = pred == win["surface"].astype(str)
    return ok.groupby(win[by], observed=True).mean()

compare = ["RF vibration only", "MLP 2 layers, vibration only"]
display(pd.DataFrame({n: share_correct(preds[n], "speed_class") for n in compare}).round(2))
display(pd.DataFrame({n: share_correct(preds[n], "stretch") for n in compare}).round(2).T)

# [Cell 16]
for name in compare:
    rides = m.ride_level(win, preds[name])
    print(f"{name}: {rides['correct'].sum()} of {len(rides)} rides correct ({rides['correct'].mean():.0%})")

```

### `08_pilot2_checks.ipynb`
```python
# [Cell 2]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m

RAW = sd.raw_data_dir(root)

# [Cell 3]
# Same steps as notebook 07: names -> rides -> windows
labels = sd.load_pilot2_labels(root, RAW, verbose=False)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

win_all = w.build_window_table(labels, recs)
win = win_all[win_all["keep"]].reset_index(drop=True)

features = w.feature_columns(win)
vibration = [f for f in features if f != "speed_kmh"]
truth = win["surface"].astype(str)

# The shared pilot 2 cross-validation: whole stretches kept together, 4 folds
cv = dict(group_col=m.PILOT2_GROUP_COL, n_splits=m.PILOT2_N_SPLITS)

print(f"{len(win)} windows from {win['uploadId'].nunique()} rides on {win['stretch'].nunique()} stretches "
      f"(windows {w.WINDOW_S} s)")

# [Cell 5]
by_ride, _ = m.evaluate(win, vibration, "RF vibration only, grouped by ride")
by_stretch, pred = m.evaluate(win, vibration, "RF vibration only, grouped by stretch", **cv)
pd.concat([by_ride, by_stretch]).round(2)

# [Cell 7]
per_stretch = pd.DataFrame({"stretch": win["stretch"], "surface": win["surface"],
                            "correct": truth == pred, "predicted": pred})
(per_stretch.groupby("stretch")
    .agg(surface=("surface", "first"), windows=("correct", "size"),
         share_correct=("correct", "mean"), most_predicted=("predicted", lambda p: p.mode()[0]))
    .sort_values(["surface", "stretch"]).round(2))

# [Cell 9]
order = win.groupby("stretch", observed=True)["surface"].first().sort_values().index
colors = {"asphalt": "tab:gray", "gravel": "tab:orange", "cobblestone": "tab:red"}
fig, ax = plt.subplots(figsize=(10, 3.5))
box = ax.boxplot([win.loc[win["stretch"] == s, "acc_std"] for s in order], showfliers=False, patch_artist=True)
for patch, s in zip(box["boxes"], order):
    patch.set_facecolor(colors[win.loc[win["stretch"] == s, "surface"].iloc[0]])
ax.set_xticks(range(1, len(order) + 1), order)
ax.set_ylabel("acc_std")
ax.set_title("Shaking per stretch (grey = asphalt, orange = gravel, red = cobblestone)")
plt.tight_layout()
plt.show()

# [Cell 11]
riders_per_stretch = win.groupby("stretch", observed=True)["userId"].nunique()
day2 = riders_per_stretch[riders_per_stretch == 3].index
print("Day 2 stretches (all three riders):", list(day2))

correct = truth == pred
on_day2 = win["stretch"].isin(day2)
pd.DataFrame({
    "all stretches": correct.groupby(win["userId"]).mean(),
    "day 2 stretches only": correct[on_day2].groupby(win.loc[on_day2, "userId"]).mean(),
    "day 2 windows": on_day2.groupby(win["userId"]).sum(),
}).round(2)

# [Cell 12]
# Day 2, per stretch and rider: does one rider fail on a road where the others succeed?
(correct[on_day2]
    .groupby([win.loc[on_day2, "stretch"], win.loc[on_day2, "userId"]]).mean()
    .unstack().round(2))

# [Cell 14]
labels1 = sd.load_surface_labels(root, RAW)
labels1 = labels1[labels1["zip_exists"]].reset_index(drop=True)
recs1 = {row.uploadId: sd.load_recording(row.zip_path) for row in labels1.itertuples()}
win1 = w.build_window_table(labels1, recs1)
win1 = win1[win1["keep"]].reset_index(drop=True)

clf = m.train_final(win, vibration)
out1 = m.predict(clf, win1, vibration)
pd.DataFrame([m.scores(win1["surface"].astype(str), out1["predicted"], sd.SURFACE_ORDER)],
             index=["pilot 2 -> pilot 1, RF vibration only"]).round(2)

# [Cell 16]
pd.crosstab(win1["label"], out1["predicted"], normalize="index").reindex(columns=sd.SURFACE_ORDER, fill_value=0).round(2)

```

### `09_gru.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

root = Path.cwd()
while not (root / "labels.csv").exists() and root != root.parent:
    root = root.parent
sys.path.insert(0, str(root / "src"))

import surface_data as sd
import windows as w
import model as m
import nn_model as nn
import sequences as sq

RAW = sd.raw_data_dir(root)

# [Cell 4]
labels = sd.load_pilot2_labels(root, RAW, verbose=False)
labels = labels[labels["zip_exists"]].reset_index(drop=True)
recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}

win_all = w.build_window_table(labels, recs)
win = win_all[win_all["keep"]].reset_index(drop=True)
vibration = [f for f in w.feature_columns(win) if f != "speed_kmh"]

print(f"{len(win)} windows from {win['uploadId'].nunique()} rides on {win['stretch'].nunique()} stretches")

# [Cell 6]
X_seq = sq.window_sequences(win, recs)
print("shape (windows, steps, channels):", X_seq.shape)

# [Cell 8]
fig, axes = plt.subplots(3, 1, figsize=(9, 6), sharex=True, sharey=True)
t = np.arange(sq.N_STEPS) / sq.RATE_HZ
for ax, surface in zip(axes, sd.SURFACE_ORDER):
    i = win.index[(win["surface"] == surface) & (win["speed_class"] == "normal")][10]
    ax.plot(t, X_seq[i, :, 2], lw=0.8)
    ax.set_title(f"{surface}  (stretch {win.loc[i, 'stretch']}, {win.loc[i, 'speed_kmh']:.0f} km/h)", fontsize=10)
    ax.set_ylabel("acc z (m/s²)")
axes[-1].set_xlabel("seconds into the window")
plt.tight_layout()

# [Cell 10]
win_seq = win.assign(seq_row=np.arange(len(win)))

test = win_seq["stretch"].isin(["A8", "C3", "G1"])
gru = nn.make_gru(X_seq, verbose=True)(0)
gru.fit(win_seq.loc[~test, ["seq_row"]].to_numpy(), win_seq.loc[~test, "surface"].astype(str))

plt.figure(figsize=(6, 3))
plt.plot(range(1, len(gru.loss_history_) + 1), gru.loss_history_, marker="o")
plt.xlabel("epoch"); plt.ylabel("training loss"); plt.tight_layout()

# [Cell 12]
cv = dict(group_col=m.PILOT2_GROUP_COL, n_splits=m.PILOT2_N_SPLITS)

results, preds = [], {}
for name, data, cols, kind in [
    ("baseline (always most common)", win, vibration, "majority"),
    ("RF vibration only", win, vibration, "forest"),
    ("MLP 2 layers, vibration only", win, vibration, nn.make_mlp()),
    ("GRU raw signal", win_seq, ["seq_row"], nn.make_gru(X_seq)),
]:
    summary, pred = m.evaluate(data, cols, name, model=kind, **cv)
    results.append(summary)
    preds[name] = pred
    print(name, "done")

results = pd.concat(results)
results.round(2)

# [Cell 15]
compare = ["RF vibration only", "MLP 2 layers, vibration only", "GRU raw signal"]
for name in compare:
    print(name)
    display(pd.crosstab(win["surface"], preds[name], normalize="index")
              .reindex(columns=sd.SURFACE_ORDER, fill_value=0).round(2))

# [Cell 17]
def share_correct(pred, by):
    ok = pred == win["surface"].astype(str)
    return ok.groupby(win[by], observed=True).mean()

display(pd.DataFrame({n: share_correct(preds[n], "speed_class") for n in compare}).round(2))
display(pd.DataFrame({n: share_correct(preds[n], "stretch") for n in compare}).round(2).T)

# [Cell 20]
for name in compare:
    rides = m.ride_level(win, preds[name])
    print(f"{name}: {rides['correct'].sum()} of {len(rides)} rides correct ({rides['correct'].mean():.0%})")

```

### `10_mlflow_random_forest_pipeline.ipynb`
```python
# [Cell 3]
%load_ext autoreload
%autoreload 2

from pathlib import Path
import os
import sys

import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             classification_report, ConfusionMatrixDisplay)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

root = Path.cwd().resolve()
while not (root / 'labels.csv').exists() and root != root.parent:
    root = root.parent
if not (root / 'labels.csv').exists():
    raise FileNotFoundError('Run this notebook from the repository or its notebooks/ directory.')

sys.path.insert(0, str(root / 'src'))
import surface_data as sd
import windows as w

# MLflow 3 requires an explicit opt-in for the local file store. It keeps
# this project portable across environments with different MLflow versions.
os.environ.setdefault('MLFLOW_ALLOW_FILE_STORE', 'true')
TRACKING_DIR = root / 'mlruns'
mlflow.set_tracking_uri(TRACKING_DIR.as_uri())
mlflow.set_experiment('bike-surface-classification')
print(f'Repository: {root}')
print(f'MLflow tracking URI: {mlflow.get_tracking_uri()}')

# [Cell 4]
# Load Pilot 2 labels and transform raw sensor recordings into feature windows.
RAW = sd.raw_data_dir(root)
labels = sd.load_pilot2_labels(root, RAW, verbose=False)
labels = labels[labels['zip_exists']].reset_index(drop=True)
if labels.empty:
    raise FileNotFoundError(f'No labelled recording ZIPs found in {RAW}')

recs = {row.uploadId: sd.load_recording(row.zip_path) for row in labels.itertuples()}
windows_all = w.build_window_table(labels, recs)
data = windows_all[windows_all['keep']].reset_index(drop=True)

# Name a feature set below, or provide an explicit CUSTOM_FEATURES list.
all_features = w.feature_columns(data)
FEATURE_SETS = {
    'vibration': [col for col in all_features if col != 'speed_kmh'],
    'vibration_and_speed': all_features,
    'speed_only': ['speed_kmh'],
}
SELECTED_FEATURE_SET = 'vibration'
CUSTOM_FEATURES = None  # Example: ['acc_std', 'acc_ptp', 'gyro_std']
features = CUSTOM_FEATURES or FEATURE_SETS[SELECTED_FEATURE_SET]
unknown_features = sorted(set(features) - set(all_features))
if unknown_features:
    raise ValueError(f'Unknown feature columns: {unknown_features}')

X = data[features]
target = data['surface'].astype(str)
label_encoder = LabelEncoder()
y = pd.Series(label_encoder.fit_transform(target), index=data.index, name='surface_code')
classes = label_encoder.classes_
groups = data['uploadId']

if data.empty or y.nunique() < 2:
    raise ValueError('Need kept windows from at least two surface classes to train a model.')

print(f'{len(data):,} kept windows from {groups.nunique()} rides')
display(data.groupby('surface', observed=True).agg(windows=('window', 'size'), rides=('uploadId', 'nunique')))
print(f'Using {len(features)} features: {features}')

# [Cell 6]
RANDOM_SEED = 42
N_SPLITS = 4  # Pilot 2 has four cobblestone stretches.

# Run one model to iterate quickly, or keep both names to compare them in MLflow.
MODELS_TO_RUN = ['random_forest', 'xgboost']

MODEL_PARAMS = {
    'random_forest': {
        'n_estimators': 300,
        'max_depth': None,
        'min_samples_leaf': 1,
        'max_features': 'sqrt',
        'class_weight': 'balanced',
    },
    'xgboost': {
        'n_estimators': 300,
        'max_depth': 6,
        'learning_rate': 0.05,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
    },
}

def make_pipeline(model_name, params):
    if model_name == 'random_forest':
        classifier = RandomForestClassifier(
            random_state=RANDOM_SEED, n_jobs=-1, **params
        )
    elif model_name == 'xgboost':
        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise ImportError('Install XGBoost with: pip install xgboost') from exc
        classifier = XGBClassifier(
            objective='multi:softprob', eval_metric='mlogloss',
            random_state=RANDOM_SEED, n_jobs=-1, tree_method='hist', **params
        )
    else:
        raise ValueError(f'Unknown model: {model_name}. Add it to make_pipeline().')
    return Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('classifier', classifier),
    ])

MODEL_CONFIGS = {name: make_pipeline(name, MODEL_PARAMS[name]) for name in MODELS_TO_RUN}

# A ride is always wholly in either training or validation. This avoids inflated
# scores from overlapping windows of the same physical ride.
cv = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_SEED)
class_codes = np.arange(len(classes))
assert min(groups[y == label].nunique() for label in class_codes) >= N_SPLITS, (
    'Reduce N_SPLITS: at least one surface has fewer rides than folds.'
)

# [Cell 7]
def evaluate_and_log(model_name, pipeline):
    """Fit grouped out-of-fold predictions, then log a reusable final model."""
    # A NumPy integer buffer keeps the encoded labels numeric for every metric.
    predictions = np.empty(len(X), dtype=int)

    with mlflow.start_run(run_name=model_name):
        mlflow.set_tags({
            'model_family': pipeline.named_steps['classifier'].__class__.__name__,
            'validation_strategy': 'StratifiedGroupKFold by uploadId',
            'data_scope': 'pilot-2 labelled rides',
            'feature_set': SELECTED_FEATURE_SET if CUSTOM_FEATURES is None else 'custom',
        })
        mlflow.log_param('feature_count', len(features))
        mlflow.log_param('features', ', '.join(features))
        mlflow.log_param('cv_folds', N_SPLITS)
        mlflow.log_params({f'model__{key}': value
                           for key, value in pipeline.named_steps['classifier'].get_params().items()
                           if isinstance(value, (str, int, float, bool)) or value is None})

        for fold, (train_idx, valid_idx) in enumerate(cv.split(X, y, groups), start=1):
            train_groups = set(groups.iloc[train_idx])
            valid_groups = set(groups.iloc[valid_idx])
            assert not train_groups & valid_groups, 'A ride leaked across folds.'
            fold_model = clone(pipeline).fit(X.iloc[train_idx], y.iloc[train_idx])
            fold_pred = fold_model.predict(X.iloc[valid_idx])
            predictions[valid_idx] = fold_pred
            mlflow.log_metric(f'fold_{fold}_balanced_accuracy',
                              balanced_accuracy_score(y.iloc[valid_idx], fold_pred))

        # Defensive conversion also handles a function definition left in memory
        # from an earlier notebook version that used an object-typed Series.
        predictions = np.asarray(predictions, dtype=int)
        metrics = {
            'accuracy': accuracy_score(y, predictions),
            'balanced_accuracy': balanced_accuracy_score(y, predictions),
        }
        mlflow.log_metrics(metrics)

        report = pd.DataFrame(classification_report(
            y, predictions, labels=class_codes, target_names=classes,
            output_dict=True, zero_division=0
        )).T
        mlflow.log_dict(report.to_dict(), 'evaluation/classification_report.json')

        fig, ax = plt.subplots(figsize=(6, 5))
        ConfusionMatrixDisplay.from_predictions(
            y, predictions, labels=class_codes, display_labels=classes,
            normalize='true', cmap='Blues', ax=ax
        )
        ax.set_title(f'{model_name}: grouped CV confusion matrix')
        fig.tight_layout()
        mlflow.log_figure(fig, 'evaluation/confusion_matrix.png')
        plt.show()

        final_model = clone(pipeline).fit(X, y)
        importances = pd.Series(
            final_model.named_steps['classifier'].feature_importances_, index=features
        ).sort_values(ascending=False)
        mlflow.log_dict(importances.to_dict(), 'evaluation/feature_importance.json')
        signature = infer_signature(X, final_model.predict(X))
        # MLflow 3 defaults to the stricter skops serializer. scikit-learn
        # random forests contain an internal Tree type that skops deliberately
        # refuses by default, so use cloudpickle for this model created here.
        # Only load this artifact when you trust the MLflow tracking store.
        mlflow.sklearn.log_model(final_model, name='model',
                                serialization_format='cloudpickle',
                                signature=signature, input_example=X.head(5))

        return {
            'model': model_name,
            **metrics,
            'run_id': mlflow.active_run().info.run_id,
            'predictions': predictions,
            'feature_importance': importances,
        }

# [Cell 8]
results = [evaluate_and_log(name, pipeline) for name, pipeline in MODEL_CONFIGS.items()]
results_table = (pd.DataFrame([{key: value for key, value in result.items()
                               if key not in {'predictions', 'feature_importance'}}
                              for result in results])
                 .sort_values('balanced_accuracy', ascending=False))
display(results_table.style.format({'accuracy': '{:.3f}', 'balanced_accuracy': '{:.3f}'}))

# [Cell 9]
# Inspect the fitted baseline. The full model is also stored as an MLflow artifact.
for result in results:
    print(result['model'])
    display(result['feature_importance'].head(15).to_frame('importance'))
print('Open the MLflow UI with:')
print(f'  MLFLOW_ALLOW_FILE_STORE=true mlflow ui --backend-store-uri {TRACKING_DIR}')

```

### `Steven_explore2.ipynb`
```python
# [Cell 2]
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.spatial.transform import Rotation, Slerp

# 与 01_explore.ipynb 保持一致
REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW = REPO / "data" / "raw"

print("Repo folder:", REPO)
print("Zips found:", len(list(RAW.glob("*.zip"))))

# [Cell 4]
labels = pd.read_csv(REPO / "labels.csv")
recordings = pd.read_csv(RAW / "recordings.csv")

df = labels.merge(
    recordings[["uploadId", "name", "userId", "size"]],
    on="uploadId",
    how="left"
)

df = df[~df["label"].isin(["test", "empty"])].reset_index(drop=True)


def read_sensor(upload_id, sensor):
    """直接从某次 recording 的 ZIP 中读取指定 sensor CSV。"""
    zip_path = RAW / f"{upload_id}.zip"

    with zipfile.ZipFile(zip_path) as z:
        matches = [
            name for name in z.namelist()
            if name.lower().startswith(sensor.lower())
            and name.lower().endswith(".csv")
        ]

        if not matches:
            raise FileNotFoundError(f"No {sensor} file in {upload_id}")

        # 避免 Accelerometer 匹配到 AccelerometerUncalibrated
        sensor_file = min(matches, key=len)

        with z.open(sensor_file) as f:
            return pd.read_csv(f)


print("Recordings to use:", len(df))
display(df["label"].value_counts())

# [Cell 6]
SELECTED_LABEL = "speed_bump"
RECORDING_INDEX = 0

available = df.loc[df["label"] == SELECTED_LABEL].reset_index(drop=True)

if available.empty:
    raise ValueError(
        f"No recording found for label={SELECTED_LABEL!r}. "
        f"Available labels: {sorted(df['label'].unique())}"
    )

if RECORDING_INDEX >= len(available):
    raise IndexError(
        f"{SELECTED_LABEL!r} only has {len(available)} recordings; "
        f"RECORDING_INDEX={RECORDING_INDEX} is out of range."
    )

selected = available.iloc[RECORDING_INDEX]
upload_id = selected["uploadId"]

acc = read_sensor(upload_id, "Accelerometer")
gravity = read_sensor(upload_id, "Gravity")
orientation = read_sensor(upload_id, "Orientation")

print("Label:", SELECTED_LABEL)
print("Upload ID:", upload_id)
print("Original name:", selected.get("name", ""))
print("Accelerometer shape:", acc.shape)
print("Gravity shape:", gravity.shape)
print("Orientation shape:", orientation.shape)

print()
print("Accelerometer columns:", acc.columns.tolist())
print("Gravity columns:", gravity.columns.tolist())
print("Orientation columns:", orientation.columns.tolist())

# [Cell 8]
def timestamp_report(sensor_df, time_col="seconds_elapsed"):
    t = pd.to_numeric(sensor_df[time_col], errors="coerce").to_numpy()
    dt = np.diff(t)
    positive_dt = dt[dt > 0]

    if len(positive_dt) == 0:
        raise ValueError("No positive timestamp interval found.")

    median_dt = np.median(positive_dt)

    return pd.Series({
        "rows": len(sensor_df),
        "duration_s": t[-1] - t[0],
        "median_dt_s": median_dt,
        "estimated_fs_hz": 1 / median_dt,
        "duplicate_timestamps": np.sum(dt == 0),
        "backward_timestamps": np.sum(dt < 0),
        "suspicious_gaps": np.sum(dt > 1.5 * median_dt),
        "largest_dt_s": np.max(positive_dt),
    })


display(timestamp_report(acc).to_frame("Accelerometer"))

required_q = {"qx", "qy", "qz", "qw"}
missing_q = required_q.difference(orientation.columns)
if missing_q:
    raise KeyError(f"Orientation is missing quaternion columns: {sorted(missing_q)}")

for name, sensor_df in {
    "Accelerometer": acc,
    "Gravity": gravity,
    "Orientation": orientation,
}.items():
    if sensor_df["seconds_elapsed"].duplicated().any():
        print(f"Warning: {name} has duplicated timestamps; duplicates will be removed before interpolation.")


g_norm_raw = np.sqrt(
    gravity["x"]**2 + gravity["y"]**2 + gravity["z"]**2
)
print("Gravity magnitude summary:")
display(g_norm_raw.describe())

# [Cell 10]
def prepare_unique_time(df_sensor, columns):
    out = df_sensor[["seconds_elapsed", *columns]].copy()
    out["seconds_elapsed"] = pd.to_numeric(out["seconds_elapsed"], errors="coerce")
    out = out.dropna().sort_values("seconds_elapsed")
    out = out.drop_duplicates(subset="seconds_elapsed", keep="first")
    return out.reset_index(drop=True)


acc_clean = prepare_unique_time(acc, ["x", "y", "z"])
g_clean = prepare_unique_time(gravity, ["x", "y", "z"])
q_clean = prepare_unique_time(orientation, ["qx", "qy", "qz", "qw"])

common_start = max(
    acc_clean["seconds_elapsed"].iloc[0],
    g_clean["seconds_elapsed"].iloc[0],
    q_clean["seconds_elapsed"].iloc[0],
)
common_end = min(
    acc_clean["seconds_elapsed"].iloc[-1],
    g_clean["seconds_elapsed"].iloc[-1],
    q_clean["seconds_elapsed"].iloc[-1],
)

aligned = acc_clean[
    acc_clean["seconds_elapsed"].between(common_start, common_end)
].copy().reset_index(drop=True)

t_acc = aligned["seconds_elapsed"].to_numpy()
t_g = g_clean["seconds_elapsed"].to_numpy()
t_q = q_clean["seconds_elapsed"].to_numpy()

# Gravity -> Accelerometer timestamps
for axis in ["x", "y", "z"]:
    aligned[f"g_{axis}"] = np.interp(t_acc, t_g, g_clean[axis].to_numpy())

# Quaternion sign consistency: q and -q represent the same rotation,
# but sign jumps can disturb interpolation.
# copy=True ensures that the NumPy array is writable.
q_values = q_clean[["qx", "qy", "qz", "qw"]].to_numpy(
    dtype=float,
    copy=True,
)

q_norms = np.linalg.norm(q_values, axis=1, keepdims=True)

if np.any(~np.isfinite(q_norms)) or np.any(q_norms <= 1e-12):
    raise ValueError("Orientation contains invalid or zero-length quaternions.")

# Avoid in-place division so the code also works with read-only array views.
q_values = q_values / q_norms

for i in range(1, len(q_values)):
    if np.dot(q_values[i - 1], q_values[i]) < 0:
        q_values[i] *= -1

slerp = Slerp(t_q, Rotation.from_quat(q_values))
rotations = slerp(t_acc)

print(f"Common time range: {common_start:.3f}–{common_end:.3f} s")
print("Aligned samples:", len(aligned))

# [Cell 12]
a_phone = aligned[["x", "y", "z"]].to_numpy(dtype=float)
g_phone = aligned[["g_x", "g_y", "g_z"]].to_numpy(dtype=float)

g_norm = np.linalg.norm(g_phone, axis=1)
valid_gravity = g_norm > 1e-9
if not valid_gravity.all():
    raise ValueError("Gravity contains zero-length vectors.")

g_hat = g_phone / g_norm[:, None]

# Gravity direction projection in phone frame
vertical_projection = np.sum(a_phone * g_hat, axis=1)

# Two common quaternion conventions
world_candidate_apply = rotations.apply(a_phone)
world_candidate_inverse = rotations.inv().apply(a_phone)


def safe_corr(x, y):
    mask = np.isfinite(x) & np.isfinite(y)
    if mask.sum() < 3 or np.std(x[mask]) == 0 or np.std(y[mask]) == 0:
        return np.nan
    return np.corrcoef(x[mask], y[mask])[0, 1]


corr_apply = safe_corr(world_candidate_apply[:, 2], vertical_projection)
corr_inverse = safe_corr(world_candidate_inverse[:, 2], vertical_projection)

if np.nan_to_num(abs(corr_apply)) >= np.nan_to_num(abs(corr_inverse)):
    world_acc = world_candidate_apply
    selected_convention = "R.apply(a_phone)"
    selected_corr = corr_apply
else:
    world_acc = world_candidate_inverse
    selected_convention = "R.inv().apply(a_phone)"
    selected_corr = corr_inverse

# 使 reoriented Z 和重力投影具有相同正负方向
vertical_sign = 1.0 if np.nan_to_num(selected_corr) >= 0 else -1.0
world_acc[:, 2] *= vertical_sign

aligned["world_x"] = world_acc[:, 0]
aligned["world_y"] = world_acc[:, 1]
aligned["world_z"] = world_acc[:, 2]

print("Selected quaternion convention:", selected_convention)
print(f"Correlation before sign alignment: {selected_corr:.5f}")
print("Vertical sign multiplier:", vertical_sign)

# [Cell 14]
time = aligned["seconds_elapsed"].to_numpy()
relative_time = time - time[0]

fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

axes[0].plot(relative_time, aligned["x"], label="phone x", linewidth=0.8)
axes[0].plot(relative_time, aligned["y"], label="phone y", linewidth=0.8)
axes[0].plot(relative_time, aligned["z"], label="phone z", linewidth=0.8)
axes[0].set_title("Accelerometer in phone coordinates", loc="left")
axes[0].set_ylabel("Acceleration [m/s²]")
axes[0].legend(ncols=3)
axes[0].grid(alpha=0.25)

axes[1].plot(relative_time, aligned["world_x"], label="reference x", linewidth=0.8)
axes[1].plot(relative_time, aligned["world_y"], label="reference y", linewidth=0.8)
axes[1].plot(relative_time, aligned["world_z"], label="reference z (vertical-aligned)", linewidth=1.0)
axes[1].set_title(
    f"Reoriented accelerometer using {selected_convention}",
    loc="left"
)
axes[1].set_xlabel("Time since common start [s]")
axes[1].set_ylabel("Acceleration [m/s²]")
axes[1].legend(ncols=3)
axes[1].grid(alpha=0.25)

fig.suptitle(
    f"{SELECTED_LABEL} | {upload_id[:8]}",
    y=1.01,
    fontsize=14
)
plt.tight_layout()
plt.show()

# [Cell 16]
acc_magnitude = np.linalg.norm(a_phone, axis=1)
horizontal_projection = np.sqrt(
    np.maximum(acc_magnitude**2 - vertical_projection**2, 0)
)

aligned["acc_magnitude"] = acc_magnitude
aligned["vertical_projection"] = vertical_projection
aligned["horizontal_projection"] = horizontal_projection

# 如果方法 A 的 world_z 已做过符号调整，两者应具有相同方向
comparison_corr = safe_corr(
    aligned["world_z"].to_numpy(),
    aligned["vertical_projection"].to_numpy()
)
comparison_mae = np.mean(np.abs(
    aligned["world_z"].to_numpy()
    - aligned["vertical_projection"].to_numpy()
))

print(f"Correlation: world_z vs gravity projection = {comparison_corr:.5f}")
print(f"MAE: world_z vs gravity projection = {comparison_mae:.5f} m/s²")

# [Cell 18]
fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

axes[0].plot(
    relative_time,
    aligned["vertical_projection"],
    label="vertical projection",
    linewidth=1.0
)
axes[0].plot(
    relative_time,
    aligned["horizontal_projection"],
    label="horizontal magnitude",
    linewidth=0.9,
    alpha=0.85
)
axes[0].set_title("Accelerometer projected using the gravity direction", loc="left")
axes[0].set_ylabel("Acceleration [m/s²]")
axes[0].legend()
axes[0].grid(alpha=0.25)

axes[1].plot(
    relative_time,
    aligned["vertical_projection"],
    label="gravity-projected vertical",
    linewidth=1.2
)
axes[1].plot(
    relative_time,
    aligned["world_z"],
    label="reoriented reference z",
    linewidth=0.9,
    alpha=0.75
)
axes[1].set_title(
    f"Vertical-method comparison | correlation={comparison_corr:.4f}",
    loc="left"
)
axes[1].set_xlabel("Time since common start [s]")
axes[1].set_ylabel("Acceleration [m/s²]")
axes[1].legend()
axes[1].grid(alpha=0.25)

fig.suptitle(
    f"{SELECTED_LABEL} | {upload_id[:8]}",
    y=1.01,
    fontsize=14
)
plt.tight_layout()
plt.show()

# [Cell 20]
ZOOM_START = 0.0
ZOOM_END = min(5.0, relative_time[-1])

zoom_mask = (relative_time >= ZOOM_START) & (relative_time <= ZOOM_END)

fig, ax = plt.subplots(figsize=(14, 5))
ax.plot(
    relative_time[zoom_mask],
    aligned.loc[zoom_mask, "vertical_projection"],
    label="gravity-projected vertical",
    linewidth=1.3
)
ax.plot(
    relative_time[zoom_mask],
    aligned.loc[zoom_mask, "world_z"],
    label="reoriented reference z",
    linewidth=1.0,
    alpha=0.75
)
ax.set_title(
    f"Zoomed vertical acceleration: {ZOOM_START:.2f}–{ZOOM_END:.2f} s",
    loc="left"
)
ax.set_xlabel("Time since common start [s]")
ax.set_ylabel("Acceleration [m/s²]")
ax.legend()
ax.grid(alpha=0.25)
plt.tight_layout()
plt.show()

# [Cell 22]
SAVE_ALIGNED_CSV = False

if SAVE_ALIGNED_CSV:
    output_path = REPO / f"aligned_{SELECTED_LABEL}_{upload_id[:8]}.csv"
    aligned.to_csv(output_path, index=False)
    print("Saved:", output_path)
else:
    print("SAVE_ALIGNED_CSV=False; no CSV was written.")

```

### `steven_exploring_reorientation_projection.ipynb`
```python
# [Cell 2]
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.spatial.transform import Rotation, Slerp

# 与 01_explore.ipynb 保持一致
REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW = REPO / "data" / "raw"

print("Repo folder:", REPO)
print("Zips found:", len(list(RAW.glob("*.zip"))))

# [Cell 4]
labels = pd.read_csv(REPO / "labels.csv")
recordings = pd.read_csv(RAW / "recordings.csv")

df = labels.merge(
    recordings[["uploadId", "name", "userId", "size"]],
    on="uploadId",
    how="left"
)

df = df[~df["label"].isin(["test", "empty"])].reset_index(drop=True)


def read_sensor(upload_id, sensor):
    """直接从某次 recording 的 ZIP 中读取指定 sensor CSV。"""
    zip_path = RAW / f"{upload_id}.zip"

    with zipfile.ZipFile(zip_path) as z:
        matches = [
            name for name in z.namelist()
            if name.lower().startswith(sensor.lower())
            and name.lower().endswith(".csv")
        ]

        if not matches:
            raise FileNotFoundError(f"No {sensor} file in {upload_id}")

        # 避免 Accelerometer 匹配到 AccelerometerUncalibrated
        sensor_file = min(matches, key=len)

        with z.open(sensor_file) as f:
            return pd.read_csv(f)


print("Recordings to use:", len(df))
display(df["label"].value_counts())

# [Cell 6]
SELECTED_LABEL = "speed_bump"
RECORDING_INDEX = 0

available = df.loc[df["label"] == SELECTED_LABEL].reset_index(drop=True)

if available.empty:
    raise ValueError(
        f"No recording found for label={SELECTED_LABEL!r}. "
        f"Available labels: {sorted(df['label'].unique())}"
    )

if RECORDING_INDEX >= len(available):
    raise IndexError(
        f"{SELECTED_LABEL!r} only has {len(available)} recordings; "
        f"RECORDING_INDEX={RECORDING_INDEX} is out of range."
    )

selected = available.iloc[RECORDING_INDEX]
upload_id = selected["uploadId"]

acc = read_sensor(upload_id, "Accelerometer")
gravity = read_sensor(upload_id, "Gravity")
orientation = read_sensor(upload_id, "Orientation")

print("Label:", SELECTED_LABEL)
print("Upload ID:", upload_id)
print("Original name:", selected.get("name", ""))
print("Accelerometer shape:", acc.shape)
print("Gravity shape:", gravity.shape)
print("Orientation shape:", orientation.shape)

print()
print("Accelerometer columns:", acc.columns.tolist())
print("Gravity columns:", gravity.columns.tolist())
print("Orientation columns:", orientation.columns.tolist())

# [Cell 8]
def timestamp_report(sensor_df, time_col="seconds_elapsed"):
    t = pd.to_numeric(sensor_df[time_col], errors="coerce").to_numpy()
    dt = np.diff(t)
    positive_dt = dt[dt > 0]

    if len(positive_dt) == 0:
        raise ValueError("No positive timestamp interval found.")

    median_dt = np.median(positive_dt)

    return pd.Series({
        "rows": len(sensor_df),
        "duration_s": t[-1] - t[0],
        "median_dt_s": median_dt,
        "estimated_fs_hz": 1 / median_dt,
        "duplicate_timestamps": np.sum(dt == 0),
        "backward_timestamps": np.sum(dt < 0),
        "suspicious_gaps": np.sum(dt > 1.5 * median_dt),
        "largest_dt_s": np.max(positive_dt),
    })


display(timestamp_report(acc).to_frame("Accelerometer"))

required_q = {"qx", "qy", "qz", "qw"}
missing_q = required_q.difference(orientation.columns)
if missing_q:
    raise KeyError(f"Orientation is missing quaternion columns: {sorted(missing_q)}")

for name, sensor_df in {
    "Accelerometer": acc,
    "Gravity": gravity,
    "Orientation": orientation,
}.items():
    if sensor_df["seconds_elapsed"].duplicated().any():
        print(f"Warning: {name} has duplicated timestamps; duplicates will be removed before interpolation.")


g_norm_raw = np.sqrt(
    gravity["x"]**2 + gravity["y"]**2 + gravity["z"]**2
)
print("Gravity magnitude summary:")
display(g_norm_raw.describe())

# [Cell 10]
def prepare_unique_time(df_sensor, columns):
    out = df_sensor[["seconds_elapsed", *columns]].copy()
    out["seconds_elapsed"] = pd.to_numeric(out["seconds_elapsed"], errors="coerce")
    out = out.dropna().sort_values("seconds_elapsed")
    out = out.drop_duplicates(subset="seconds_elapsed", keep="first")
    return out.reset_index(drop=True)


acc_clean = prepare_unique_time(acc, ["x", "y", "z"])
g_clean = prepare_unique_time(gravity, ["x", "y", "z"])
q_clean = prepare_unique_time(orientation, ["qx", "qy", "qz", "qw"])

common_start = max(
    acc_clean["seconds_elapsed"].iloc[0],
    g_clean["seconds_elapsed"].iloc[0],
    q_clean["seconds_elapsed"].iloc[0],
)
common_end = min(
    acc_clean["seconds_elapsed"].iloc[-1],
    g_clean["seconds_elapsed"].iloc[-1],
    q_clean["seconds_elapsed"].iloc[-1],
)

aligned = acc_clean[
    acc_clean["seconds_elapsed"].between(common_start, common_end)
].copy().reset_index(drop=True)

t_acc = aligned["seconds_elapsed"].to_numpy()
t_g = g_clean["seconds_elapsed"].to_numpy()
t_q = q_clean["seconds_elapsed"].to_numpy()

# Gravity -> Accelerometer timestamps
for axis in ["x", "y", "z"]:
    aligned[f"g_{axis}"] = np.interp(t_acc, t_g, g_clean[axis].to_numpy())

# Quaternion sign consistency: q and -q represent the same rotation,
# but sign jumps can disturb interpolation.
q_values = q_clean[["qx", "qy", "qz", "qw"]].to_numpy(dtype=float)
q_values /= np.linalg.norm(q_values, axis=1, keepdims=True)

for i in range(1, len(q_values)):
    if np.dot(q_values[i - 1], q_values[i]) < 0:
        q_values[i] *= -1

slerp = Slerp(t_q, Rotation.from_quat(q_values))
rotations = slerp(t_acc)

print(f"Common time range: {common_start:.3f}–{common_end:.3f} s")
print("Aligned samples:", len(aligned))

# [Cell 12]
a_phone = aligned[["x", "y", "z"]].to_numpy(dtype=float)
g_phone = aligned[["g_x", "g_y", "g_z"]].to_numpy(dtype=float)

g_norm = np.linalg.norm(g_phone, axis=1)
valid_gravity = g_norm > 1e-9
if not valid_gravity.all():
    raise ValueError("Gravity contains zero-length vectors.")

g_hat = g_phone / g_norm[:, None]

# Gravity direction projection in phone frame
vertical_projection = np.sum(a_phone * g_hat, axis=1)

# Two common quaternion conventions
world_candidate_apply = rotations.apply(a_phone)
world_candidate_inverse = rotations.inv().apply(a_phone)


def safe_corr(x, y):
    mask = np.isfinite(x) & np.isfinite(y)
    if mask.sum() < 3 or np.std(x[mask]) == 0 or np.std(y[mask]) == 0:
        return np.nan
    return np.corrcoef(x[mask], y[mask])[0, 1]


corr_apply = safe_corr(world_candidate_apply[:, 2], vertical_projection)
corr_inverse = safe_corr(world_candidate_inverse[:, 2], vertical_projection)

if np.nan_to_num(abs(corr_apply)) >= np.nan_to_num(abs(corr_inverse)):
    world_acc = world_candidate_apply
    selected_convention = "R.apply(a_phone)"
    selected_corr = corr_apply
else:
    world_acc = world_candidate_inverse
    selected_convention = "R.inv().apply(a_phone)"
    selected_corr = corr_inverse

# 使 reoriented Z 和重力投影具有相同正负方向
vertical_sign = 1.0 if np.nan_to_num(selected_corr) >= 0 else -1.0
world_acc[:, 2] *= vertical_sign

aligned["world_x"] = world_acc[:, 0]
aligned["world_y"] = world_acc[:, 1]
aligned["world_z"] = world_acc[:, 2]

print("Selected quaternion convention:", selected_convention)
print(f"Correlation before sign alignment: {selected_corr:.5f}")
print("Vertical sign multiplier:", vertical_sign)

# [Cell 14]
time = aligned["seconds_elapsed"].to_numpy()
relative_time = time - time[0]

fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

axes[0].plot(relative_time, aligned["x"], label="phone x", linewidth=0.8)
axes[0].plot(relative_time, aligned["y"], label="phone y", linewidth=0.8)
axes[0].plot(relative_time, aligned["z"], label="phone z", linewidth=0.8)
axes[0].set_title("Accelerometer in phone coordinates", loc="left")
axes[0].set_ylabel("Acceleration [m/s²]")
axes[0].legend(ncols=3)
axes[0].grid(alpha=0.25)

axes[1].plot(relative_time, aligned["world_x"], label="reference x", linewidth=0.8)
axes[1].plot(relative_time, aligned["world_y"], label="reference y", linewidth=0.8)
axes[1].plot(relative_time, aligned["world_z"], label="reference z (vertical-aligned)", linewidth=1.0)
axes[1].set_title(
    f"Reoriented accelerometer using {selected_convention}",
    loc="left"
)
axes[1].set_xlabel("Time since common start [s]")
axes[1].set_ylabel("Acceleration [m/s²]")
axes[1].legend(ncols=3)
axes[1].grid(alpha=0.25)

fig.suptitle(
    f"{SELECTED_LABEL} | {upload_id[:8]}",
    y=1.01,
    fontsize=14
)
plt.tight_layout()
plt.show()

# [Cell 16]
acc_magnitude = np.linalg.norm(a_phone, axis=1)
horizontal_projection = np.sqrt(
    np.maximum(acc_magnitude**2 - vertical_projection**2, 0)
)

aligned["acc_magnitude"] = acc_magnitude
aligned["vertical_projection"] = vertical_projection
aligned["horizontal_projection"] = horizontal_projection

# 如果方法 A 的 world_z 已做过符号调整，两者应具有相同方向
comparison_corr = safe_corr(
    aligned["world_z"].to_numpy(),
    aligned["vertical_projection"].to_numpy()
)
comparison_mae = np.mean(np.abs(
    aligned["world_z"].to_numpy()
    - aligned["vertical_projection"].to_numpy()
))

print(f"Correlation: world_z vs gravity projection = {comparison_corr:.5f}")
print(f"MAE: world_z vs gravity projection = {comparison_mae:.5f} m/s²")

# [Cell 18]
fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

axes[0].plot(
    relative_time,
    aligned["vertical_projection"],
    label="vertical projection",
    linewidth=1.0
)
axes[0].plot(
    relative_time,
    aligned["horizontal_projection"],
    label="horizontal magnitude",
    linewidth=0.9,
    alpha=0.85
)
axes[0].set_title("Accelerometer projected using the gravity direction", loc="left")
axes[0].set_ylabel("Acceleration [m/s²]")
axes[0].legend()
axes[0].grid(alpha=0.25)

axes[1].plot(
    relative_time,
    aligned["vertical_projection"],
    label="gravity-projected vertical",
    linewidth=1.2
)
axes[1].plot(
    relative_time,
    aligned["world_z"],
    label="reoriented reference z",
    linewidth=0.9,
    alpha=0.75
)
axes[1].set_title(
    f"Vertical-method comparison | correlation={comparison_corr:.4f}",
    loc="left"
)
axes[1].set_xlabel("Time since common start [s]")
axes[1].set_ylabel("Acceleration [m/s²]")
axes[1].legend()
axes[1].grid(alpha=0.25)

fig.suptitle(
    f"{SELECTED_LABEL} | {upload_id[:8]}",
    y=1.01,
    fontsize=14
)
plt.tight_layout()
plt.show()

# [Cell 20]
ZOOM_START = 0.0
ZOOM_END = min(5.0, relative_time[-1])

zoom_mask = (relative_time >= ZOOM_START) & (relative_time <= ZOOM_END)

fig, ax = plt.subplots(figsize=(14, 5))
ax.plot(
    relative_time[zoom_mask],
    aligned.loc[zoom_mask, "vertical_projection"],
    label="gravity-projected vertical",
    linewidth=1.3
)
ax.plot(
    relative_time[zoom_mask],
    aligned.loc[zoom_mask, "world_z"],
    label="reoriented reference z",
    linewidth=1.0,
    alpha=0.75
)
ax.set_title(
    f"Zoomed vertical acceleration: {ZOOM_START:.2f}–{ZOOM_END:.2f} s",
    loc="left"
)
ax.set_xlabel("Time since common start [s]")
ax.set_ylabel("Acceleration [m/s²]")
ax.legend()
ax.grid(alpha=0.25)
plt.tight_layout()
plt.show()

# [Cell 22]
SAVE_ALIGNED_CSV = False

if SAVE_ALIGNED_CSV:
    output_path = REPO / f"aligned_{SELECTED_LABEL}_{upload_id[:8]}.csv"
    aligned.to_csv(output_path, index=False)
    print("Saved:", output_path)
else:
    print("SAVE_ALIGNED_CSV=False; no CSV was written.")

```

