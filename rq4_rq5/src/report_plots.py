"""Figures for the RQ4 part of the report, in the same style as RQ1 and RQ2 (rq2/src/report_plots.py)."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"
BLUE = "#2a78d6"

# The three DC2 riders, named as in the report.
RIDERS = {"01a08c29db47": "R1", "Study Owner": "R2", "d39b06f3fa91": "R3"}
RIDER_COLORS = {"R1": BLUE, "R2": "#f47230", "R3": "#00b894"}

# Rows of the 4x4 figure, and the colour of each surface. Asphalt is split into
# flat and rough asphalt (own assessment of the stretches); both are blue.
STRETCHES = {
    "flat asphalt": ["A1", "A3", "A5", "A7"],
    "rough asphalt": ["A2", "A4", "A6", "A8"],
    "gravel": ["G1", "G2", "G4", "G5"],
    "cobblestone": ["C1", "C2", "C3", "C4"],
}
SURFACE_OF = {s: surface for surface, stretches in STRETCHES.items() for s in stretches}
SURFACE_COLORS = {
    "flat asphalt": "#84b9f3",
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
    Raw DCI against speed, one panel per stretch (rows: flat asphalt, rough asphalt,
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


def dci_star_by_stretch(seconds, order):
    """
    DCI* per stretch as box plots, in the given order (low to high median).
    seconds: DataFrame with one row per second and the columns stretch and dci_star.
    The box colour is the surface. Whiskers go to 1.5 IQR; points outside are not drawn.
    """
    data = [seconds.loc[seconds["stretch"] == s, "dci_star"].to_numpy(float) for s in order]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    bp = ax.boxplot(data, tick_labels=order, showfliers=False, widths=0.6, patch_artist=True,
                    medianprops={"color": INK, "lw": 1.5},
                    whiskerprops={"color": INK_2, "lw": 1}, capprops={"color": INK_2, "lw": 1},
                    boxprops={"edgecolor": INK_2, "lw": 1})
    for box, stretch in zip(bp["boxes"], order):
        box.set_facecolor(SURFACE_COLORS[SURFACE_OF[stretch]])
    ax.set_ylim(0, 1)
    ax.set_ylabel("DCI*")
    ax.set_xlabel("Stretch (ordered by median DCI*)")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", length=0)
    handles = [Patch(facecolor=col, edgecolor=INK_2, label=s) for s, col in SURFACE_COLORS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, 0))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    return fig


def dci_route_map(seg, basemap=None):
    """
    Map of the 20 m sub-segments coloured by DCI*, with the same colour scale as the
    folium maps (dci_map.COMFORT_STOPS, 0 to 1). Low-coverage sub-segments are grey.
    seg: GeoDataFrame from dci_map.subsegment_geometries, with dci_star and low_coverage.
    The map shows all sub-segments (the full routes) on a light basemap
    (default Esri Light Gray Canvas, which needs no API key; give another contextily
    provider as basemap). The credit is written in small text in the lower-left corner.
    """
    import contextily as cx
    from matplotlib.colors import LinearSegmentedColormap, Normalize

    from dci_map import COMFORT_STOPS, LOW_COVERAGE_COLOR

    cmap = LinearSegmentedColormap.from_list("comfort", COMFORT_STOPS)
    norm = Normalize(0, 1)
    gdf = seg.to_crs(epsg=3857)
    low = gdf["low_coverage"].astype(bool) | gdf["dci_star"].isna()

    # Fit the figure height to the shape of the routes, with 5 % space around them.
    x0, y0, x1, y1 = gdf.total_bounds
    pad = 0.05 * max(x1 - x0, y1 - y0)
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    height = float(np.clip(5.4 * (y1 - y0) / (x1 - x0), 3.0, 8.5))

    fig, ax = plt.subplots(figsize=(6.4, height))
    gdf[low].plot(ax=ax, color=LOW_COVERAGE_COLOR, linewidth=1.6, zorder=2)
    gdf[~low].plot(ax=ax, column="dci_star", cmap=cmap, norm=norm, linewidth=2.2, zorder=3)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    cx.add_basemap(ax, source=basemap or cx.providers.Esri.WorldGrayCanvas,
                   attribution="Basemap: Esri. Roads: OpenStreetMap contributors", attribution_size=6)
    ax.set_axis_off()

    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, shrink=0.6, pad=0.02)
    cb.set_label("DCI*")
    cb.outline.set_visible(False)
    cb.ax.grid(False)
    ax.legend(handles=[Line2D([], [], color=LOW_COVERAGE_COLOR, lw=2, label="low coverage")],
              loc="lower right", fontsize=8, frameon=True, framealpha=0.9, edgecolor=GRID)
    return fig
