"""
Cut rides into short windows and compute features for each window.

One window = one row in the table the model learns from.

Usage (in a notebook):
    import windows as w
    win = w.build_window_table(data, recs)
    win = win[win["keep"]]          # drop windows that are too slow or too short

Settings are at the top of this file. Change them here, so the whole group
uses the same values.
"""

import numpy as np
import pandas as pd

WINDOW_S = 2.0        # length of one window in seconds
STEP_S = 1.0          # how far the next window starts after the previous one (1.0 with 2 s windows = 50% overlap)
MIN_SPEED_KMH = 5.0   # windows slower than this are dropped (standing still, walking the bike)
MIN_FILL = 0.9        # a window needs at least 90% of the samples it should have

# Frequency bands (Hz) for the vibration energy features. Rougher surfaces
# put more energy into the higher bands.
FREQ_BANDS = [(0.5, 5), (5, 10), (10, 20), (20, 50)]

# Extra ride information copied onto every window when the ride table has it
# (pilot 2). These are bookkeeping, never features.
EXTRA_META = ["stretch", "speed_class", "pilot"]


def window_starts(t_first, t_last, window_s=WINDOW_S, step_s=STEP_S):
    """Start times of all windows that fit completely inside [t_first, t_last]."""
    if t_last - t_first < window_s:
        return np.array([])
    return np.arange(t_first, t_last - window_s + 1e-9, step_s)


def speed_in_window(loc, t0, t1):
    """
    Average GPS speed (km/h) in the window.
    GPS only updates about once per second, and Sensor Logger writes -1 when it
    doesn't know the speed. So we use the valid points inside the window, and if
    there are none, the speed interpolated at the middle of the window.
    """
    if loc is None:
        return np.nan
    ok = loc[loc.speed >= 0]
    if ok.empty:
        return np.nan
    inside = ok[(ok.t >= t0) & (ok.t < t1)]
    if len(inside):
        return inside.speed.mean() * 3.6
    mid = (t0 + t1) / 2
    if mid < ok.t.iloc[0] - 1.5 or mid > ok.t.iloc[-1] + 1.5:
        return np.nan  # too far from any GPS point to trust
    return float(np.interp(mid, ok.t, ok.speed)) * 3.6


def position_in_window(loc, t0, t1):
    """
    GPS position (latitude, longitude) at the middle of the window, estimated
    between the two nearest GPS points. (nan, nan) if there's no GPS position.
    """
    if loc is None or "latitude" not in loc.columns:
        return np.nan, np.nan
    ok = loc.dropna(subset=["latitude", "longitude"])
    ok = ok[(ok.latitude != 0) | (ok.longitude != 0)]
    if ok.empty:
        return np.nan, np.nan
    mid = (t0 + t1) / 2
    if mid < ok.t.iloc[0] - 1.5 or mid > ok.t.iloc[-1] + 1.5:
        return np.nan, np.nan
    return float(np.interp(mid, ok.t, ok.latitude)), float(np.interp(mid, ok.t, ok.longitude))


def band_energies(signal, fs):
    """
    How much of the shaking happens at slow vs fast frequencies.
    Returns the average power in each band of FREQ_BANDS.
    """
    x = signal - signal.mean()
    x = x * np.hanning(len(x))           # soften the edges of the window before the FFT
    power = np.abs(np.fft.rfft(x)) ** 2 / len(x)
    freqs = np.fft.rfftfreq(len(x), d=1 / fs)
    out = {}
    for lo, hi in FREQ_BANDS:
        band = (freqs >= lo) & (freqs < hi)
        out[f"acc_band_{lo:g}_{hi:g}hz"] = power[band].mean() if band.any() else np.nan
    return out


