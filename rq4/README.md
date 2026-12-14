# RQ4: Dynamic Comfort Index (DCI)

The code and results for RQ4. For each second of a ride we calculate a raw DCI from the vertical vibration (1 = smooth, lower = rougher). DCI* is the raw DCI with the effect of speed and rider removed. RQ4 uses the DC2 rides.

## How it works

```text
src/surface_data.py      load the DC2 rides and their labels
rq4/src/dci.py           raw DCI per second, speed filter and DCI* (also used by RQ5)
rq4/src/report_plots.py  make the RQ4 figures
rq4/src/results.py       save the RQ4 figures and tables
```

`rq4_analysis.ipynb` calculates the raw DCI and DCI* for the DC2 rides and makes the RQ4 figures.

## Run it

1. Follow `setup.md` in the main folder to install the packages and download the data.
2. Open `rq4/rq4_analysis.ipynb`, choose the `.venv` kernel and click **Run All**.

This updates the files in `tables/` and `figures/`. Use `git diff rq4/tables` to see if any results have changed. The per-second DCI is saved in `data/processed/dci_per_second.csv` (not in Git).

## Where the report results come from

| In the report | Notebook section | File |
|---|---|---|
| Raw DCI against speed, one dot per ride | 7. Report figures (RQ4) | `figures/dci_raw_vs_speed.pgf` |
| DCI* per stretch (violin plot) | 7. Report figures (RQ4) | `figures/dci_star_by_stretch.pdf` |
| Median raw DCI and DCI* per stretch | 7. Report figures (RQ4) | `tables/dci_median_by_stretch.csv` |

The CSV file keeps all decimals. In the report: `\input{tikz/RQ4/dci_raw_vs_speed.pgf}` and `\includegraphics{dci_star_by_stretch.pdf}` (PDF only, as a PGF file with all the dots would be very large).

Riders: R1 = `01a08c29db47`, R2 = `Study Owner`, R3 = `d39b06f3fa91`. Stretches: flat asphalt = A1, A3, A5, A7; rough asphalt = A2, A4, A6, A8; gravel = G1, G2, G4, G5; cobblestone = C1, C2, C3, C4.
