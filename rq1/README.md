# RQ1: Which sensors are most informative?

The code and results for RQ1. We compare five phone sensors for **surface type** (asphalt, gravel or cobblestone) and **road condition** (flat or rough asphalt). All results use DC2 as recorded, without rider normalisation.

## How it works

```text
src/sync.py             download the recordings
src/surface_data.py     load the DC2 rides and their labels
src/windows.py          cut the rides into 2 s windows
src/features.py         the features of each sensor in each window
rq1/src/sensor_study.py cross-validation, scores and bootstrap intervals
src/model.py            random forest and cross-validation settings
rq1/src/tracking.py     save the results
rq1/src/report_plots.py make the figures
```

`rq1_experiments.ipynb` runs all of this except the download. The code in the main `src/` folder is shared with the other research questions.

## Run it

1. Follow `setup.md` in the main folder to install the packages and download the data.
2. Open `rq1/rq1_experiments.ipynb`, choose the `.venv` kernel and click **Run All**.

This updates the files in `tables/` and `figures/`. Use `git diff rq1/tables` to see if any results have changed. Very small changes in the last decimals can come from different package versions.

To open the results in MLflow, run this from the main folder and go to http://localhost:5000:

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Choose the **RQ1** experiment. MLflow results are only saved on your own computer, not in Git.

## Where the report results come from

| In the report | Notebook section | File |
|---|---|---|
| Experiments 1 and 2: scores and recall (`tab:rq1-surface-single`) | Experiments 1 and 2 | `tables/surface_scores.csv` |
| Experiment 3: leave one out (`tab:rq1-sensor-drops`) | Experiment 3 | `tables/leave_one_out.csv` |
| Experiment 4: forward selection (`fig:rq1-forward-selection`) | Experiment 4 | `figures/3_forward_selection.pgf`, `tables/forward_selection.csv` |
| Experiment 5: permutation importance (`tab:rq1-sensor-drops`) | Experiment 5 | `tables/permutation_importance.csv` |
| Experiment 6: new rider (`tab:rq1-new-rider`) and its intervals | Experiment 6 | `tables/new_rider.csv` |
| Surface type: intervals compared with the accelerometer | Comparison with the accelerometer (surface type) | `figures/5a_vs_accelerometer.pgf`, `tables/surface_vs_accelerometer.csv` |
| Road condition: scores and recall (`tab:rq1-road-condition`) | Road condition | `tables/road_condition_scores.csv` |
| Road condition: intervals compared with the accelerometer | Comparison with the accelerometer (road condition) | `figures/7_rough_vs_acc.pgf`, `tables/road_vs_accelerometer.csv` |
| Null hypothesis (`tab:rq1-h0`) | Null hypothesis | `tables/null_hypothesis.csv` |

The CSV files keep all decimals. The numbers in the report are rounded to three decimals, and differences are calculated before rounding.

Sensor names in the files: `acc` = accelerometer, `gyro` = gyroscope, `mag` = magnetometer, `gps` = GPS, `baro` = barometer.
