"""
Raw sensor signal per window, for sequence models (GRU, LSTM).

The random forest and the MLP get 18 summary numbers per window. A sequence
model gets the signal itself: for every window, N_STEPS readings in time
order, each with 6 numbers (accelerometer x, y, z and gyroscope x, y, z).

The windows are the SAME as in the window table from windows.py (same start
times, same drop rules). So every sequence belongs to one row of `win`, and
sequence models are tested on exactly the same windows as the random forest.

Usage (in a notebook):
    import sequences as sq
    X_seq = sq.window_sequences(win, recs)     # shape (windows, 200, 6)
"""

import numpy as np

import windows as w

RATE_HZ = 100                          # the grid every window is resampled onto
N_STEPS = int(w.WINDOW_S * RATE_HZ)    # 2 s windows -> 200 steps
CHANNELS = [("acc", "x"), ("acc", "y"), ("acc", "z"),
            ("gyro", "x"), ("gyro", "y"), ("gyro", "z")]


def window_sequences(win, recs, window_s=w.WINDOW_S, n_steps=N_STEPS, channels=CHANNELS):
    """
    One sequence per row of `win`, as a float32 array of shape
    (number of windows, n_steps, number of channels). Row i belongs to win.iloc[i].

    Why resample: the phone doesn't sample at exactly 100 Hz, so a 2 s window
    has 196 samples in one ride and 203 in another. A GRU needs every window
    to have the same length. So we estimate the value at n_steps evenly
    spaced times inside the window (straight line between the two nearest
    readings, np.interp).

    A missing sensor (e.g. no gyroscope in a ride) gives zeros for its channels.
    """
    out = np.zeros((len(win), n_steps, len(channels)), dtype=np.float32)
    offsets = np.arange(n_steps) * (window_s / n_steps)

    for i, (ride, t0) in enumerate(zip(win["uploadId"], win["t_start"])):
        rec = recs[ride]
        grid = t0 + offsets
        for c, (sensor, axis) in enumerate(channels):
            s = rec.get(sensor)
            if s is not None and len(s) > 1:
                out[i, :, c] = np.interp(grid, s["t"].to_numpy(), s[axis].to_numpy())
    return out
