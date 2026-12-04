# Dynamic Comfort Index (DCI) Methodology Specification

The **Dynamic Comfort Index (DCI)** is a quantitative indicator of cycling ride comfort derived from vertical acceleration and GPS speed (`Bíl et al., 2015`; `Jarry et al., 2022`; `Argyros et al., 2024`). It maps high-frequency vertical vibrations onto a bounded **`[0, 1]` scale**, where **higher values closer to `1.0` represent smoother, more comfortable surfaces**, and **lower values closer to `0.0` represent rougher surfaces or severe bumps**.

This document defines both **Raw DCI** (per-second surface vibration comfort) and **Detrended `DCI*`** (speed- and rider-adjusted comfort), making it directly usable as a target variable, feature, or evaluation metric in machine learning and spatial modeling workflows.

---

## 1. Required Inputs

1. **Gravity-aligned vertical acceleration** (from the IMU Reorientation pipeline):
   * `t` (`float64`): elapsed time in seconds
   * `a_vert_g` (`float64`): vertical acceleration expressed in **$g$-units** ($a_{\text{vert, m/s}^2} / 9.81$), containing both static gravity ($\approx 1.0\,g$) and dynamic vertical vibration
2. **GPS telemetry (`Location.csv`)**:
   * `seconds_elapsed` (`float64`): elapsed time in seconds
   * `latitude`, `longitude` (`float64`): WGS84 coordinates
   * `speed` (`float64`): ground speed in $\text{m/s}$ (converted to $\text{km/h}$ via $\text{speed\_kmh} = \text{speed\_ms} \times 3.6$)
3. **Ride metadata**:
   * `uploadId`: unique recording identifier
   * `userId`: rider / device identifier

---

## 2. Step-by-Step Computation

### Step 1: Per-Second Raw DCI (`dci_raw`)
Partition each recording into consecutive, non-overlapping **1-second windows** (`BIN_S = 1.0`):

1. **Gravity threshold filtering:** Within each 1-second window $k$, retain only vertical acceleration samples whose magnitude exceeds the $1.0\,g$ static gravity threshold:
   $$S_k = \left\{ |a_{\text{vert}, g}(t)| \;:\; t \in [t_k, t_k + 1.0\text{ s}) \;\text{ and }\; |a_{\text{vert}, g}(t)| > 1.0 \right\}$$
2. **Inverse RMS formula (`Bíl et al., 2015`):**
   * When $n_k = |S_k| > 0$:
     $$\text{DCI}_{\text{raw}, k} = \left( \sqrt{\frac{1}{n_k} \sum_{a_i \in S_k} a_i^2} \right)^{-1}$$
   * When $n_k = 0$ (no sample exceeded $1.0\,g$ during that second):
     $$\text{DCI}_{\text{raw}, k} = 1.0$$
3. **Scale interpretation:**
   * Because every qualifying sample satisfies $|a_i| > 1.0\,g$, the root-mean-square satisfies $\text{RMS} > 1.0\,g$, naturally bounding $\text{DCI}_{\text{raw}, k} \in (0, 1]$.
   * **Smooth asphalt:** $\text{RMS} \approx 1.02\text{–}1.15\,g \implies \text{DCI}_{\text{raw}} \approx \mathbf{0.87\text{–}0.98}$
   * **Moderate roughness / gravel:** $\text{RMS} \approx 1.30\text{–}2.00\,g \implies \text{DCI}_{\text{raw}} \approx \mathbf{0.50\text{–}0.77}$
   * **Rough cobblestone / heavy impacts:** $\text{RMS} > 2.50\,g \implies \text{DCI}_{\text{raw}} < \mathbf{0.40}$

---

### Step 2: GPS Alignment & Speed Filtering
1. **Bin-center interpolation:** Interpolate `latitude`, `longitude`, and `speed_ms` onto the midpoint of each 1-second bin (`t_sec + 0.5`). Mark values as missing (`NaN`) if the bin midpoint lies more than $1.5\,\text{s}$ outside valid GPS timestamps.
2. **Cycling speed bounds (`Jarry et al., 2022`; `Argyros et al., 2024`):**
   * Exclude stationary / walking / push-off intervals: `speed_kmh < 5.0`
   * Exclude extreme GPS speed spikes: `speed_kmh > 40.0`
   * Exclude seconds with missing speed (`speed_kmh` is `NaN`)
   * Retain observations with $5.0 \le \text{speed\_kmh} \le 40.0$ for comfort analysis and detrending.

