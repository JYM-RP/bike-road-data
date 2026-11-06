"""
Even out differences between riders/phones/mounts.

In pilot 2, the Study Owner phone had a looser mount. On the same roads it
shakes about twice as much as the other two phones, and its gyroscope x
wobbles ~17x more. A model can then partly learn "this phone" instead of
"this surface".

The fix here: rescale each rider's data to the same overall level, using
only that rider's own windows and NO labels. So it's like the app saying
"your phone shakes about this much in general" after a few rides, which
would also work when crowdsourcing.

    import rider_norm as rn
    win_n = rn.normalise_features(win, vibration)        # for the forest / MLP
    X_n = rn.normalise_sequences(X_seq, win["userId"])   # for the GRU / LSTM

Note: the statistics use all of a rider's windows, also the ones that end up
in the test fold. That's fine because no labels are used, and in a real app
the rider's other rides would be available too.
"""

import numpy as np

RIDER_COL = "userId"   # in pilot 2, one userId = one rider + phone + bike + mount


def normalise_features(win, features, by=RIDER_COL):
    """
    A copy of `win` where every feature is rescaled per rider: subtract that
    rider's average, divide by that rider's spread (a z-score per rider).
    A value of +1 then means "one spread above what this rider usually has",
    whatever phone or mount they use.
    """
    out = win.copy()
    grouped = win.groupby(by, observed=True)[features]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    out[features] = ((win[features] - mean) / std).fillna(0.0)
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
