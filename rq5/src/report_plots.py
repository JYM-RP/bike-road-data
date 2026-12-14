"""Figure for the RQ5 part of the report (the map), in the same style as RQ1, RQ2 and RQ4 (rq4/src/report_plots.py)."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"


def style():
    """The same settings as RQ1, RQ2 and RQ4, so the figures look alike in the report."""
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "serif",   # matches the report; also needed for the .pgf versions to be laid out right
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False,
    })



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
