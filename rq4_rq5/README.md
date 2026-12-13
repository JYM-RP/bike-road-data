# RQ4 and RQ5: Dynamic Comfort Index (DCI)

The code and results for the DCI. For each second of a ride we calculate a raw DCI from the vertical vibration (1 = smooth, lower = rougher). DCI* is the raw DCI with the effect of speed and rider removed. The RQ4 results use the DC2 rides.

## How it works

```text
src/surface_data.py          load the DC2 rides and their labels
rq4_rq5/src/dci.py           raw DCI per second, speed filter and DCI*
rq4_rq5/src/dci_map.py       match the DCI to OpenStreetMap roads (maps)
rq4_rq5/src/report_plots.py  make the RQ4 figures
rq4_rq5/src/results.py       save the RQ4 figures and tables
```

`11_dci_raw_and_detrended.ipynb` calculates the raw DCI and DCI* for the DC2 rides and makes the RQ4 figures. `13_testroute1_dci_maps.ipynb` and `14_itu_home_dci_maps.ipynb` make the DCI maps.

## Run it

1. Follow `setup.md` in the main folder to install the packages and download the data.
2. Open `rq4_rq5/11_dci_raw_and_detrended.ipynb`, choose the `.venv` kernel and click **Run All**.

This updates the files in `tables/` and `figures/`. Use `git diff rq4_rq5/tables` to see if any results have changed. The per-second DCI is saved in `data/processed/dci_per_second.csv` (not in Git).

## Where the report results come from

| In the report | Notebook section | File |
|---|---|---|
| Raw DCI against speed, one dot per ride | 7. Report figures (RQ4) | `figures/dci_raw_vs_speed.pgf` |
| DCI* per stretch | 7. Report figures (RQ4) | `figures/dci_star_by_stretch.pgf` |
| Median raw DCI and DCI* per stretch | 7. Report figures (RQ4) | `tables/dci_median_by_stretch.csv` |
| Map of DCI* on the home–ITU commute rides (20 m sub-segments) | `14_itu_home_dci_maps.ipynb`, 5c. Static report map (PDF) | `figures/dci_itu_home_map.pdf` |

The CSV file keeps all decimals. In the report: `\input{tikz/RQ4/<filename>.pgf}`. The map is a PDF only: `\includegraphics{dci_itu_home_map.pdf}`.

Riders: R1 = `01a08c29db47`, R2 = `Study Owner`, R3 = `d39b06f3fa91`. The home–ITU map uses R1 and R2 only (the e-bike ride by R3 is left out). Stretches: flat asphalt = A1, A3, A5, A7; rough asphalt = A2, A4, A6, A8; gravel = G1, G2, G4, G5; cobblestone = C1, C2, C3, C4.
