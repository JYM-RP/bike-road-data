"""
Cut rides into short windows: where each window starts, its speed and
position, and whether it is kept. The features measured in each window are
in features.py.

One window = one row in the table the model learns from.

Usage (in a notebook):
    import windows as w
    import features as ft
    win = w.build_window_table(data, recs)
    win = win[win["keep"]].reset_index(drop=True)   # drop windows that are too slow or too short
    win = ft.add_sensor_features(win, labels)

Settings are at the top of this file. Change them here, so the whole group
uses the same values.
"""

import numpy as np
import pandas as pd

WINDOW_S = 2.0        # length of one window in seconds
STEP_S = 1.0          # how far the next window starts after the previous one (1.0 with 2 s windows = 50% overlap)
MIN_SPEED_KMH = 5.0   # windows slower than this are dropped (standing still, walking the bike)
MIN_FILL = 0.9        # a window needs at least 90% of the samples it should have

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


def make_windows(rec, window_s=WINDOW_S, step_s=STEP_S, min_speed_kmh=MIN_SPEED_KMH):
    """
    All windows of one ride, as a list of dicts (one per window). No features:
    the accelerometer in `rec` (from surface_data.load_recording) is only the
    clock: when the ride starts and ends, and whether a window has enough samples.
    """
    acc = rec.get("acc")
    if acc is None or len(acc) < 2:
        return []
    loc = rec.get("loc")

    # How many samples a full window should have, from this ride's sampling rate
    rate = (len(acc) - 1) / (acc.t.iloc[-1] - acc.t.iloc[0])
    expected = rate * window_s

    rows = []
    for i, t0 in enumerate(window_starts(acc.t.iloc[0], acc.t.iloc[-1], window_s, step_s)):
        t1 = t0 + window_s
        a = acc[(acc.t >= t0) & (acc.t < t1)]
        speed = speed_in_window(loc, t0, t1)

        lat, lon = position_in_window(loc, t0, t1)
        row = {"window": i, "t_start": t0, "n_samples": len(a), "speed_kmh": speed,
               "lat": lat, "lon": lon}
        row["too_short"] = len(a) < MIN_FILL * expected
        row["too_slow"] = not (speed >= min_speed_kmh)   # also True when speed is unknown
        row["keep"] = not (row["too_short"] or row["too_slow"])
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
    win = win[first]
    for c in ["label", "surface", "speed_class"]:
        if c in data.columns:
            win[c] = pd.Categorical(win[c], data[c].cat.categories, ordered=True)
    return win

