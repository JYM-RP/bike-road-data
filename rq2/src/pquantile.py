"""
Rider normalisation: P-quantile scaling, per rider, with a label-free "smooth riding"-baseline.

Makes the vibration features independent of the rider's setup (phone, mount, bike).

The problem: in pilot 2 all three riders rode the same day 2 roads at about
the same speed, but one setup measured ~1.4-1.7x the shaking of another. A
model trained on one setup then reads "amplified rough asphalt" as cobblestone.

The idea: if a setup amplifies everything by a factor k, its
calm, smooth riding is amplified by k too. So we estimate each rider's
"smooth riding" level WITHOUT labels, as a low percentile (default P10) of
their own windows, and divide their amplitude features by it. The factor k
cancels.

    import pquantile as pq
    amp = pq.amplitude_features(vibration)
    win_p10, baselines = pq.normalise_per_rider(win, amp)

Notes:
- Only amplitude-type features are divided (AMPLITUDE_FEATURES): std, ptp,
  iqr, jerk, the band energies and the per-axis std. Shape features without a
  unit (skewness, kurtosis, band shares, centroid, peak frequency) don't change
  when the signal is multiplied by a factor, so they are left alone
  (SCALE_FREE_FEATURES).
- For a power or a variance (amplitude squared, like the band energies),
  dividing by its own P10 is still right: the factor becomes k**2 on both
  sides and cancels too.
- No labels are used, so the baseline may also be computed for the test
  rider. That is realistic: a new app user's baseline would come from their
  own unlabelled rides.

RQ2 compares this with the generic per-rider z-score in zscore.py.
"""

import pandas as pd

RIDER_COL = "userId"   # in pilot 2, one userId = one rider + phone + mount + bike

# The features of features.py (19 per fast sensor), sorted into two groups.
# Column names are "<sensor>__mag_<feature>" (computed on the magnitude) or
# "<sensor>__<axis>_std" (per axis), e.g. "acc__mag_std", "acc__x_std".
# Amplitude: has the unit of the signal (m/s^2) or its square (band energies),
# so it grows by k (or k**2) when the setup amplifies by k. Jerk (change per
# second) grows by k too.
AMPLITUDE_FEATURES = {"std", "ptp", "iqr", "jerk"}
AMPLITUDE_PREFIXES = ("band_",)       # band_<lo>_<hi>hz, one per features.FREQ_BANDS
AXIS_FEATURES = {"x_std", "y_std", "z_std"}
# Scale-free: no unit, unchanged when the signal is multiplied by a factor.
SCALE_FREE_FEATURES = {"skew", "kurt", "centroid", "peak_hz"}
SCALE_FREE_PREFIXES = ("share_",)     # share_<lo>_<hi>hz: a band's share of the total


def is_amplitude(col):
    """True for an amplitude-type feature, False for a scale-free one. Error for anything unknown."""
    name = col.split("__", 1)[-1]          # "mag_std", "x_std", "mag_band_0.5_5hz", ...
    if name in AXIS_FEATURES:
        return True
    if name.startswith("mag_"):
        f = name[len("mag_"):]
        if f in AMPLITUDE_FEATURES or f.startswith(AMPLITUDE_PREFIXES):
            return True
        if f in SCALE_FREE_FEATURES or f.startswith(SCALE_FREE_PREFIXES):
            return False
    raise ValueError(f"{col!r} is not classified as amplitude or scale-free; add it in pquantile.py")


def amplitude_features(features):
    """The amplitude-type features in `features`, in the same order."""
    return [f for f in features if is_amplitude(f)]


def rider_baselines(win, features, rider_col=RIDER_COL, q=0.10, min_speed_kmh=5,
                    speed_col="speed_kmh"):
    """
    Each rider's "smooth riding" level per feature: the q-quantile of that
    rider's own windows (q=0.10 is P10, q=0.5 the median), using only windows
    at min_speed_kmh or faster, so stops and starts don't pull it down
    (min_speed_kmh=None uses all windows). Uses no labels.
    Returns a table with one row per rider and one column per feature.
    """
    rows = win if min_speed_kmh is None else win[win[speed_col] >= min_speed_kmh]
    return rows.groupby(rider_col, observed=True)[features].quantile(q)


def normalise_per_rider(win, features, rider_col=RIDER_COL, q=0.10, min_speed_kmh=5,
                        speed_col="speed_kmh", baselines=None):
    """
    Divide each rider's amplitude features by that rider's own baseline.

    win            the window table (one row per window)
    features       the columns to divide. Pass amplitude features only, e.g.
                   amplitude_features(vibration); all other columns are copied
                   unchanged
    rider_col      the column that says whose setup a window comes from
    q              which quantile of the rider's windows is the baseline
                   (0.10 = P10, the default; 0.5 = the median)
    min_speed_kmh  windows slower than this are left out when the baseline is
                   estimated (they are still normalised and returned)
    speed_col      the column with the window's speed in km/h
    baselines      optional ready-made table (rider x feature) to use instead
                   of estimating one, e.g. an "oracle" baseline from labelled
                   smooth asphalt. Then q and min_speed_kmh are ignored.

    Returns (win_norm, baselines):
      win_norm   a copy of `win` with `features` divided by the rider's baseline
      baselines  the baseline per rider and feature that was used

    Raises ValueError if a rider has no baseline, or a baseline is zero or
    missing, instead of quietly producing inf/nan features.
    """
    if baselines is None:
        baselines = rider_baselines(win, features, rider_col, q, min_speed_kmh, speed_col)
    baselines = baselines[features]

    missing = set(win[rider_col].unique()) - set(baselines.index)
    if missing:
        raise ValueError(f"No baseline for riders {sorted(missing)} "
                         f"(no windows at {min_speed_kmh} km/h or faster?)")
    bad = [(r, f) for r in baselines.index for f in features if not baselines.at[r, f] > 0]
    if bad:
        raise ValueError(f"Baseline is zero or missing for (rider, feature): {bad}")

    out = win.copy()
    per_window = baselines.reindex(win[rider_col].to_numpy()).to_numpy()
    out[features] = win[features].to_numpy() / per_window
    return out, baselines
