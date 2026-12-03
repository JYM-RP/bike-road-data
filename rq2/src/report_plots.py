"""Figures for the RQ2 part of the report, in the same style as RQ1 (rq1/src/report_plots.py)."""

import matplotlib.pyplot as plt
import numpy as np

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"
BLUE = "#2a78d6"


def style():
    """The same settings as RQ1, so the figures look alike in the report."""
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "serif",   # matches the report; also needed for the .pgf versions to be laid out right
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False,
    })


def ratio_dots(before, after, labels=("raw", "after P10 scaling")):
    """
    Criterion (a): each rider's vibration relative to the middle rider, per DC2B stretch.
    before, after: DataFrames with one row per rider and one column per stretch.
    One panel per rider. Grey = before, blue = after, a thin line joins them.
    The dashed line at 1.00 is where the setups no longer differ.
    """
    riders, stretches = list(before.index), list(before.columns)
    fig, axes = plt.subplots(1, len(riders), figsize=(6.4, 2.8), sharey=True)
    x = np.arange(len(stretches))
    for ax, r in zip(np.atleast_1d(axes), riders):
        b, a = before.loc[r, stretches].to_numpy(), after.loc[r, stretches].to_numpy()
        ax.axhline(1.0, color=INK_2, lw=1, ls="--")
        ax.vlines(x, np.minimum(a, b), np.maximum(a, b), color=GRID, lw=2, zorder=1)
        ax.scatter(x, b, s=40, facecolor=SURFACE, edgecolor=INK_2, linewidth=1.5, zorder=3, label=labels[0])
        ax.scatter(x, a, s=40, color=BLUE, zorder=3, label=labels[1])
        ax.set_xticks(x, stretches)
        ax.grid(axis="x", visible=False)
        ax.set_title(r)
    axes[0].set_ylabel("Vibration relative to R3\n(1.00 = same as R3)")
    axes[0].set_ylim(0, None)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, fontsize=8,
               bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return fig


def score_dots(scores, chance=1 / 3, reference="raw"):
    """
    Criterion (b): the score of each variant, one panel per test.
    scores: Series with a (test, variant) index.
    The x-axis runs from 0 to 1, so small differences don't look bigger than they are.
    The reference variant (raw) is hollow, with a thin vertical line through it.
    """
    tests = list(dict.fromkeys(scores.index.get_level_values(0)))
    n = max(len(scores[t]) for t in tests)
    fig, axes = plt.subplots(len(tests), 1, figsize=(6.4, 0.35 * n * len(tests) + 1.4), sharex=True)
    for ax, t in zip(np.atleast_1d(axes), tests):
        s = scores[t]
        y = np.arange(len(s))[::-1]
        ref = s.index == reference
        ax.axvline(chance, color=INK_2, lw=1, ls="--")
        if ref.any():
            ax.axvline(s[reference], color=INK_2, lw=0.8, alpha=0.6)
        ax.hlines(y, 0, s.to_numpy(), color=GRID, lw=2, zorder=1)
        ax.scatter(s.to_numpy()[~ref], y[~ref], s=40, color=BLUE, zorder=3)
        ax.scatter(s.to_numpy()[ref], y[ref], s=40, facecolor=SURFACE, edgecolor=INK_2, linewidth=1.5, zorder=3)
        for yi, v in zip(y, s.to_numpy()):
            ax.annotate(f"{v:.3f}", (v, yi), xytext=(6, 0), textcoords="offset points",
                        va="center", fontsize=8, color=INK_2)
        ax.set_yticks(y, s.index)
        ax.set_ylim(-0.6, len(s) - 0.4)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.set_title(t[:1].upper() + t[1:])
    ax.set_xlim(0, 1)
    top = np.atleast_1d(axes)[0]
    top.annotate("chance", (chance, 1), xycoords=("data", "axes fraction"), xytext=(3, 0),
                 textcoords="offset points", va="bottom", fontsize=8, color=INK_2)
    ax.set_xlabel("Balanced accuracy (every stretch counts equally)")
    fig.tight_layout()
    return fig
