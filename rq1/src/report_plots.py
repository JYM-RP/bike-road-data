"""Figures for the RQ1 part of the report, all in the same style."""

import matplotlib.pyplot as plt
import numpy as np

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"
BLUE = "#2a78d6"

NAMES = {
    "acc": "Accelerometer", "gyro": "Gyroscope", "mag": "Magnetometer",
    "baro": "Barometer", "gps": "GPS", "all 5": "All 5 sensors",
    "acc + gyro": "Acc. + gyro.",
}
SHORT = {"acc": "acc", "gyro": "gyro", "mag": "mag", "baro": "baro", "gps": "GPS"}


def style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "serif",   # matches the report; also needed for the .pgf versions to be laid out right
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False,
    })


def forest(comp):
    """
    The difference between pairs of models, with 95% intervals.
    comp: DataFrame with columns a, b, diff, ci_low, ci_high, significant.
    Filled point = the interval doesn't include 0 (significant); hollow = it does.
    """
    fig, ax = plt.subplots(figsize=(6.4, 0.6 * len(comp) + 1.2))
    y = np.arange(len(comp))[::-1]
    ax.hlines(y, comp["ci_low"], comp["ci_high"], color=BLUE, lw=2)
    sig = comp["significant"].astype(bool).to_numpy()
    diff = comp["diff"].to_numpy()
    ax.scatter(diff[sig], y[sig], s=40, color=BLUE, zorder=3)
    ax.scatter(diff[~sig], y[~sig], s=40, facecolor=SURFACE, edgecolor=BLUE, linewidth=1.5, zorder=3)
    ax.axvline(0, color=INK_2, lw=1)
    ax.set_yticks(y, [f"{NAMES[a]}  vs  {NAMES[b]}" for a, b in zip(comp["a"], comp["b"])])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Difference in balanced accuracy (A − B), 95% interval")
    # Legend under the plot, so it can't cover an interval
    hollow = plt.Line2D([], [], marker="o", ls="", mfc=SURFACE, mec=INK_2, mew=1.5)
    ax.legend([hollow], ["hollow: interval includes 0"], fontsize=8,
              loc="upper center", bbox_to_anchor=(0.5, -0.65 / (0.6 * len(comp))))
    fig.tight_layout()
    return fig


def steps_line(steps, title, chance):
    """
    Forward selection. steps: [(sensor added, score), ...].
    The y-axis runs from 0 to 1, so small differences between steps don't look
    bigger than they are.
    """
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.set_ylim(0, 1)
    ax.axhline(chance, color=INK_2, lw=1, ls="--")
    # 3.6 points (0.05 in) above the line, so the label doesn't touch it
    ax.annotate("chance ", (0.98, chance), xycoords=ax.get_yaxis_transform(),
                xytext=(0, 3.6), textcoords="offset points",
                color=INK_2, fontsize=8, va="bottom", ha="right")
    x = np.arange(1, len(steps) + 1)
    ax.plot(x, [score for _, score in steps], marker="o", ms=6, lw=2, color=BLUE)
    for xi, (sensor, score) in zip(x, steps):
        ax.annotate(("" if xi == 1 else "+") + SHORT[sensor], (xi, score), xytext=(0, 8),
                    textcoords="offset points", ha="center", fontsize=8, color=INK_2)
    ax.set_xticks(x)
    ax.set_xlabel("Number of sensors (best sensor added at each step)")
    ax.set_ylabel("Balanced accuracy\n(every stretch counts equally)")
    ax.set_title(title)
    fig.tight_layout()
    return fig
