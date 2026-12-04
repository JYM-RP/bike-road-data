"""
RQ3: the raw accelerometer signal per window, for MLP-raw and the GRU.

Every window becomes a fixed grid of N_STEPS samples (2 s at 100 Hz = 200).
The phone does not sample at exactly 100 Hz, so the signal is interpolated
onto the grid. Same windows and same sensor (AccelerometerUncalibrated) as
the features in RQ1.

Two signals per window:
  mag   the magnitude sqrt(x² + y² + z²): does not depend on how the phone
        is turned in the mount. The main input.
  vert  vertical acceleration: the acceleration along the direction of
        gravity. Gravity is estimated as the average of x, y, z over the
        window, so only the accelerometer is used (no Orientation.csv).
        Only for the extra GRU test.

    import signals as sg
    sig = sg.window_signals(data, labels)   # {"mag": array, "vert": array}
"""

import numpy as np

import sensor_study as ss
import windows as w

RATE_HZ = 100
N_STEPS = int(w.WINDOW_S * RATE_HZ)   # 200


def _one_window(acc, t0):
    t = acc.t.to_numpy()
    lo, hi = np.searchsorted(t, [t0, t0 + w.WINDOW_S])
    part = acc.iloc[lo:hi]
    grid = t0 + np.arange(N_STEPS) / RATE_HZ
    xyz = np.column_stack([np.interp(grid, part.t, part[a]) for a in "xyz"])
    mag = np.linalg.norm(xyz, axis=1)
    g = xyz.mean(axis=0)
    vert = xyz @ (g / np.linalg.norm(g))
    return mag, vert


def window_signals(win, labels):
    """
    {"mag": array (windows, N_STEPS), "vert": array (windows, N_STEPS)},
    in the same row order as `win`.
    """
    zips = labels.set_index("uploadId")["zip_path"]
    mag = np.full((len(win), N_STEPS), np.nan)
    vert = np.full((len(win), N_STEPS), np.nan)
    pos = {idx: i for i, idx in enumerate(win.index)}
    for upload, part in win.groupby("uploadId", sort=False, observed=True):
        acc = ss.load_streams(zips[upload], ["acc"])["acc"]
        for idx, t0 in zip(part.index, part["t_start"]):
            mag[pos[idx]], vert[pos[idx]] = _one_window(acc, t0)
    return {"mag": mag, "vert": vert}


def zscore_signal(a, riders):
    """
    Z-score per rider for a signal array (windows, N_STEPS): minus the rider's
    mean, divided by the rider's standard deviation, both over ALL of that
    rider's samples. The same idea as zscore.normalise_features in RQ2, but one
    mean and one spread per rider for the whole signal. No labels are used.
    """
    out = np.empty_like(a)
    riders = np.asarray(riders)
    for r in np.unique(riders):
        rows = riders == r
        out[rows] = (a[rows] - a[rows].mean()) / a[rows].std()
    return out
