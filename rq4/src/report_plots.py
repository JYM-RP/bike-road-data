"""Figures for the RQ4 part of the report, in the same style as RQ1 and RQ2 (rq2/src/report_plots.py)."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"
BLUE = "#2a78d6"

# The three DC2 riders, named as in the report.
RIDERS = {"01a08c29db47": "R1", "Study Owner": "R2", "d39b06f3fa91": "R3"}
RIDER_COLORS = {"R1": BLUE, "R2": "#f47230", "R3": "#00b894"}

# Rows of the 4x4 figure, and the colour of each surface. Asphalt is split into
# smooth and rough asphalt (own assessment of the stretches); both are blue.
STRETCHES = {
    "smooth asphalt": ["A1", "A3", "A5", "A7"],
    "rough asphalt": ["A2", "A4", "A6", "A8"],
    "gravel": ["G1", "G2", "G4", "G5"],
    "cobblestone": ["C1", "C2", "C3", "C4"],
}
SURFACE_OF = {s: surface for surface, stretches in STRETCHES.items() for s in stretches}
SURFACE_COLORS = {
    "smooth asphalt": "#84b9f3",
    "rough asphalt": "#1757ac",
    "gravel": "#f2a600",
    "cobblestone": "#c2410c",
}


def style():
    """The same settings as RQ1 and RQ2, so the figures look alike in the report."""
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "serif",   # matches the report; also needed for the .pgf versions to be laid out right
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False,
    })


def dci_raw_vs_speed(ride):
    """
    Raw DCI against speed, one panel per stretch (rows: smooth asphalt, rough asphalt,
    gravel, cobblestone). ride: DataFrame with one row per ride and the columns
    stretch, rider (R1/R2/R3), speed_kmh and dci_raw (ride means).
    One dot per ride, coloured by rider. The grey line is a straight-line fit
    through all rides on the stretch.
    """
    fig, axes = plt.subplots(4, 4, figsize=(6.4, 6.6), sharex=True, sharey=True)
    for r, (surface, stretches) in enumerate(STRETCHES.items()):
        for c, stretch in enumerate(stretches):
            ax = axes[r, c]
            sub = ride[ride["stretch"] == stretch]
            if len(sub) >= 2:
                x, y = sub["speed_kmh"].to_numpy(float), sub["dci_raw"].to_numpy(float)
                slope, intercept = np.polyfit(x, y, 1)
                xs = np.array([x.min(), x.max()])
                ax.plot(xs, slope * xs + intercept, color=INK_2, lw=1.2, zorder=2)
            for rider, color in RIDER_COLORS.items():
                pts = sub[sub["rider"] == rider]
                ax.scatter(pts["speed_kmh"], pts["dci_raw"], s=16, color=color,
                           edgecolor=SURFACE, linewidth=0.5, zorder=3)
            ax.set_title(stretch, fontsize=9, pad=2)
            ax.tick_params(labelsize=8)
            if c == 0:
                ax.set_ylabel(f"{surface}\nRaw DCI", fontsize=9)
            if r == 3:
                ax.set_xlabel("Speed (km/h)", fontsize=9)
    axes[0, 0].set_xlim(0, 30)
    axes[0, 0].set_ylim(0, 1)
    handles = [Line2D([], [], ls="none", marker="o", markersize=5, color=col, label=rider)
               for rider, col in RIDER_COLORS.items()]
    handles.append(Line2D([], [], color=INK_2, lw=1.2, label="trend (all rides)"))
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), fontsize=8,
               bbox_to_anchor=(0.5, 0))
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=0.6, w_pad=0.4)
    return fig


def dci_star_by_stretch(seconds, order, max_points=400, seed=0):
    """
    DCI* per stretch as violins with the seconds as dots, in the given order (low to high median).
    seconds: DataFrame with one row per second and the columns stretch and dci_star.
    The colour is the surface, and the black dot is the median. On stretches with more than
    max_points seconds, a random sample of max_points is drawn as dots so the plot stays readable
    (the violin and the median use all seconds). The dots are rasterized to keep the PDF small.
    """
    data = [seconds.loc[seconds["stretch"] == s, "dci_star"].to_numpy(float) for s in order]
    colors = [SURFACE_COLORS[SURFACE_OF[s]] for s in order]
    positions = np.arange(1, len(order) + 1)

    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    parts = ax.violinplot(data, positions=positions, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(parts["bodies"], colors):
        body.set_facecolor(col)
        body.set_edgecolor(INK_2)
        body.set_linewidth(0.6)
        body.set_alpha(0.35)

    rng = np.random.default_rng(seed)
    for x, vals, col in zip(positions, data, colors):
        if len(vals) > max_points:
            vals = rng.choice(vals, size=max_points, replace=False)
        jitter = rng.uniform(-0.12, 0.12, size=len(vals))
        ax.scatter(x + jitter, vals, s=3, alpha=0.35, color=col, edgecolors="none", zorder=3, rasterized=True)

    ax.scatter(positions, [np.median(v) for v in data], s=14, color=INK, zorder=4)
    ax.set_xticks(positions, order)
    ax.set_xlim(0.4, len(order) + 0.6)
    ax.set_ylim(0, 1)
    ax.set_ylabel("DCI*")
    ax.set_xlabel("Stretch (ordered by median DCI*)")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", length=0)
    handles = [Line2D([], [], ls="none", marker="o", markersize=5, color=col, label=s)
               for s, col in SURFACE_COLORS.items()]
    handles.append(Line2D([], [], ls="none", marker="o", markersize=4, color=INK, label="median"))
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8, bbox_to_anchor=(0.5, 0))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    return fig
