"""
Draw a ride on a map, coloured by the predicted surface.

Usage (in a notebook):
    import route_map as rm
    fmap = rm.surface_map(pred)     # pred: windows with lat, lon, predicted, prob_*
    fmap                            # shows the map in the notebook
    fmap.save("maps/ride.html")     # opens in any browser

The map has two layers you can switch between (top right):
  - Predicted surface: one colour per surface, grey where windows were dropped
  - Cobblestone likelihood: light to dark red, how sure the model was it's
    cobblestone. Useful for spotting short patches that never win the vote.

Note: the saved HTML contains the exact route. Keep it out of GitHub.
"""

import folium
import numpy as np

# Colour per surface. Picked to be easy to tell apart, also for colour-blind viewers.
SURFACE_COLORS = {
    "asphalt": "#2b6cb0",      # blue
    "gravel": "#e69f00",       # orange
    "cobblestone": "#c0392b",  # red
}
DROPPED_COLOR = "#9e9e9e"      # grey: window dropped (too slow, no GPS speed)


def _likelihood_color(p):
    """0 -> very light pink, 1 -> dark red."""
    p = float(np.clip(p, 0, 1))
    light, dark = np.array([254, 229, 217]), np.array([153, 0, 13])
    r, g, b = (light + (dark - light) * p).astype(int)
    return f"#{r:02x}{g:02x}{b:02x}"


def _tooltip(row):
    txt = f"t = {row.t_start:.1f} s"
    if row.speed_kmh == row.speed_kmh:
        txt += f"<br>speed {row.speed_kmh:.1f} km/h"
    if row.keep:
        txt += f"<br><b>{row.predicted}</b> ({row.confidence:.0%} of trees)"
        probs = [c for c in row.index if c.startswith("prob_")]
        txt += "<br>" + ", ".join(f"{c[5:]} {row[c]:.0%}" for c in probs)
    else:
        txt += "<br>dropped (too slow or no speed)"
    return txt


def surface_map(pred, line_weight=6):
    """
    One line piece per window, from its position to the next window's position.
    `pred` needs columns: lat, lon, t_start, speed_kmh, keep, and for kept
    windows: predicted, confidence, prob_<surface>.
    """
    pts = pred.dropna(subset=["lat", "lon"]).sort_values("t_start").reset_index(drop=True)
    if len(pts) < 2:
        raise ValueError("Fewer than 2 windows have a GPS position, nothing to draw.")

    # Background map from Esri. Every web map downloads its background from some
    # server; OpenStreetMap's volunteer-run servers block maps opened as local
    # files (403 "Access blocked"), Esri's don't, and no key is needed.
    fmap = folium.Map(location=[pts.lat.mean(), pts.lon.mean()], zoom_start=16,
                      tiles="Esri.WorldStreetMap", control_scale=True)
    surface_layer = folium.FeatureGroup(name="Predicted surface", show=True)
    cobble_layer = folium.FeatureGroup(name="Cobblestone likelihood", show=False)

    for i in range(len(pts) - 1):
        a, b = pts.iloc[i], pts.iloc[i + 1]
        line = [(a.lat, a.lon), (b.lat, b.lon)]
        tip = _tooltip(a)
        color = SURFACE_COLORS.get(a.get("predicted"), DROPPED_COLOR) if a.keep else DROPPED_COLOR
        folium.PolyLine(line, color=color, weight=line_weight, opacity=0.9,
                        tooltip=tip).add_to(surface_layer)
        if a.keep and "prob_cobblestone" in pts.columns:
            folium.PolyLine(line, color=_likelihood_color(a.prob_cobblestone),
                            weight=line_weight, opacity=0.95, tooltip=tip).add_to(cobble_layer)
        elif not a.keep:
            folium.PolyLine(line, color=DROPPED_COLOR, weight=line_weight,
                            opacity=0.6, tooltip=tip).add_to(cobble_layer)

    # Start and end markers
    folium.CircleMarker((pts.lat.iloc[0], pts.lon.iloc[0]), radius=6, color="black",
                        fill=True, fill_color="white", tooltip="start").add_to(fmap)
    folium.CircleMarker((pts.lat.iloc[-1], pts.lon.iloc[-1]), radius=6, color="black",
                        fill=True, fill_color="black", tooltip="end").add_to(fmap)

    surface_layer.add_to(fmap)
    cobble_layer.add_to(fmap)
    folium.LayerControl(collapsed=False).add_to(fmap)
    fmap.get_root().html.add_child(folium.Element(_legend_html()))
    fmap.fit_bounds([[pts.lat.min(), pts.lon.min()], [pts.lat.max(), pts.lon.max()]])
    return fmap


def _legend_html():
    rows = "".join(
        f'<div><span style="display:inline-block;width:18px;height:6px;background:{c};'
        f'margin-right:6px;vertical-align:middle"></span>{s}</div>'
        for s, c in [*SURFACE_COLORS.items(), ("dropped", DROPPED_COLOR)]
    )
    return ('<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:white;'
            'padding:8px 10px;border:1px solid #ccc;border-radius:4px;font:12px sans-serif">'
            f'<b>Predicted surface</b>{rows}</div>')
