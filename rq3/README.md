# RQ3: How can machine learning be used to classify surface type?

The plan for RQ3. There is no null hypothesis for RQ3. We keep it smaller than RQ1.

## The setup

We use the same setup as RQ1, so the RQ1 numbers in the report stay the same:

- DC2 data, cut into 2 s windows (Section 3.3.1)
- Only the uncalibrated accelerometer (`AccelerometerUncalibrated`)
- The same cross-validation as RQ1: 4 folds of whole stretches (Section 3.3.5)
- Two tests: **new stretch** and **new rider**
- The same score: balanced accuracy and recall per surface (Section 3.4)

## What goes into the models

```text
DC2 rides -> 2 s windows (same as RQ1)
   |
   |-- 19 features per window  -> MLP
   |   (Table 3.3)
   |
   '-- raw signal per window    -> MLP-raw, GRU
       (200 samples at ~100 Hz)
```

- **Features:** the same 19 accelerometer features as RQ1 (Table 3.3).
- **Raw signal:** the magnitude sqrt(x² + y² + z²) of the accelerometer, 200 samples per window. The magnitude does not depend on how the phone is turned in the mount.

## Models we train

| Model | Input | Variants | Tests |
|---|---|---|---|
| MLP | 19 features | raw, Z-score | new stretch, new rider |
| MLP-raw | raw signal (200) | raw, Z-score | new stretch, new rider |
| GRU | raw signal (magnitude) | raw, Z-score | new stretch, new rider |
| **Extra:** GRU | magnitude + vertical acceleration | raw | new stretch, new rider |

- **Raw:** the data as recorded.
- **Z-score:** each rider's data is normalised with that rider's mean and standard deviation, as in RQ2. For the MLP this is done per feature, and for the MLP-raw and GRU on the signal.
- **Vertical acceleration:** the direction of gravity is estimated from the accelerometer itself (its average over the window). We do not use `Orientation.csv`, so the input is still only the accelerometer.

The MLP always rescales its features inside the model, because neural networks need that. This is not the same as the Z-score normalisation, which is done per rider.

## What we compare with

We compare with the random forest:

- **Raw:** the RQ1 results (Tables 4.7 and 4.9)
- **Z-score:** the RQ2 results

The report cites these numbers from RQ1 and RQ2. The notebook still runs the random forest (raw and Z-score), but only as a check and a reference. It gives the same numbers as RQ1 and RQ2. The bootstrap needs the result for every stretch on exactly the same folds and repeats as the MLP and GRU, and RQ1 and RQ2 only save rounded tables. (RQ2 also repeats the new-rider test 5 times, while RQ1 and RQ3 do it 3 times.)

## What the comparisons show

| Comparison | Same | Different | Shows |
|---|---|---|---|
| MLP vs random forest | input (features) | model | is a neural network better than a forest? |
| MLP vs MLP-raw | model | input | do our features help? |
| MLP-raw vs GRU | input (raw signal) | model | does the GRU's memory over time help? |
| raw vs Z-score | model and input | normalisation | does normalisation help? |
| GRU vs GRU + vertical | model | input | does the vertical direction help? |

## Not part of RQ3

- **Reorientation with `Orientation.csv`:** that signal is computed from several sensors, so it is not accelerometer only.
- **DCI:** a comfort score, so it belongs to RQ4. See the `skills/` folder in the `DCI` branch.

The old MLP and GRU code in the `neural-models` branch is outdated (DC1 data, the calibrated accelerometer plus the gyroscope). We write new code and only borrow its settings as a starting point (MLP: 2 hidden layers with 64 and 32 neurons; GRU: hidden size 32).

## Saved results

Every model's results are saved in `results/` (one file per model and test). When `rq3_experiments.ipynb` runs again, saved models are loaded instead of trained again. Delete the folder if the data, the features or a model changes.

## To change in the report

- Section 3.3.3 says that later RQs use normalised data. RQ3 uses both raw and Z-score.
- Section 3.3.1 says that other window lengths are tested for the GRU. Remove that sentence for now. We may add this test later if there is time.
