# RQ5: Map of DCI*

The code and results for RQ5. We calculate DCI* for the commute rides between home and ITU, match each second to an OpenStreetMap road segment and show DCI* per 20 m slice on a map. The DCI calculation is the same as in RQ4 (`rq4/src/dci.py`).

## How it works

```text
src/surface_data.py      load the rides
rq4/src/dci.py           raw DCI per second, speed filter and DCI* (from RQ4)
rq5/src/dci_map.py       match the seconds to OpenStreetMap roads and cut them into 20 m slices
rq5/src/report_plots.py  make the report map
rq5/src/results.py       save the report map
```

`rq5_analysis.ipynb` selects the commute rides, calculates DCI*, matches the rides to the road network and makes the map.

## Run it

1. Follow `setup.md` in the main folder to install the packages and download the data.
2. Open `rq5/rq5_analysis.ipynb`, choose the `.venv` kernel and click **Run All**.

This updates `figures/dci_itu_home_map.pdf`. The road network from OpenStreetMap is downloaded the first time and saved in `rq5/cache/` (not in Git). The per-second DCI* and the matched slices are saved in `data/processed/` (not in Git).

## Where the report results come from

| In the report | Notebook section | File |
|---|---|---|
| Map of DCI* on the home–ITU commute rides (20 m slices) | 5c. Static report map (PDF) | `figures/dci_itu_home_map.pdf` |

The map is a PDF only: `\includegraphics{dci_itu_home_map.pdf}`.

Riders: R1 = `01a08c29db47`, R2 = `Study Owner`. The map uses R1 and R2 only (the e-bike ride by R3 is left out).
