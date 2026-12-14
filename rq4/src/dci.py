"""
Dynamic Comfort Index (DCI) from phone IMU + GPS.

Pipeline per ride
-----------------
1. Load AccelerometerUncalibrated + Orientation (+ optional Gravity).
2. Reorient phone accel into a gravity/world vertical frame
   (quaternion sign continuity + Slerp onto accel timestamps;
   R.apply vs R.inv().apply chosen by correlation with gravity projection).
3. Convert a_vert to g-units (a / 9.81). Per 1-second bin: keep
       |a_vert_g| > 1, then DCI = 1 / RMS(a_i) in (0, 1]; empty -> 1.0.
4. Align GPS (lat/lon/speed). Location.speed is m/s (Sensor Logger).
5. Drop idle (< 5 km/h) and outlier (> 40 km/h) seconds.
6. Across rides: Gamma GLM (log link) of DCI ~ speed + C(userId);
   min-max scale residuals to [0, 1] as DCI*.

Usage (notebook):
    import dci
    labels = sd.load_dc2_labels(root, RAW, verbose=False)
    labels = labels[labels.zip_exists]
    raw = dci.build_raw_dci_table(labels)
    kept = dci.filter_speed(raw)
    out  = dci.add_dci_star(kept)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation, Slerp

import surface_data as sd

G = 9.81                  # m/s² per 1 g (convert accel before DCI)
MIN_SPEED_KMH = 5.0       # idle / walking the bike
MAX_SPEED_KMH = 40.0      # extreme GPS/speed outliers
BIN_S = 1.0               # Raw DCI aggregation window
TRIM_S = sd.TRIM_S        # cut push-off / braking ends (same as surface task)
META_COLS = [
    "uploadId", "userId", "name", "label", "surface", "stretch",
    "speed_class", "collection",
]


# ---------------------------------------------------------------------------
# Sensor loading / time hygiene
# ---------------------------------------------------------------------------

def prepare_unique_time(df, columns, time_col="seconds_elapsed"):
    """Drop NA, sort by time, keep last sample on duplicate timestamps."""
    cols = [time_col, *columns]
    out = df[cols].dropna().sort_values(time_col)
    return out.drop_duplicates(time_col, keep="last").reset_index(drop=True)


def load_dci_sensors(zip_path, trim_s=TRIM_S):
    """
    Sensors needed for DCI. Returns dict with keys acc_uncal, orientation,
    gravity (optional), loc (optional), or None for a missing/empty stream.
    """
    zip_path = Path(zip_path)
    acc = sd.read_sensor(zip_path, "AccelerometerUncalibrated")
    ori = sd.read_sensor(zip_path, "Orientation")
    grav = sd.read_sensor(zip_path, "Gravity")
    loc = sd.read_sensor(zip_path, "Location")

    if acc is None or ori is None or len(acc) < 2 or len(ori) < 2:
        return None

    acc = acc.rename(columns={"seconds_elapsed": "t"})
    ori = ori.rename(columns={"seconds_elapsed": "t"})
    if grav is not None and len(grav):
        grav = grav.rename(columns={"seconds_elapsed": "t"})
    if loc is not None and len(loc) and "speed" in loc.columns:
        extra = [c for c in (
            "latitude", "longitude", "bearing", "horizontalAccuracy", "verticalAccuracy",
        ) if c in loc.columns]
        cols = ["t", "speed"] + extra
        loc = loc.rename(columns={"seconds_elapsed": "t"})[cols]
    else:
        loc = None

    if trim_s:
        start = float(acc.t.iloc[0]) + trim_s
        end = float(acc.t.iloc[-1]) - trim_s
        if end <= start:
            return None
        acc = acc[(acc.t >= start) & (acc.t <= end)].reset_index(drop=True)
        ori = ori[(ori.t >= start) & (ori.t <= end)].reset_index(drop=True)
        if grav is not None:
            grav = grav[(grav.t >= start) & (grav.t <= end)].reset_index(drop=True)
        if loc is not None:
            loc = loc[(loc.t >= start) & (loc.t <= end)].reset_index(drop=True)

    if len(acc) < 2 or len(ori) < 2:
        return None
    return {"acc_uncal": acc, "orientation": ori, "gravity": grav, "loc": loc}


def enforce_quat_sign_continuity(q):
    """Flip successive quaternion signs so consecutive dots stay non-negative."""
    q = np.asarray(q, dtype=float).copy()
    for i in range(1, len(q)):
        if np.dot(q[i - 1], q[i]) < 0:
            q[i] *= -1.0
    return q


def _safe_corr(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    if mask.sum() < 3:
        return np.nan
    if np.std(x[mask]) < 1e-12 or np.std(y[mask]) < 1e-12:
        return np.nan
    return float(np.corrcoef(x[mask], y[mask])[0, 1])


def vertical_acceleration(acc, orientation, gravity=None):
    """
    Reorient uncalibrated accel into a world/gravity vertical frame.

    Returns DataFrame with:
      t, a_vert_ms2, a_vert_g, convention, vertical_sign, corr
    a_vert includes gravity (~±1 g) plus vibration. DCI uses a_vert_g.
    """
    acc_c = prepare_unique_time(
        acc.rename(columns={"t": "seconds_elapsed"}),
        ["x", "y", "z"],
    )
    q_c = prepare_unique_time(
        orientation.rename(columns={"t": "seconds_elapsed"}),
        ["qx", "qy", "qz", "qw"],
    )
    if len(acc_c) < 2 or len(q_c) < 2:
        raise ValueError("Not enough accelerometer/orientation samples after dedup.")

    t_acc = acc_c["seconds_elapsed"].to_numpy(float)
    a_phone = acc_c[["x", "y", "z"]].to_numpy(float)

    q = enforce_quat_sign_continuity(q_c[["qx", "qy", "qz", "qw"]].to_numpy(float))
    # SciPy expects unit quaternions in [x, y, z, w] order.
    norms = np.linalg.norm(q, axis=1, keepdims=True)
    norms = np.clip(norms, 1e-12, None)
    q = q / norms
    t_q = q_c["seconds_elapsed"].to_numpy(float)

    # Slerp requires strictly increasing timestamps (spec guardrail).
    strict = np.concatenate([[True], np.diff(t_q) > 0])
    t_q = t_q[strict]
    q = q[strict]
    if len(t_q) < 2:
        raise ValueError("Orientation timestamps not strictly increasing after cleanup.")

    # Slerp only inside the orientation time span.
    inside = (t_acc >= t_q[0]) & (t_acc <= t_q[-1])
    if inside.sum() < 2:
        raise ValueError("No overlapping accelerometer/orientation timestamps.")
    t_acc = t_acc[inside]
    a_phone = a_phone[inside]

    slerp = Slerp(t_q, Rotation.from_quat(q))
    rotations = slerp(t_acc)

    # Gravity projection (phone frame) as reference for convention / sign.
    if gravity is not None and len(gravity) >= 2:
        g_c = prepare_unique_time(
            gravity.rename(columns={"t": "seconds_elapsed"}),
            ["x", "y", "z"],
        )
        g_interp = np.column_stack([
            np.interp(t_acc, g_c["seconds_elapsed"], g_c[c]) for c in ("x", "y", "z")
        ])
        g_norm = np.linalg.norm(g_interp, axis=1, keepdims=True)
        g_norm = np.clip(g_norm, 1e-12, None)
        g_hat = g_interp / g_norm
        vert_proj = np.sum(a_phone * g_hat, axis=1)
    else:
        # Fallback: phone-frame z often ≈ gravity when upright; still pick a convention.
        vert_proj = a_phone[:, 2]

    world_apply = rotations.apply(a_phone)
    world_inv = rotations.inv().apply(a_phone)
    corr_apply = _safe_corr(world_apply[:, 2], vert_proj)
    corr_inv = _safe_corr(world_inv[:, 2], vert_proj)

    if np.nan_to_num(np.abs(corr_inv), nan=-1) >= np.nan_to_num(np.abs(corr_apply), nan=-1):
        world = world_inv
        convention = "R.inv().apply"
        corr = corr_inv
    else:
        world = world_apply
        convention = "R.apply"
        corr = corr_apply

    sign = 1.0 if np.nan_to_num(corr, nan=0.0) >= 0 else -1.0
    a_vert_ms2 = world[:, 2] * sign
    a_vert_g = a_vert_ms2 / G  # CRITICAL: Bíl / Jarry / Argyros use g-units

    return pd.DataFrame({
        "t": t_acc,
        "a_vert_ms2": a_vert_ms2,
        "a_vert_g": a_vert_g,
        "a_vert": a_vert_g,  # alias used by per_second_dci (g-units)
        "convention": convention,
        "vertical_sign": sign,
        "corr": corr,
    })


# ---------------------------------------------------------------------------
# Per-second Raw DCI + GPS
# ---------------------------------------------------------------------------

def per_second_dci(vert_df, threshold_g=1.0, bin_s=BIN_S):
    """
    Aggregate vertical accel (in g-units) into 1-second Raw DCI bins.

    Qualifying samples: |a_vert_g| > 1.0.
    DCI = 1 / RMS(a_i) with a_i in g → naturally in (0, 1); empty bin → 1.0.
    """
    t = vert_df["t"].to_numpy(float)
    if "a_vert_g" in vert_df.columns:
        a = np.abs(vert_df["a_vert_g"].to_numpy(float))
    else:
        # Backward-compatible: if caller passed m/s² under a_vert, convert.
        a = np.abs(vert_df["a_vert"].to_numpy(float))
        if np.nanmedian(a) > 2.0:  # clearly still in m/s²
            a = a / G

    if len(t) == 0:
        return pd.DataFrame(columns=[
            "t_sec", "dci_raw", "n_samples", "n_exceed", "rms_exceed_g",
        ])

    t0 = np.floor(t.min() / bin_s) * bin_s
    bin_idx = np.floor((t - t0) / bin_s).astype(int)
    rows = []
    for b in np.unique(bin_idx):
        mask = bin_idx == b
        samples = a[mask]
        exceed = samples[samples > threshold_g]
        n_ex = int(len(exceed))
        if n_ex > 0:
            rms = float(np.sqrt(np.mean(exceed ** 2)))
            dci = float(np.clip(1.0 / rms if rms > 0 else 1.0, 0.0, 1.0))
        else:
            rms = np.nan
            dci = 1.0
        rows.append({
            "t_sec": float(t0 + b * bin_s),
            "dci_raw": dci,
            "n_samples": int(mask.sum()),
            "n_exceed": n_ex,
            "rms_exceed_g": rms,
        })
    return pd.DataFrame(rows)


def attach_location(dci_df, loc):
    """Interpolate lat/lon/speed (m/s) (+ bearing, horizontalAccuracy) onto each 1-s bin centre."""
    out = dci_df.copy()
    out["latitude"] = np.nan
    out["longitude"] = np.nan
    out["speed_ms"] = np.nan
    out["speed_kmh"] = np.nan
    out["bearing"] = np.nan
    out["horizontalAccuracy"] = np.nan
    if loc is None or len(loc) == 0:
        return out

    loc = loc.dropna(subset=["t"]).sort_values("t")
    mid = out["t_sec"].to_numpy(float) + 0.5

    def _near_interp(series_df, col):
        ok = series_df.dropna(subset=[col])
        if ok.empty:
            return np.full(len(mid), np.nan)
        t = ok["t"].to_numpy(float)
        y = ok[col].to_numpy(float)
        vals = np.interp(mid, t, y, left=np.nan, right=np.nan)
        near = (mid >= t[0] - 1.5) & (mid <= t[-1] + 1.5)
        vals = vals.astype(float)
        vals[~near] = np.nan
        return vals

    speed_ok = loc[loc["speed"] >= 0]
    if len(speed_ok):
        out["speed_ms"] = _near_interp(speed_ok, "speed")
        out["speed_kmh"] = out["speed_ms"] * 3.6

    if {"latitude", "longitude"}.issubset(loc.columns):
        pos = loc.dropna(subset=["latitude", "longitude"])
        pos = pos[(pos.latitude != 0) | (pos.longitude != 0)]
        if len(pos):
            out["latitude"] = _near_interp(pos, "latitude")
            out["longitude"] = _near_interp(pos, "longitude")

    if "bearing" in loc.columns:
        # Bearing is circular; nearest-neighbour is safer than linear interp.
        # Sensor Logger writes -1 when bearing is unknown.
        br = loc.dropna(subset=["bearing", "t"]).sort_values("t")
        br = br[br["bearing"] >= 0]
        if len(br):
            t_br = br["t"].to_numpy(float)
            b_br = br["bearing"].to_numpy(float)
            idx = np.searchsorted(t_br, mid, side="left")
            idx = np.clip(idx, 1, len(t_br) - 1)
            left = idx - 1
            choose_right = np.abs(t_br[idx] - mid) < np.abs(t_br[left] - mid)
            nn = np.where(choose_right, idx, left)
            near = (mid >= t_br[0] - 1.5) & (mid <= t_br[-1] + 1.5)
            vals = b_br[nn].astype(float)
            vals[~near] = np.nan
            out["bearing"] = vals

    if "horizontalAccuracy" in loc.columns:
        # Prefer max accuracy in a small window (conservative: worse fix wins).
        ha = loc.dropna(subset=["horizontalAccuracy", "t"]).sort_values("t")
        if len(ha):
            t_ha = ha["t"].to_numpy(float)
            a_ha = ha["horizontalAccuracy"].to_numpy(float)
            vals = np.full(len(mid), np.nan)
            for i, m in enumerate(mid):
                mask = (t_ha >= m - 0.75) & (t_ha <= m + 0.75)
                if mask.any():
                    vals[i] = float(np.nanmax(a_ha[mask]))
                elif (m >= t_ha[0] - 1.5) and (m <= t_ha[-1] + 1.5):
                    j = int(np.argmin(np.abs(t_ha - m)))
                    vals[i] = float(a_ha[j])
            out["horizontalAccuracy"] = vals
    return out


def process_recording(zip_path, meta=None, trim_s=TRIM_S, threshold_g=1.0):
    """
    One ride -> per-second Raw DCI rows (no speed filter, no DCI* yet).
    Returns (df, info). df is empty on skip; info has status / skip reason.
    """
    meta = dict(meta or {})
    upload_id = meta.get("uploadId", Path(zip_path).stem)
    info = {"uploadId": upload_id, "status": "ok", "reason": "", "n_sec": 0,
            "convention": None, "corr": None}

    sensors = load_dci_sensors(zip_path, trim_s=trim_s)
    if sensors is None:
        info["status"] = "skip"
        info["reason"] = "missing/empty AccelerometerUncalibrated or Orientation"
        return pd.DataFrame(), info

    try:
        vert = vertical_acceleration(
            sensors["acc_uncal"], sensors["orientation"], sensors["gravity"],
        )
    except ValueError as exc:
        info["status"] = "skip"
        info["reason"] = str(exc)
        return pd.DataFrame(), info

    info["convention"] = vert["convention"].iloc[0]
    info["corr"] = float(vert["corr"].iloc[0]) if pd.notna(vert["corr"].iloc[0]) else None

    dci_df = per_second_dci(vert, threshold_g=threshold_g)
    dci_df = attach_location(dci_df, sensors["loc"])
    for col in META_COLS:
        if col in meta:
            dci_df[col] = meta[col]
    if "uploadId" not in dci_df.columns:
        dci_df["uploadId"] = upload_id

    info["n_sec"] = len(dci_df)
    if len(dci_df) == 0:
        info["status"] = "skip"
        info["reason"] = "no 1-second bins"
    return dci_df, info


def build_raw_dci_table(labels, trim_s=TRIM_S, threshold_g=1.0, verbose=True):
    """Run process_recording for every row in `labels`. Returns (table, run_log)."""
    frames = []
    logs = []
    for _, row in labels.iterrows():
        meta = {c: row[c] for c in META_COLS if c in row.index}
        df, info = process_recording(
            row["zip_path"], meta=meta, trim_s=trim_s, threshold_g=threshold_g,
        )
        logs.append(info)
        if len(df):
            frames.append(df)
        if verbose and info["status"] != "ok":
            print(f"skip {info['uploadId']}: {info['reason']}")

    table = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    run_log = pd.DataFrame(logs)
    return table, run_log


def filter_speed(df, min_kmh=MIN_SPEED_KMH, max_kmh=MAX_SPEED_KMH):
    """
    Keep seconds with GPS speed in [min_kmh, max_kmh].
    Adds `speed_keep` (bool) and `filter_reason` on a copy of the full table,
    and returns only the kept rows.
    """
    out = df.copy()
    speed = out["speed_kmh"]
    reason = pd.Series("ok", index=out.index, dtype=object)
    reason[speed.isna()] = "no_speed"
    reason[speed.notna() & (speed < min_kmh)] = "idle"
    reason[speed.notna() & (speed > max_kmh)] = "outlier_speed"
    out["filter_reason"] = reason
    out["speed_keep"] = reason == "ok"
    kept = out[out["speed_keep"]].drop(columns=["speed_keep"]).copy()
    return kept, out


# ---------------------------------------------------------------------------
# Speed + user detrending -> DCI*
# ---------------------------------------------------------------------------

def add_dci_star(df, dci_col="dci_raw", speed_col="speed_kmh", user_col="userId"):
    """
    Fit Gamma GLM with log link: dci ~ speed + C(userId).
    Residuals (observed - fitted) are min-max scaled to [0, 1] as dci_star.

    Small-sample / singular cases fall back to speed-only, then to a
    constant-mean model, then to min-max of raw DCI itself.
    """
    out = df.copy()
    y = out[dci_col].astype(float).clip(lower=1e-6)  # Gamma needs y > 0
    out["_y"] = y

    model = None
    fitted = None
    formula_used = None
    try:
        import statsmodels.formula.api as smf
        from statsmodels.genmod.families import Gamma
        from statsmodels.genmod.families.links import Log

        n_users = out[user_col].nunique(dropna=True) if user_col in out.columns else 0
        candidates = []
        if n_users >= 2 and out[speed_col].notna().sum() >= 10:
            candidates.append(f"_y ~ {speed_col} + C({user_col})")
        if out[speed_col].notna().sum() >= 5:
            candidates.append(f"_y ~ {speed_col}")
        candidates.append("_y ~ 1")

        for formula in candidates:
            try:
                model = smf.glm(formula, data=out, family=Gamma(link=Log())).fit()
                fitted = np.asarray(model.fittedvalues, dtype=float)
                formula_used = formula.replace("_y", dci_col)
                break
            except Exception:
                model = None
                continue
    except ImportError:
        formula_used = "minmax_only (statsmodels missing)"

    if fitted is None:
        resid = y.to_numpy(float)
        formula_used = formula_used or "minmax_only"
    else:
        resid = y.to_numpy(float) - fitted

    r_min, r_max = np.nanmin(resid), np.nanmax(resid)
    if not np.isfinite(r_min) or not np.isfinite(r_max) or r_max <= r_min:
        star = np.full(len(out), 0.5)
    else:
        star = (resid - r_min) / (r_max - r_min)
    out["dci_star"] = np.clip(star, 0.0, 1.0)
    out["dci_residual"] = resid
    out["detrend_formula"] = formula_used
    out = out.drop(columns=["_y"])
    return out, model


def summarise_run(run_log, raw_df, filtered_df, full_with_flags=None):
    """Compact dict of counts for notebook display."""
    summary = {
        "rides_total": int(len(run_log)),
        "rides_ok": int((run_log["status"] == "ok").sum()) if len(run_log) else 0,
        "rides_skipped": int((run_log["status"] != "ok").sum()) if len(run_log) else 0,
        "rows_raw": int(len(raw_df)),
        "rows_after_speed_filter": int(len(filtered_df)),
    }
    if full_with_flags is not None and "filter_reason" in full_with_flags.columns:
        summary["filter_counts"] = full_with_flags["filter_reason"].value_counts().to_dict()
    return summary
