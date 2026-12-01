"""
Figures for the report: one style for all of them.

Colours: blue = as recorded, orange = evened out per rider (the two data
versions appear in almost every figure). Text stays grey/black; colour only
marks which version a bar or point belongs to.
"""

import matplotlib.pyplot as plt
import numpy as np

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"
VERSION_COLOURS = {"as recorded": "#2a78d6", "evened out": "#eb6834"}

NAMES = {
    "acc": "Accelerometer", "gyro": "Gyroscope", "mag": "Magnetometer",
    "baro": "Barometer", "gps": "GPS", "all 5": "All 5 sensors",
    "acc + gyro": "Acc. + gyro.", "current 15 features": "Earlier 15 features",
    "acc_user": "User acc. (phone)", "all minus acc": "All but accelerometer",
}
SHORT = {"acc": "acc", "gyro": "gyro", "mag": "mag", "baro": "baro", "gps": "GPS"}


def nice(name):
    """Readable label: 'all minus gyro' -> 'All but gyroscope', 'acc + mag' -> 'Accelerometer + Magnetometer'."""
    if name in NAMES:
        return NAMES[name]
    if name.startswith("all minus "):
        return "All but " + NAMES.get(name[10:], name[10:]).lower()
    if " + " in name:
        return " + ".join(NAMES.get(p, p) for p in name.split(" + "))
    return name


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


def bars_by_version(df, title, xlabel="Balanced accuracy (every stretch counts equally)",
                    chance=None, value_fmt="{:.2f}"):
    """
    Horizontal grouped bars. df: index = model name, columns = versions.
    Rows are drawn top to bottom in df's order.
    """
    n, k = len(df), len(df.columns)
    fig, ax = plt.subplots(figsize=(6.4, 0.55 * n + 1.1))
    h = 0.8 / k
    y = np.arange(n)[::-1]
    for i, v in enumerate(df.columns):
        pos = y + (k - 1) / 2 * h - i * h
        ax.barh(pos, df[v], height=h - 0.04, color=VERSION_COLOURS.get(v, INK_2), label=v)
        for p, val in zip(pos, df[v]):
            ax.text(val + (0.005 if val >= 0 else -0.005), p, value_fmt.format(val), va="center",
                    ha="left" if val >= 0 else "right", fontsize=8, color=INK_2)
    ax.set_yticks(y, [nice(s) for s in df.index])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color=INK_2, lw=0.8)
    if chance is not None:
        ax.axvline(chance, color=INK_2, lw=1, ls="--")
        ax.text(chance, n - 0.45, " chance", color=INK_2, fontsize=8, va="bottom")
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    if k > 1:
        ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    return fig


def forest(comp, title=None, xlabel="Difference in balanced accuracy (A − B), 95% interval",
           legend_below=False):
    """
    Paired bootstrap results as a forest plot.
    comp: DataFrame with columns a, b, version, diff, ci_low, ci_high, significant.
    Filled point = interval excludes 0 (significant); hollow = it doesn't.
    title=None: no title (the report caption says it instead).
    legend_below=True: legend under the plot, so it can't cover an interval.
    """
    pairs = list(dict.fromkeys(zip(comp["a"], comp["b"])))
    versions = list(dict.fromkeys(comp["version"]))
    fig, ax = plt.subplots(figsize=(6.4, 0.6 * len(pairs) + 1.2))
    y = np.arange(len(pairs))[::-1]
    off = np.linspace(0.15, -0.15, len(versions)) if len(versions) > 1 else [0]
    for v, o in zip(versions, off):
        c = VERSION_COLOURS.get(v, INK_2)
        part = comp[comp["version"] == v].set_index(["a", "b"]).reindex(pairs)
        yy = y + o
        ax.hlines(yy, part["ci_low"], part["ci_high"], color=c, lw=2)
        sig = part["significant"].astype(bool).to_numpy()
        ax.scatter(part["diff"].to_numpy()[sig], yy[sig], s=40, color=c, zorder=3, label=v)
        ax.scatter(part["diff"].to_numpy()[~sig], yy[~sig], s=40, facecolor=SURFACE, edgecolor=c,
                   linewidth=1.5, zorder=3)
    ax.axvline(0, color=INK_2, lw=1)
    ax.set_yticks(y, [f"{nice(a)}  vs  {nice(b)}" for a, b in pairs])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    if title:
        ax.set_title(title)
    shown = versions if len(versions) > 1 else []   # one version: no need to name it
    handles = [plt.Line2D([], [], marker="o", ls="", color=VERSION_COLOURS.get(v, INK_2)) for v in shown]
    handles.append(plt.Line2D([], [], marker="o", ls="", mfc=SURFACE, mec=INK_2, mew=1.5))
    place = ({"loc": "upper center", "bbox_to_anchor": (0.5, -0.65 / (0.6 * len(pairs))), "ncol": len(handles)}
             if legend_below else {"loc": "best"})
    ax.legend(handles, shown + ["hollow: interval includes 0"], fontsize=8, **place)
    fig.tight_layout()
    return fig


def steps_line(steps, title, ylabel="Balanced accuracy\n(every stretch counts equally)", chance=None):
    """
    Forward selection. steps: {version: [(sensor added, score), ...]}.
    The order can differ per version, so every point is labelled with the sensor it added.
    The y-axis runs from 0 to 1 (like the bar charts start at 0), so small
    differences between steps don't look bigger than they are.
    """
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.set_ylim(0, 1)
    if chance is not None:
        ax.axhline(chance, color=INK_2, lw=1, ls="--")
        # 3.6 points (0.05 in) above the line, so the label doesn't touch it
        ax.annotate("chance ", (0.98, chance), xycoords=ax.get_yaxis_transform(),
                    xytext=(0, 3.6), textcoords="offset points",
                    color=INK_2, fontsize=8, va="bottom", ha="right")
    for j, (v, st) in enumerate(steps.items()):
        x = np.arange(1, len(st) + 1)
        sc = [s for _, s in st]
        c = VERSION_COLOURS.get(v, INK_2)
        ax.plot(x, sc, marker="o", ms=6, lw=2, color=c, label=v)
        for xi, (sensor, s) in zip(x, st):
            ax.annotate(("" if xi == 1 else "+") + SHORT.get(sensor, sensor),
                        (xi, s), xytext=(0, 8 if j == 0 else -14), textcoords="offset points",
                        ha="center", fontsize=8, color=INK_2)
    ax.set_xticks(range(1, max(len(s) for s in steps.values()) + 1))
    ax.set_xlabel("Number of sensors (best sensor added at each step)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if len(steps) > 1:
        ax.legend(fontsize=8)
    fig.tight_layout()
    return fig
