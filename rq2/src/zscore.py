"""
Rider normalisation: the common per-rider standardisation (z-score).

Every feature minus the rider's average, divided by the rider's spread, using
only that rider's own windows and NO labels. It is a generic method that makes
no assumption about how a setup (phone, mount, bike) changes the signal. RQ2
compares it with P10 scaling (pquantile.py), which assumes one gain factor per
setup.

    import zscore as zs
    win_z = zs.normalise_features(win, vibration)

Note: the statistics use all of a rider's windows, also the ones that end up
in the test fold. That's fine because no labels are used, and in a real app
the rider's other rides would be available too.
"""

import numpy as np

RIDER_COL = "userId"   # in DC2, one userId = one rider + phone + bike + mount


def normalise_features(win, features, by=RIDER_COL):
    """
    A copy of `win` where every feature is rescaled per rider: subtract that
    rider's average, divide by that rider's spread (a z-score per rider).
    A value of +1 then means "one spread above what this rider usually has",
    whatever phone or mount they use. A feature with zero spread becomes 0.
    """
    out = win.copy()
    grouped = win.groupby(by, observed=True)[features]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    out[features] = ((win[features] - mean) / std).fillna(0.0)
    return out
