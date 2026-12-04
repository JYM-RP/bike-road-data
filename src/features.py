"""
Features for each window, the same for every research question.

Every fast sensor gets the SAME features, so sensors can be compared fairly
(RQ1), and every RQ describes a window in the same way. The sensors, as raw as
Sensor Logger gives them, so one sensor's numbers don't contain another sensor:
    acc   AccelerometerUncalibrated   gravity included, m/s^2, ~100 Hz
    gyro  GyroscopeUncalibrated       rad/s, ~100 Hz
    mag   MagnetometerUncalibrated    microtesla, ~100 Hz
    baro  Barometer                   air pressure, ~1 Hz
    gps   Location                    speed and heading, ~1 Hz

Most features describe how a signal CHANGES, not its absolute level. Absolute
air pressure, magnetic field or position could tell the model which place or
phone it is. The exception is mean GPS speed.

Usage (in a notebook):
    import windows as w
    import features as ft
    win = w.build_window_table(labels, recs)       # where the windows are
    win = win[win["keep"]].reset_index(drop=True)
    win = ft.add_sensor_features(win, labels)      # what is measured in each window
    groups = ft.sensor_groups(win, ["acc"])        # {"acc": [its 19 columns]}
"""

import numpy as np
import pandas as pd

import surface_data as sd
import windows as w

# Sensor name -> Sensor Logger file
SENSORS = {
    "acc": "AccelerometerUncalibrated",
    "gyro": "GyroscopeUncalibrated",
    "mag": "MagnetometerUncalibrated",
    "baro": "Barometer",
    "gps": "Location",
}

# Other signals, only for robustness checks. Not physical sensors, so not in
# SENSORS: RQ1 compares SENSORS only, and add_sensor_features() leaves these
# out unless they are asked for by name.
#   acc_fused  Accelerometer: gravity removed by the phone, which combines the
#              accelerometer and gyroscope to do it (so it mixes two sensors)
OTHER_SIGNALS = {
    "acc_fused": "Accelerometer",
}
XYZ_SENSORS = {"acc", "gyro", "mag", "acc_fused"}

# The slow sensors (barometer, GPS) only give ~2 samples in a 2 s window,
# so their features use a wider stretch of time around the window's middle.
SLOW_CONTEXT_S = 10.0

MIN_SAMPLES = 20   # a fast sensor needs at least this many samples in a window


# Frequency bands (Hz) for the band energy and band share features. Rougher
# surfaces put more energy into the higher bands.
FREQ_BANDS = [(0.5, 5), (5, 10), (10, 20), (20, 50)]


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------

def signal_features(x, fs, prefix):
    """
    The shared feature family for one fast signal (about 100 Hz) in one window.
    Every sensor gets exactly these, so the comparison is fair.

      std, ptp, iqr  how much the signal varies (spread, peak to peak, middle 50%)
      skew, kurt     lopsided jolts / rare big spikes vs even shaking
      jerk           how fast the signal changes from sample to sample
      band_*         energy in each frequency band (FREQ_BANDS above)
      share_*        the same, as a share of the total: the SHAPE of the
                     shaking, unchanged if a phone mount amplifies everything
      centroid       the "average frequency" of the shaking (Hz)
      peak_hz        the strongest frequency (Hz)
    """
    nan = {f"{prefix}_{k}": np.nan for k in
           ["std", "ptp", "iqr", "skew", "kurt", "jerk", "centroid", "peak_hz"]}
    for lo, hi in FREQ_BANDS:
        nan[f"{prefix}_band_{lo:g}_{hi:g}hz"] = np.nan
        nan[f"{prefix}_share_{lo:g}_{hi:g}hz"] = np.nan
    if len(x) < MIN_SAMPLES or not np.isfinite(fs):
        return nan

    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    q75, q25 = np.percentile(x, [75, 25])
    s = pd.Series(x)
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
    used = freqs >= FREQ_BANDS[0][0]
    total = power[used].sum()
    for lo, hi in FREQ_BANDS:
        band = (freqs >= lo) & (freqs < hi)
        f[f"{prefix}_band_{lo:g}_{hi:g}hz"] = power[band].mean() if band.any() else np.nan
        f[f"{prefix}_share_{lo:g}_{hi:g}hz"] = power[band].sum() / total if total > 0 else np.nan
    if total > 0:
        f[f"{prefix}_centroid"] = (freqs[used] * power[used]).sum() / total
        f[f"{prefix}_peak_hz"] = freqs[used][power[used].argmax()]
    else:
        f[f"{prefix}_centroid"] = f[f"{prefix}_peak_hz"] = np.nan
    return f


def xyz_features(part, prefix):
    """
    A 3-axis sensor: the full family on the magnitude (direction-free), plus
    the spread of each axis (depends on how the phone sits; every rider kept
    the same mount in DC2).
    """
    fs = _rate(part.t.to_numpy())
    mag = np.sqrt(part.x**2 + part.y**2 + part.z**2).to_numpy()
    f = signal_features(mag, fs, f"{prefix}__mag")
    for ax in "xyz":
        f[f"{prefix}__{ax}_std"] = part[ax].std() if len(part) >= MIN_SAMPLES else np.nan
    return f


