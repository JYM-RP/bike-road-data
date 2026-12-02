"""
Even out differences between riders/phones/mounts.

In pilot 2, the Study Owner phone had a looser mount. On the same roads it
shakes about twice as much as the other two phones, and its gyroscope x
wobbles ~17x more. A model can then partly learn "this phone" instead of
"this surface".

This module holds the common per-rider standardisation (z-score): rescale
each rider's data to the same overall level, using only that rider's own
windows and NO labels. It is a generic method that makes no assumption about
how a setup changes the signal. Notebook 12 compares it side by side with
P10 scaling (normalise.py), which assumes one gain factor per setup. Like
the app saying "your phone shakes about this much in general" after a few
rides, it would also work when crowdsourcing.

    import rider_norm as rn
    win_n = rn.normalise_features(win, vibration)        # for the forest / MLP
    X_n = rn.normalise_sequences(X_seq, win["userId"])   # for the GRU / LSTM

Note: the statistics use all of a rider's windows, also the ones that end up
in the test fold. That's fine because no labels are used, and in a real app
the rider's other rides would be available too.
"""

import numpy as np
import pandas as pd

RIDER_COL = "userId"   # in pilot 2, one userId = one rider + phone + bike + mount


def normalise_features(win, features, by=RIDER_COL):
    """
    A copy of `win` where every feature is rescaled per rider: subtract that
    rider's average, divide by that rider's spread (a z-score per rider, the
    common per-rider standardisation).
    A value of +1 then means "one spread above what this rider usually has",
    whatever phone or mount they use.
    """
    out = win.copy()
    grouped = win.groupby(by, observed=True)[features]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    out[features] = ((win[features] - mean) / std).fillna(0.0)
    return out


# ---------------------------------------------------------------------------
# Other ways of evening out (compared in notebook 11)
# ---------------------------------------------------------------------------

# Features that don't change when a mount amplifies all shaking by the same
# factor: they describe the SHAPE of the shaking, not its size.
SCALE_FREE_MARKERS = ("_skew", "_kurt", "_share_", "_centroid", "_peak_hz")

# Speed bands (km/h) for "zscore_speed". DC2's slow/normal/fast medians were
# about 11, 15 and 20 km/h, so these edges sit between them.
SPEED_EDGES = [13.0, 17.5]

# "reference": the rider's calm windows. 0.2 = the level that 20% of the
# rider's windows are below, which is roughly their smooth asphalt.
REF_QUANTILE = 0.2

METHODS = {
    "none": "nothing, as recorded",
    "zscore": "minus the rider's average, divided by the rider's spread (what normalise_features does)",
    "robust": "the same with median and middle 50% (IQR) instead of average and spread",
    "scale": "size features divided by the rider's median; shape features left alone",
    "reference": "size features divided by the rider's calm level (20th percentile); shape features left alone",
    "zscore_speed": "zscore, but separately per rider AND speed band",
    "zscore_ride": "zscore per ride instead of per rider (no user ID needed)",
}


def is_scale_free(col):
    """True for features that describe the shape of the shaking, not its size."""
    return any(k in col for k in SCALE_FREE_MARKERS)


def group_keys(win, method, by=RIDER_COL):
    """Which windows share one set of statistics for this method."""
    if method == "zscore_ride":
        return win["uploadId"].astype(str)
    keys = win[by].astype(str)
    if method == "zscore_speed":
        band = np.digitize(win["speed_kmh"].to_numpy(), SPEED_EDGES)
        keys = keys + "_speed" + pd.Series(band, index=win.index).astype(str)
    return keys


def normalise(win, features, method="zscore", by=RIDER_COL, stats_rows=None, ref_q=REF_QUANTILE):
    """
    A copy of `win` with `features` evened out by `method` (see METHODS).

    stats_rows: optional True/False per window. The statistics (average,
    median, ...) are then computed only from those windows, but applied to
    ALL of the rider's windows. Used to simulate a rider whose known windows
    are mostly one surface, or only their first few minutes.

    No labels are used, except by the caller when choosing stats_rows for a
    simulation.
    """
    out = win.copy()
    if method == "none":
        return out
    keys = group_keys(win, method, by)
    base_idx = win.index if stats_rows is None else win.index[np.asarray(stats_rows)]
    g = win.loc[base_idx, features].groupby(keys[base_idx])

    if method in ("scale", "reference"):
        cols = [c for c in features if not is_scale_free(c)]
        level = g[cols].quantile(0.5 if method == "scale" else ref_q)
        level = level.where(level > 0)
        out[cols] = (win[cols].to_numpy() / level.reindex(keys).to_numpy())
        out[cols] = out[cols].fillna(1.0)
        return out

    if method == "robust":
        center = g.median()
        spread = g.quantile(0.75) - g.quantile(0.25)
    elif method in ("zscore", "zscore_speed", "zscore_ride"):
        center, spread = g.mean(), g.std()
    else:
        raise ValueError(f"unknown method {method!r}, choose from {list(METHODS)}")
    spread = spread.where(spread > 0)
    out[features] = ((win[features].to_numpy() - center.reindex(keys).to_numpy())
                     / spread.reindex(keys).to_numpy())
    out[features] = out[features].fillna(0.0)
    return out


def normalise_sequences(sequences, riders):
    """
    The same for the raw signal: every channel (acc x/y/z, gyro x/y/z) is
    rescaled per rider to mean 0 and spread 1, over all that rider's windows.
    `riders` has one entry per window (e.g. win["userId"]).
    """
    riders = np.asarray(riders)
    out = np.empty_like(sequences)
    for r in np.unique(riders):
        rows = riders == r
        part = sequences[rows]
        mean = part.mean(axis=(0, 1))
        std = part.std(axis=(0, 1)) + 1e-8
        out[rows] = (part - mean) / std
    return out