def window_features(acc, gyro):
    """
    Features for one window. `acc` and `gyro` are the rows inside the window.

    Accelerometer magnitude (shaking regardless of direction):
      acc_std      how much the shaking varies           (main "bumpiness" number)
      acc_rms      overall size of the shaking            (root mean square, the usual "vibration level")
      acc_ptp      biggest minus smallest value           (peak to peak)
      acc_max      the biggest single jolt
      acc_p90      90% of values are below this
      acc_skew     are the jolts lopsided (big spikes one way)
      acc_kurt     are there rare big spikes vs even shaking
      acc_band_*   energy at slow and fast frequencies
    Per axis (depends on how the phone sits, but it was mounted the same way):
      acc_std_x, acc_std_y, acc_std_z
    Gyroscope magnitude (twisting of the handlebar):
      gyro_std, gyro_max
    """
    m = acc["mag"].to_numpy()
    dur = acc.t.iloc[-1] - acc.t.iloc[0]
    fs = (len(acc) - 1) / dur if dur > 0 else np.nan

    f = {
        "acc_mean": m.mean(),
        "acc_std": m.std(),
        "acc_rms": np.sqrt(np.mean(m ** 2)),
        "acc_ptp": m.max() - m.min(),
        "acc_max": m.max(),
        "acc_p90": np.percentile(m, 90),
        "acc_skew": pd.Series(m).skew(),
        "acc_kurt": pd.Series(m).kurt(),
        "acc_std_x": acc.x.std(),
        "acc_std_y": acc.y.std(),
        "acc_std_z": acc.z.std(),
    }
    f.update(band_energies(m, fs) if fs == fs else {})

    if gyro is not None and len(gyro) > 1:
        g = np.sqrt(gyro.x**2 + gyro.y**2 + gyro.z**2)
        f["gyro_std"] = g.std()
        f["gyro_max"] = g.max()
    else:
        f["gyro_std"] = np.nan
        f["gyro_max"] = np.nan
    return f


def make_windows(rec, window_s=WINDOW_S, step_s=STEP_S, min_speed_kmh=MIN_SPEED_KMH):
    """All windows of one ride, as a list of dicts (one per window)."""
    acc = rec.get("acc")
    if acc is None or len(acc) < 2:
        return []
    gyro, loc = rec.get("gyro"), rec.get("loc")

    # How many samples a full window should have, from this ride's sampling rate
    rate = (len(acc) - 1) / (acc.t.iloc[-1] - acc.t.iloc[0])
    expected = rate * window_s

    rows = []
    for i, t0 in enumerate(window_starts(acc.t.iloc[0], acc.t.iloc[-1], window_s, step_s)):
        t1 = t0 + window_s
        a = acc[(acc.t >= t0) & (acc.t < t1)]
        g = gyro[(gyro.t >= t0) & (gyro.t < t1)] if gyro is not None else None
        speed = speed_in_window(loc, t0, t1)

        lat, lon = position_in_window(loc, t0, t1)
        row = {"window": i, "t_start": t0, "n_samples": len(a), "speed_kmh": speed,
               "lat": lat, "lon": lon}
        row["too_short"] = len(a) < MIN_FILL * expected
        row["too_slow"] = not (speed >= min_speed_kmh)   # also True when speed is unknown
        row["keep"] = not (row["too_short"] or row["too_slow"])
        if len(a) > 1:
            row.update(window_features(a, g))
        rows.append(row)
    return rows


def build_window_table(data, recs, **kwargs):
    """
    One row per window for all rides in `data` (the table from the setup notebook).
    Keeps uploadId, label, surface and userId on every window, so we always know
    which ride and person a window came from (needed for a fair train/test split).
    """
    meta_cols = ["uploadId", "label", "surface", "userId"]
    meta_cols += [c for c in EXTRA_META if c in data.columns]   # pilot 2 has these
    parts = []
    for row in data[meta_cols].itertuples(index=False):
        rows = make_windows(recs[row.uploadId], **kwargs)
        if rows:
            df = pd.DataFrame(rows)
            for c in meta_cols:
                df[c] = getattr(row, c)
            parts.append(df)
    win = pd.concat(parts, ignore_index=True)
    first = meta_cols + ["window", "t_start", "n_samples", "lat", "lon", "speed_kmh",
                         "too_short", "too_slow", "keep"]
    win = win[first + [c for c in win.columns if c not in first]]
    for c in ["label", "surface", "speed_class"]:
        if c in data.columns:
            win[c] = pd.Categorical(win[c], data[c].cat.categories, ordered=True)
    return win


def feature_columns(win):
    """The columns the model should learn from (everything except labels and bookkeeping)."""
    skip = {"uploadId", "label", "surface", "userId", "window", "t_start",
            "n_samples", "lat", "lon", "too_short", "too_slow", "keep", *EXTRA_META}
    return [c for c in win.columns if c not in skip]


def windows_for_ride(rec, **kwargs):
    """
    Windows for one ride without a label, e.g. a long ride we want to predict.
    Same settings and features as the training windows unless overridden,
    e.g. windows_for_ride(rec, step_s=0.25) for finer steps on a map.
    """
    return pd.DataFrame(make_windows(rec, **kwargs))
