"""
RQ1: which handlebar-phone sensors are most informative for surface type and
road condition?

Every fast sensor gets the SAME features. Every set of sensors is tested with
the same random forest, the same folds (grouped by stretch) and the same score.
Only the sensors change.

The five sensors, as raw as Sensor Logger gives them, so one sensor's numbers
don't contain another sensor:
    acc   AccelerometerUncalibrated   gravity included, m/s^2, ~100 Hz
    gyro  GyroscopeUncalibrated       rad/s, ~100 Hz
    mag   MagnetometerUncalibrated    microtesla, ~100 Hz
    baro  Barometer                   air pressure, ~1 Hz
    gps   Location                    speed and heading, ~1 Hz

Most features describe how a signal CHANGES, not its absolute level. Absolute
air pressure, magnetic field or position could tell the model which place or
phone it is. The exception is mean GPS speed.
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

import model as m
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
XYZ_SENSORS = {"acc", "gyro", "mag"}

# The slow sensors (barometer, GPS) only give ~2 samples in a 2 s window,
# so their features use a wider stretch of time around the window's middle.
SLOW_CONTEXT_S = 10.0

MIN_SAMPLES = 20   # a fast sensor needs at least this many samples in a window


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
      band_*         energy in each frequency band (FREQ_BANDS in windows.py)
      share_*        the same, as a share of the total: the SHAPE of the
                     shaking, unchanged if a phone mount amplifies everything
      centroid       the "average frequency" of the shaking (Hz)
      peak_hz        the strongest frequency (Hz)
    """
    nan = {f"{prefix}_{k}": np.nan for k in
           ["std", "ptp", "iqr", "skew", "kurt", "jerk", "centroid", "peak_hz"]}
    for lo, hi in w.FREQ_BANDS:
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
    used = freqs >= w.FREQ_BANDS[0][0]
    total = power[used].sum()
    for lo, hi in w.FREQ_BANDS:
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
        df = sd.read_sensor(zip_path, SENSORS[s])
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


# ---------------------------------------------------------------------------
# Cross-validation that keeps per-stretch results
# ---------------------------------------------------------------------------

def run_cv(win, features, n_repeats=m.N_REPEATS, n_splits=m.PILOT2_N_SPLITS,
           group_col=m.PILOT2_GROUP_COL, permute=None, target="surface"):
    """
    The shared DC2 cross-validation (same folds as model.evaluate with
    group_col="stretch"), repeated `n_repeats` times.

    target  the column to predict: "surface" (default), or "label" for
            flat vs rough asphalt (pass only the asphalt windows).

    Returns a dict:
      correct     DataFrame, one row per window, one column per repeat:
                  True where that repeat's model got the window right
      permuted    only if `permute` is given ({sensor: [cols]}): the same,
                  but with that sensor's columns shuffled in the test fold.
                  All of a sensor's columns are shuffled TOGETHER, so the
                  sensor loses its information as a whole and correlated
                  features can't cover for each other.
    """
    X = win[features].to_numpy()
    y = win[target].astype(str).to_numpy()
    groups = win[group_col].to_numpy()
    pos = {c: i for i, c in enumerate(features)}

    correct = np.zeros((len(win), n_repeats), dtype=bool)
    perm = {s: np.zeros((len(win), n_repeats), dtype=bool) for s in (permute or {})}
    for seed in range(n_repeats):
        folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        rng = np.random.default_rng(seed)
        for train, test in folds.split(X, y, groups=groups):
            assert not set(groups[train]) & set(groups[test])
            clf = m.make_model(seed).fit(X[train], y[train])
            correct[test, seed] = clf.predict(X[test]) == y[test]
            for s, cols in (permute or {}).items():
                Xp = X[test].copy()
                idx = [pos[c] for c in cols]
                Xp[:, idx] = Xp[rng.permutation(len(test))][:, idx]
                perm[s][test, seed] = clf.predict(Xp) == y[test]

    def frame(a):
        return pd.DataFrame(a, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])

    out = {"correct": frame(correct)}
    if permute:
        out["permuted"] = {s: frame(a) for s, a in perm.items()}
    return out


def run_cv_new_rider(win, features, n_repeats=3, n_splits=m.PILOT2_N_SPLITS,
                     group_col=m.PILOT2_GROUP_COL, rider_col="userId"):
    """
    New rider AND new road: the crowdsourcing case.

    The same stretch folds as run_cv. Inside each fold, every rider takes a
    turn as the test rider: the model trains on the OTHER riders' windows on
    the training stretches, and is tested on the test rider's windows on the
    test stretches. So every window is predicted by a model that has seen
    neither its road nor its rider/phone/mount.

    Leaving a rider out also removes about a third of the training windows.
    So the same loop also trains a control model that may use the test
    rider's other stretches, but on a random sample of exactly the same
    size. The gap between the two is the effect of the rider, not of
    having less data.

    Returns {"new_rider": correct, "seen_rider_same_size": correct}, each a
    DataFrame like run_cv's "correct" (one row per window, one column per repeat).
    """
    X = win[features].to_numpy()
    y = win["surface"].astype(str).to_numpy()
    groups = win[group_col].to_numpy()
    riders = win[rider_col].astype(str).to_numpy()

    new = np.zeros((len(win), n_repeats), dtype=bool)
    ctrl = np.zeros((len(win), n_repeats), dtype=bool)
    for seed in range(n_repeats):
        folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        rng = np.random.default_rng(seed)
        for train, test in folds.split(X, y, groups=groups):
            for r in np.unique(riders):
                te = test[riders[test] == r]
                if len(te) == 0:
                    continue
                tr_new = train[riders[train] != r]
                tr_ctrl = rng.choice(train, size=len(tr_new), replace=False)
                assert not set(riders[tr_new]) & {r}
                assert not set(groups[tr_new]) & set(groups[te])
                new[te, seed] = m.make_model(seed).fit(X[tr_new], y[tr_new]).predict(X[te]) == y[te]
                ctrl[te, seed] = m.make_model(seed).fit(X[tr_ctrl], y[tr_ctrl]).predict(X[te]) == y[te]

    def frame(a):
        return pd.DataFrame(a, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])

    return {"new_rider": frame(new), "seen_rider_same_size": frame(ctrl)}