def baro_features(part):
    """
    Barometer (~1 Hz), over SLOW_CONTEXT_S around the window:
      slope       pressure change per second (climbing or descending)
      resid_std   pressure wobble around that trend
    The absolute pressure is left out: it tells the weather and the place.
    """
    if len(part) < 3:
        return {"baro__slope": np.nan, "baro__resid_std": np.nan}
    t, p = part.t.to_numpy(), part.pressure.to_numpy()
    coef = np.polyfit(t - t.mean(), p, 1)
    resid = p - np.polyval(coef, t - t.mean())
    return {"baro__slope": coef[0], "baro__resid_std": resid.std()}


def gps_features(part, t0, t1):
    """
    GPS (~1 Hz), over SLOW_CONTEXT_S around the window:
      speed_kmh     average speed in the window itself
      speed_std     how much the speed varies
      speed_slope   speeding up or braking (km/h per second)
      turn_rate     how much the heading changes (degrees per second)
    Position, altitude and GPS accuracy are left out: they tell the place
    (e.g. tall buildings around old cobblestone streets), not the surface.
    """
    out = {"gps__speed_kmh": np.nan, "gps__speed_std": np.nan,
           "gps__speed_slope": np.nan, "gps__turn_rate": np.nan}
    ok = part[part.speed >= 0]
    if len(ok) < 2:
        return out
    kmh = ok.speed.to_numpy() * 3.6
    t = ok.t.to_numpy()
    inside = (t >= t0) & (t < t1)
    out["gps__speed_kmh"] = kmh[inside].mean() if inside.any() else np.interp((t0 + t1) / 2, t, kmh)
    out["gps__speed_std"] = kmh.std()
    out["gps__speed_slope"] = np.polyfit(t - t.mean(), kmh, 1)[0] if len(ok) >= 3 else np.nan
    b = part[(part.bearing >= 0)]
    if len(b) >= 2:
        heading = np.unwrap(np.deg2rad(b.bearing.to_numpy()))
        dt = np.diff(b.t.to_numpy())
        rate = np.abs(np.diff(heading)) / np.where(dt > 0, dt, np.nan)
        out["gps__turn_rate"] = np.rad2deg(np.nanmean(rate))
    return out


def _rate(t):
    dur = t[-1] - t[0] if len(t) > 1 else 0
    return (len(t) - 1) / dur if dur > 0 else np.nan


# ---------------------------------------------------------------------------
# Loading and the window table
# ---------------------------------------------------------------------------

def load_streams(zip_path, sensors):
    """
    The raw sensor tables needed for `sensors`, with t = seconds since start.
    A sensor whose file is missing or empty is simply not in the result.
    """
    out = {}
    for s in sensors:
        df = sd.read_sensor(zip_path, {**SENSORS, **OTHER_SIGNALS}[s])
        if df is None or df.empty:
            continue
        out[s] = df.rename(columns={"seconds_elapsed": "t"}).sort_values("t").reset_index(drop=True)
    return out


def window_sensor_features(streams, sensor, t0, t1):
    """All features of one sensor for the window [t0, t1)."""
    df = streams.get(sensor)
    if sensor in ("baro", "gps"):
        mid = (t0 + t1) / 2
        lo, hi = mid - SLOW_CONTEXT_S / 2, mid + SLOW_CONTEXT_S / 2
    else:
        lo, hi = t0, t1
    if df is None:
        part = None
    else:
        t = df.t.to_numpy()
        part = df.iloc[np.searchsorted(t, lo):np.searchsorted(t, hi)]

    if sensor in XYZ_SENSORS:
        return xyz_features(part if part is not None else pd.DataFrame(columns=list("txyz")), sensor)
    if sensor == "baro":
        return baro_features(part if part is not None else pd.DataFrame(columns=["t", "pressure"]))
    if sensor == "gps":
        return gps_features(part if part is not None else
                            pd.DataFrame(columns=["t", "speed", "bearing"]), t0, t1)
    raise ValueError(sensor)


def add_sensor_features(win, labels, sensors=None):
    """
    A copy of `win` (the window table from windows.py) with the features of
    every sensor added as columns named "<sensor>__<feature>",
    e.g. "gyro__mag_std".
    """
    sensors = list(sensors or SENSORS)
    zips = labels.set_index("uploadId")["zip_path"]
    rows = []
    for upload, part in win.groupby("uploadId", sort=False, observed=True):
        streams = load_streams(zips[upload], sensors)
        for idx, t0 in zip(part.index, part["t_start"]):
            f = {"_idx": idx}
            for s in sensors:
                f.update(window_sensor_features(streams, s, t0, t0 + w.WINDOW_S))
            rows.append(f)
    feats = pd.DataFrame(rows).set_index("_idx").sort_index()
    feats.index.name = None
    return win.join(feats)


def sensor_groups(win, sensors):
    """{sensor: [its feature columns]} for the sensors in `sensors`."""
    return {s: [c for c in win.columns if c.startswith(f"{s}__")] for s in sensors}


def columns_for(groups, sensors):
    """All feature columns of a set of sensors."""
    return [c for s in sensors for c in groups[s]]
