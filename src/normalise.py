"""
Make the vibration features independent of the rider's setup (phone, mount, bike).

The problem: in pilot 2 all three riders rode the same day 2 roads at about
the same speed, but one setup measured ~1.5x the shaking of another. A model
trained on one setup then reads "amplified rough asphalt" as cobblestone.

The idea (variant B): if a setup amplifies everything by a factor k, then its
calm, smooth riding is amplified by k too. So we estimate each rider's
"smooth riding" level WITHOUT labels, as a low percentile (default P10) of
their own windows, and divide their amplitude features by it. The factor k
cancels.

    import normalise as nz
    amp = nz.amplitude_features(vibration)
    win_b, baselines = nz.normalise_per_rider(win, amp)

Notes:
- Only amplitude-type features are divided (std, RMS, percentiles, max,
  band powers ...). Shape features with no unit (skewness, kurtosis) do not
  change when the signal is scaled, so they are left alone.
- For a power or a variance (amplitude squared), dividing by its own P10 is
  still right: the factor becomes k**2 on both sides and cancels too.
- No labels are used, so the baseline may also be computed for the test
  rider. That is realistic: a new app user's baseline would come from their
  own unlabelled rides.
"""

import numpy as np
import pandas as pd

RIDER_COL = "userId"   # in pilot 2, one userId = one rider + phone + mount + bike

# Features that don't change when the whole signal is multiplied by a factor
# (they have no unit). Everything else in windows.window_features() is an
# amplitude or a power.
SCALE_FREE_FEATURES = {"acc_skew", "acc_kurt"}


def amplitude_features(features):
    """The features from `features` that scale with the signal (all except SCALE_FREE_FEATURES)."""
    return [f for f in features if f not in SCALE_FREE_FEATURES]


def rider_baselines(win, features, rider_col=RIDER_COL, q=0.10, min_speed_kmh=5,
                    speed_col="speed_kmh"):
    """
    Each rider's "smooth riding" level per feature: the q-quantile of that
    rider's own windows (q=0.10 is P10, q=0.5 the median), using only windows
    at min_speed_kmh or faster, so stops and starts don't pull it down.
    Uses no labels. Returns a table with one row per rider, one column per feature.
    """
    rows = win
    if min_speed_kmh is not None:
        rows = win[win[speed_col] >= min_speed_kmh]
    return rows.groupby(rider_col, observed=True)[features].quantile(q)


def normalise_per_rider(win, features, rider_col=RIDER_COL, q=0.10, min_speed_kmh=5,
                        speed_col="speed_kmh", baselines=None):
    """
    Divide each rider's amplitude features by that rider's own baseline.

    win            the window table (one row per window)
    features       the columns to divide. Pass amplitude features only, e.g.
                   amplitude_features(vibration); other columns are copied unchanged
    rider_col      the column that says whose setup a window comes from
    q              which quantile of the rider's windows is the baseline
                   (0.10 = P10, the default; 0.5 = the median)
    min_speed_kmh  windows slower than this are left out when the baseline is
                   estimated (they are still normalised and returned)
    baselines      optional: a ready-made table (rider x feature) to use
                   instead of estimating one, e.g. an "oracle" baseline from
                   labelled flat asphalt. Then q and min_speed_kmh are ignored.

    Returns (win_norm, baselines):
      win_norm   a copy of `win` with the features divided by the rider's baseline
      baselines  the baseline per rider and feature that was used

    Raises an error if a rider has no baseline, or a baseline is zero or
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
