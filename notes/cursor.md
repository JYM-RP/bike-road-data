You are working in an IT University of Copenhagen (ITU) cycling comfort repository (`labels.csv`, `data/raw/recordings.csv`, `data/raw/{uploadId}.zip`, `src/`, and `notebooks/`).
Work with strict token efficiency:
- The schemas and notebook skeletons are already provided in context—do NOT re-read full notebooks or large raw CSVs unless needed.
- Inspect only the relevant `src/` modules (`surface_data.py`, `windows.py`, `route_map.py`, etc.) before writing code.

### Repo & Data Context (Already Known)
- **Data selection:** Make dataset loading configurable, defaulting/starting with `labels = sd.load_pilot2_labels(root, RAW, verbose=False)` (filtered to existing ZIPs, excluding invalid/empty recordings).
- **Sensor ZIP (`{uploadId}.zip`):**
  - `AccelerometerUncalibrated.csv`: `time (int64), seconds_elapsed (float64), z, y, x (float64)` (in `m/s²`, ~100 Hz).
  - `Orientation.csv`: `time (int64), seconds_elapsed (float64), yaw, qx, qz, roll, qw, qy, pitch (float64)`.
  - `Location.csv`: `time (int64), seconds_elapsed (float64), altitude, speedAccuracy, bearingAccuracy, latitude, altitudeAboveMeanSeaLevel, bearing, horizontalAccuracy, verticalAccuracy, longitude, speed (float64)`.
  - Metadata/labels from `sd.load_pilot2_labels(...)` and `data/raw/recordings.csv` (`uploadId`, `userId`, `surface`, `stretch`, `speed_class`, etc.). Note `Annotation.csv` (0.0 KB) is empty.
- **Existing patterns:** Notebooks locate repo root via `labels.csv`, import helpers from `src/`, and `Steven_explore2.ipynb` already implements timestamp deduplication/common-window alignment, quaternion sign-consistency normalization + `Slerp` interpolation onto accelerometer timestamps, and orientation-based vertical axis extraction (`R.apply` vs `R.inv().apply` / sign alignment).

---

### Step 0: Execution Plan & `src/` Check (Do This First)
Inspect only the needed `src/` files and output a concise plan covering:
1. **`src/` & Schema Check:** Summarize `surface_data.py` (`load_pilot2_labels`, `load_recording`, etc.), `windows.py`, and `route_map.py`, plus `Location.csv` speed units (`m/s` vs `km/h`) and how `AccelerometerUncalibrated.csv` + `Orientation.csv` align.
2. **Task 1 Plan (Raw DCI & Speed/User-Detrended `DCI*`):** Specify configurable dataset loading (`sd.load_pilot2_labels(root, RAW, verbose=False)` by default), orientation reorientation of `AccelerometerUncalibrated` using `Orientation` quaternions, `1 g` (`9.81 m/s²`) threshold & 1-second DCI calculation, speed filtering (`< 5 km/h` idle and `> 40 km/h` outlier), Gamma regression / speed & `userId` detrending for `DCI*` scaled to `[0, 1]`, output schema/path, and validation metrics.
3. **Task 2 Plan (OSM Road Segment Aggregation & Map):** Specify OpenStreetMap road/cycleway segment retrieval and map-matching/spatial assignment, multi-user/multi-ride consolidation (preventing single-user/single-ride dominance), color scale/popups, and output map artifact.
4. **Approval Gate:** State clearly that you will pause after Task 1 and wait for my explicit approval before executing Task 2.

---

### Embedded Methodology: Dynamic Comfort Index (DCI) & Detrended `DCI*`
- **Reoriented vertical acceleration:** Use `AccelerometerUncalibrated.csv` and reorient into a gravity/world vertical frame using `Orientation.csv` quaternions (normalizing quaternions, enforcing sign continuity before `Slerp` onto accelerometer timestamps, verifying/aligning vertical sign). Retain vertical acceleration samples exceeding `1 g` (`9.81 m/s²`).
- **Per-second Raw DCI:** For each 1-second bin with `n` qualifying samples `a_i` (`i = 1..n`):
  `DCI = (sqrt((1 / n) * sum(a_i^2)))^(-1)`
  Bounded in `[0, 1]` (higher = smoother/more comfortable; lower = higher vibration).
- **GPS & speed filtering:** Align per-second DCI with `Location.csv` (`latitude`, `longitude`, `speed`). Exclude idle/stationary points (`< 5 km/h`) and extreme speed outliers (`> 40 km/h`) when evaluating comfort.
- **Speed & user-detrended `DCI*`:** Fit a regression model (e.g., Gamma GLM with log link following Jarry et al., 2022 / Argyros et al., 2024) accounting for speed and `userId` (rider/phone effect), extract residuals, and min-max scale residuals to `[0, 1]` as `DCI*`. Handle small-sample edge cases gracefully.

---

### Task 1: Compute Raw DCI and Speed/User-Detrended `DCI*` (Execute First, Then Stop)
- Build clean, modular code in `src/` (plus a concise runner script or notebook if helpful) supporting configurable dataset loading (defaulting to `labels = sd.load_pilot2_labels(root, RAW, verbose=False)`).
- Compute both **Raw DCI** and **Detrended `DCI*`** (speed + `userId`) per second, joined with `uploadId`, `userId`, `surface`, `stretch`, `speed_class`, timestamp, `lat`, `lon`, and `speed_kmh`.
- Save outputs under a dedicated processed directory (e.g., `data/processed/`) without modifying `data/raw/`.
- Provide a validation summary (rides processed/skipped, row counts, filter drop rates, Raw DCI vs `DCI*` distributions across surfaces/stretches/users, and top high/low vibration points).
- **STOP HERE.** Do not start Task 2 until I approve Task 1.

---

### Task 2: Consolidate & Visualize DCI on OpenStreetMap Road Segments (Only After Task 1 Approval)
- Match/aggregate per-second comfort records onto **OpenStreetMap road/cycleway segments** (e.g., via `osmnx` or spatial nearest-edge/segment assignment with caching).
- Consolidate across multiple users and rides cleanly (e.g., balancing across users/rides rather than letting one heavy rider or long ride dominate, while reporting user count, ride count, and observation/segment counts).
- Generate an interactive map (consistent with repo conventions in `maps/`) showing segment-level comfort (Raw DCI and/or `DCI*`), legend, hover/click popups, and clear handling of unmatched/low-coverage segments.