---

### Step 3: Speed & Rider Detrending $\to$ `DCI*` (`dci_star`)
Higher cycling speeds amplify vertical acceleration on any surface, and different riders, bicycles, and phone mounts (`userId`) introduce systematic baseline shifts. Following `Jarry et al. (2022)` and `Argyros et al. (2024)`, compute a detrended comfort index **`DCI*`** across kept 1-second observations:

1. **Gamma GLM with log link:** Fit a Generalized Linear Model predicting $\text{DCI}_{\text{raw}}$ (clipped at a small positive lower bound such as $10^{-6}$ for Gamma domain validity) from cycling speed and rider/device identity:
   $$\log\big(\mathbb{E}[\text{DCI}_{\text{raw}}]\big) = \beta_0 + \beta_1 \cdot \text{speed\_kmh} + \gamma_{\text{userId}}$$
   * *Hierarchical fallbacks for small subsets:*
     1. `dci_raw ~ speed_kmh + C(userId)` (when $\ge 2$ riders and $\ge 10$ observations)
     2. `dci_raw ~ speed_kmh` (when $\ge 5$ observations)
     3. `dci_raw ~ 1` (intercept-only fallback)
2. **Residual extraction & `[0, 1]` normalization:**
   * Compute raw residual $r_k = \text{DCI}_{\text{raw}, k} - \widehat{\text{DCI}}_{\text{raw}, k}$.
   * Apply min-max scaling across the evaluation dataset:
     $$\text{DCI}^*_k = \frac{r_k - \min(r)}{\max(r) - \min(r)} \in [0, 1]$$
   * **Interpretation:** $\text{DCI}^*_k$ closer to `1.0` indicates a smoother surface than expected for that rider and speed; values closer to `0.0` indicate rougher conditions.

---

## 3. Output Schema & Usage Notes for Downstream ML Tasks

### Per-Second Output Table (`data/processed/`)
| Column | Type | Description |
| :--- | :--- | :--- |
| `uploadId`, `userId` | `str` | Recording and rider/device identifiers |
| `t_sec` | `float64` | Start timestamp of the 1-second window ($\text{s}$) |
| `dci_raw` | `float64` | Raw Dynamic Comfort Index in `[0, 1]` (`1.0` = smoothest) |
| `dci_star` | `float64` | Speed- and rider-detrended comfort index in `[0, 1]` (`1.0` = smoothest) |
| `dci_residual` | `float64` | Unscaled Gamma GLM residual ($\text{DCI}_{\text{raw}} - \widehat{\text{DCI}}_{\text{raw}}$) |
| `rms_exceed_g` | `float64` | RMS of vertical acceleration samples exceeding $1.0\,g$ (in $g$-units) |
| `n_samples` | `int` | Total accelerometer samples in the 1-second bin |
| `n_exceed` | `int` | Number of samples exceeding $1.0\,g$ in the 1-second bin |
| `speed_kmh` | `float64` | Interpolated GPS speed ($\text{km/h}$) |
| `latitude`, `longitude` | `float64` | Interpolated WGS84 coordinates |

### Best Practices for Colleagues Using DCI in ML & Spatial Pipelines
* **Choosing `dci_raw` vs. `dci_star`:**
  * Use **`dci_raw`** when analyzing physical vibration exposure or comparing runs recorded at controlled speeds on the same setup.
  * Use **`dci_star`** when pooling multi-user, free-speed rides or aggregating comfort onto road/cycleway maps so speed differences and rider/bike stiffness do not bias surface ratings.
* **Preventing data leakage in ML:** When using `dci_star` as a regression target or feature in cross-validation, fit the Gamma GLM and min-max scaling parameters (`min(r)`, `max(r)`) **only on the training folds** before transforming validation/test folds.
* **Monitoring exceedance rate (`n_exceed / n_samples`):** Because `AccelerometerUncalibrated` can carry small static offsets across phone models, inspect `n_exceed / n_samples` by `userId` to verify that sensor bias is not artificially saturating `dci_raw` at `1.0`.