def per_stretch(win, correct, target="surface"):
    """
    Share of windows correct per stretch (averaged over repeats), with the
    stretch's class (`target`: its surface, or flat/poor_pavement) as the
    first index level.
    """
    df = pd.DataFrame({"stretch": win["stretch"].astype(str),
                       target: win[target].astype(str),
                       "correct": correct.mean(axis=1)})
    return df.groupby([target, "stretch"])["correct"].mean()


def stretch_score(ps):
    """
    Balanced accuracy where every stretch counts equally (the same score as
    balanced_accuracy_per_stretch in model.py): average the stretches per
    surface, then average the surfaces.
    """
    return ps.groupby(level=0).mean().mean()


def window_score(win, correct, target="surface"):
    """The usual balanced accuracy (each class counts equally, windows within it), averaged over repeats."""
    surf = win[target].astype(str).to_numpy()
    per_rep = [pd.Series(correct[c].to_numpy()).groupby(surf).mean().mean() for c in correct]
    return float(np.mean(per_rep))


def summarise(win, correct, name, target="surface"):
    """One row: both scores and the share correct per class (surface, or flat/poor_pavement)."""
    ps = per_stretch(win, correct, target)
    row = {"window_bal_acc": window_score(win, correct, target), "stretch_bal_acc": stretch_score(ps)}
    row.update({f"{s}": v for s, v in ps.groupby(level=0).mean().items()})
    return pd.DataFrame([row], index=[name])


def bootstrap_diff(ps_a, ps_b, n_boot=5000, seed=0):
    """
    Is set A really better than set B? Paired comparison on the same stretches.

    Draws stretches with replacement WITHIN each surface (so each surface
    keeps its number of stretches), and computes stretch_score(A) - stretch_score(B)
    on the same draw. Returns the observed difference, a 95% interval, and the
    share of draws where A was not better.

    With only 4 gravel and 4 cobblestone stretches this interval is rough,
    but it is honest about the main uncertainty: which roads we happened to ride.
    """
    rng = np.random.default_rng(seed)
    a, b = ps_a.sort_index(), ps_b.reindex(ps_a.sort_index().index)
    surfaces = a.index.get_level_values(0)
    blocks = {s: np.flatnonzero(surfaces == s) for s in pd.unique(surfaces)}
    av, bv = a.to_numpy(), b.to_numpy()
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        sa, sb = [], []
        for idx in blocks.values():
            pick = rng.choice(idx, size=len(idx), replace=True)
            sa.append(av[pick].mean())
            sb.append(bv[pick].mean())
        diffs[i] = np.mean(sa) - np.mean(sb)
    obs = stretch_score(a) - stretch_score(b)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": obs, "ci_low": lo, "ci_high": hi, "share_not_better": (diffs <= 0).mean()}


def bootstrap_diff_vs_best(ps_a, others, n_boot=5000, seed=0):
    """
    Is A better than ALL the others? One test instead of one per competitor.

    Same redraws as bootstrap_diff (stretches with replacement within each
    surface), but on each draw: stretch_score(A) minus the HIGHEST score among
    `others` ({name: per-stretch scores}) on that same draw. A only counts as
    better if it beats whichever other model is best on that draw.

    Returns the observed difference (A minus the best other), the 95%
    interval, the share of draws where A was not better (a one-sided p),
    and which other model was best on the full data.
    """
    rng = np.random.default_rng(seed)
    a = ps_a.sort_index()
    names = list(others)
    o = np.vstack([others[n].reindex(a.index).to_numpy() for n in names])   # (models, stretches)
    surfaces = a.index.get_level_values(0)
    blocks = [np.flatnonzero(surfaces == s) for s in pd.unique(surfaces)]
    av = a.to_numpy()
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        picks = [rng.choice(idx, size=len(idx), replace=True) for idx in blocks]
        sa = np.mean([av[p].mean() for p in picks])
        so = np.mean([o[:, p].mean(axis=1) for p in picks], axis=0)   # one score per other model
        diffs[i] = sa - so.max()
    other_scores = {n: stretch_score(others[n]) for n in names}
    best = max(other_scores, key=other_scores.get)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": stretch_score(a) - other_scores[best], "ci_low": lo, "ci_high": hi,
            "share_not_better": (diffs <= 0).mean(), "best_other": best}
