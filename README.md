# Assessing bike lanes with smartphone sensors

Code for our research project at ITU. We use smartphone sensor data from cyclists to classify the surface type of bike lanes and to measure their comfort level.

## Research questions

- **RQ1:** Which sensors in a handlebar-mounted smartphone are most informative for assessing the road condition of bike lanes?
- **RQ2:** How can sensor data from different riders, smartphones and bicycles be transformed into a consistent representation that captures similar road conditions independent of the data source?
- **RQ3:** How do neural networks compare with a random forest for classifying surface type from smartphone sensor data?
- **RQ4:** How can the comfort level of bike lane segments be quantified and aggregated across multiple users' rides?
- **RQ5:** How can road condition results from multiple users be aggregated and visualised in a way that is useful for stakeholders of the bicycle network?

## Get the data

A link to a OneDrive folder was uploaded as part of the hand in for this project.

## Get started

Follow `setup.md` to install the packages and put the data in `data/raw/`. Then open a notebook, choose the `.venv` kernel and click **Run All**.

## Folders

| Folder | Notebook                | Results                                                                                                                         |
| ------ | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `src/` | –                       | Shared code: load the rides, cut them into 2 s windows, features, random forest, download the data (`sync.py`)                  |
| `rq1/` | `rq1_experiments.ipynb` | `tables/`, `figures/`                                                                                                           |
| `rq2/` | `rq2_experiments.ipynb` | `tables/`, `figures/`                                                                                                           |
| `rq3/` | `rq3_experiments.ipynb` | Scores in the notebook. Each model's result is saved in `results/` and loaded on the next run; delete the folder to train again |
| `rq4/` | `rq4_analysis.ipynb`    | `tables/`, `figures/`                                                                                                           |
| `rq5/` | `rq5_analysis.ipynb`    | `figures/` (the map)                                                                                                            |

Each RQ folder has its own code in `src/`. Figures are saved as PGF for LaTeX (`\input{...}`), except the violin plot (RQ4) and the map (RQ5), which are PDF only. CSV files keep all decimals; the report rounds them. Use `git diff rq*/tables` after a run to see if any results changed.

The notebooks contain more exploration and experiments than the report describes. The same goes for the other branches in the GitHub repository (https://github.com/JYM-RP/bike-road-data), where we tried out other models, features and normalisation methods. `main` has the code behind the results in the report.

## Names in the code

- **Riders:** R1 = `01a08c29db47`, R2 = `Study Owner`, R3 = `d39b06f3fa91`
- **Stretches:** smooth asphalt A1, A3, A5, A7; rough asphalt A2, A4, A6, A8; gravel G1, G2, G4, G5; cobblestone C1, C2, C3, C4. A7, A8, G5 and C4 were ridden by all three riders (DC2B).
- **Sensors:** `acc` = accelerometer, `gyro` = gyroscope, `mag` = magnetometer, `gps` = GPS, `baro` = barometer
