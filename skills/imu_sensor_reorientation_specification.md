# IMU Sensor Reorientation & Vertical Acceleration Extraction

This specification defines the preprocessing pipeline for transforming raw smartphone accelerometer readings into a consistent, gravity-aligned vertical acceleration signal. Keeping this step modular ensures consistent vertical vibration signals across different phone mounting angles, riders, and downstream tasks (such as Dynamic Comfort Index computation or surface classification).

---

## 1. Input Streams & Sensor Units

From each recording archive (`{uploadId}.zip`), load the following time-series streams:
* **`AccelerometerUncalibrated.csv`** (or `Accelerometer.csv` when calibrated linear+gravity acceleration is used):
  * Columns: `seconds_elapsed`, `x`, `y`, `z`
  * Units: $\text{m/s}^2$ (includes static gravity $\approx 9.81\,\text{m/s}^2$ plus dynamic cycling vibration)
* **`Orientation.csv`**:
  * Columns: `seconds_elapsed`, `qx`, `qy`, `qz`, `qw` (and Euler angles `yaw`, `pitch`, `roll`)
  * Representation: Unit quaternions describing device orientation relative to a reference frame
* **`Gravity.csv`** *(optional reference stream)*:
  * Columns: `seconds_elapsed`, `x`, `y`, `z`
  * Units: $\text{m/s}^2$ (estimated gravity vector in the phone's local coordinate frame)

---

## 2. Step-by-Step Reorientation Pipeline

### Step 1: Time Hygiene & Trimming
1. **Numeric conversion & deduplication:** Convert `seconds_elapsed` to floating-point seconds, drop rows with missing values (`NaN`), sort ascending by timestamp, and drop duplicate timestamps.
2. **Start/end trimming:** Trim a fixed buffer (`TRIM_S`, e.g., $2\text{–}3\,\text{s}$) from the beginning and end of each stream to remove mounting, push-off, and braking artifacts.
3. **Strict monotonicity for interpolation:** Verify strictly increasing orientation timestamps (`np.diff(t_q) > 0`) before interpolating rotations onto accelerometer timestamps.
4. **Common time span:** Restrict accelerometer timestamps `t_acc` to the overlapping interval `[t_q[0], t_q[-1]]` so orientation interpolation never extrapolates outside valid bounds.

### Step 2: Quaternion Normalization & Spherical Interpolation (`Slerp`)
1. **Unit normalization:** Normalize every quaternion row $\mathbf{q} = [q_x, q_y, q_z, q_w]$ to unit length:
   $$\hat{\mathbf{q}}_i = \frac{\mathbf{q}_i}{\|\mathbf{q}_i\|_2}$$
2. **Sign continuity:** Because $\mathbf{q}$ and $-\mathbf{q}$ represent the exact same 3D rotation, enforce consecutive dot-product continuity ($\hat{\mathbf{q}}_{i-1} \cdot \hat{\mathbf{q}}_i \ge 0$) by negating $\hat{\mathbf{q}}_i$ whenever $\hat{\mathbf{q}}_{i-1} \cdot \hat{\mathbf{q}}_i < 0$. This prevents artificial $360^\circ$ flips during interpolation.
3. **Interpolation onto accelerometer timestamps:** Apply Spherical Linear Interpolation (`scipy.spatial.transform.Slerp`) over `(t_q, Rotation.from_quat(q_hat))` evaluated at `t_acc`.

### Step 3: World-Frame Alignment & Sign Verification
1. **Rotate acceleration vector:** Transform phone-frame acceleration $\mathbf{a}_{\text{phone}}(t) = [a_x, a_y, a_z]^\top$ into the reference frame using the interpolated rotation $R(t)$.
2. **Verify rotation direction & vertical sign:** Different mobile platforms/export versions may store passive (world-to-phone) versus active (phone-to-world) quaternions. Compare candidate vertical axes (`R.apply(a_phone)[:, 2]` and `R.inv().apply(a_phone)[:, 2]`) against the phone-frame gravity projection:
   $$a_{\text{proj}}(t) = \mathbf{a}_{\text{phone}}(t) \cdot \frac{\mathbf{g}_{\text{phone}}(t)}{\|\mathbf{g}_{\text{phone}}(t)\|_2}$$
   Select the convention with the stronger absolute correlation with $a_{\text{proj}}(t)$, and align the vertical sign so positive $a_{\text{vert}}$ points consistently along the gravity axis.

### Step 4: Unit Standardization
* Output vertical acceleration in both standard SI units and $g$-units ($1\,g = 9.81\,\text{m/s}^2$):
  $$a_{\text{vert}, g}(t) = \frac{a_{\text{vert, m/s}^2}(t)}{9.81}$$

---

## 3. Output Schema & Quality Checks

### Standard Output Columns
| Column | Type | Units | Description |
| :--- | :--- | :--- | :--- |
| `t` | `float64` | $\text{s}$ | Aligned `seconds_elapsed` timestamp |
| `a_vert_ms2` | `float64` | $\text{m/s}^2$ | Gravity-aligned vertical acceleration (static gravity + vibration) |
| `a_vert_g` | `float64` | $g$ | Gravity-aligned vertical acceleration normalized by $9.81\,\text{m/s}^2$ |
| `convention` | `str` | — | Selected quaternion rotation convention (`R.apply` or `R.inv().apply`) |
| `corr` | `float64` | — | Correlation between reoriented vertical axis and gravity projection |

### Recommended Quality Checks
* **Resting baseline:** On smooth, steady riding, $|a_{\text{vert}, g}(t)|$ should fluctuate closely around $1.0\,g$ ($\approx 9.81\,\text{m/s}^2$).
* **Device bias awareness:** When using `AccelerometerUncalibrated.csv`, minor hardware offsets across phones can shift the resting baseline slightly (e.g., $0.97\,g$ to $1.03\,g$). Log per-device baseline norms when comparing across different smartphones.