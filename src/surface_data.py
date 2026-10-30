"""
Load the pilot recordings for the surface-type task.

The surface task uses four of the recording labels from labels.csv and groups
them into three surface types:

    label            surface
    ---------------  -----------
    flat             asphalt
    poor_pavement    asphalt
    gravel           gravel
    cobblestone      cobblestone

labels.csv itself is NOT changed. The new `surface` column is added in code,
so the original `label` column is kept and the mapping is in one place.
"""

import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

# Original label -> surface type. Edit here if the group changes the mapping.
SURFACE_MAP = {
    "flat": "asphalt",
    "poor_pavement": "asphalt",
    "gravel": "gravel",
    "cobblestone": "cobblestone",
}

# Order used in tables and plots
SURFACE_ORDER = ["asphalt", "gravel", "cobblestone"]
LABEL_ORDER = ["flat", "poor_pavement", "gravel", "cobblestone"]


def find_repo_root(start=None):
    """Walk up from `start` until we find the folder that has labels.csv."""
    p = Path(start or Path.cwd()).resolve()
    for folder in [p, *p.parents]:
        if (folder / "labels.csv").exists():
            return folder
    raise FileNotFoundError("Could not find labels.csv in this folder or any parent folder.")


def raw_data_dir(repo_root):
    """data/raw in the repo, unless RAW_DATA_DIR is set in .env."""
    try:
        from dotenv import load_dotenv
        load_dotenv(repo_root / ".env")
    except ImportError:
        pass
    custom = os.getenv("RAW_DATA_DIR")
    return Path(custom) if custom else repo_root / "data" / "raw"


def load_surface_labels(repo_root, raw_dir):
    """
    One row per recording used in the surface task, with columns:
    uploadId, start_time, label (original), surface (new), userId, zip_path, zip_exists
    """
    labels = pd.read_csv(repo_root / "labels.csv")
    df = labels[labels["label"].isin(SURFACE_MAP)].copy()
    df["surface"] = df["label"].map(SURFACE_MAP)

    # Who recorded it (useful later, so the model is tested on a person it hasn't seen)
    rec_file = raw_dir / "recordings.csv"
    if rec_file.exists():
        recs = pd.read_csv(rec_file)[["uploadId", "userId"]]
        df = df.merge(recs, on="uploadId", how="left")
    else:
        df["userId"] = np.nan

    df["zip_path"] = df["uploadId"].map(lambda u: raw_dir / f"{u}.zip")
    df["zip_exists"] = df["zip_path"].map(Path.exists)

    df["label"] = pd.Categorical(df["label"], LABEL_ORDER, ordered=True)
    df["surface"] = pd.Categorical(df["surface"], SURFACE_ORDER, ordered=True)
    return df.sort_values(["surface", "label", "start_time"]).reset_index(drop=True)


def read_sensor(zip_path, name):
    """Read one sensor CSV (e.g. 'Accelerometer') from a recording zip. None if missing."""
    with zipfile.ZipFile(zip_path) as zf:
        match = [n for n in zf.namelist() if Path(n).name == f"{name}.csv"]
        if not match:
            return None
        with zf.open(match[0]) as f:
            return pd.read_csv(f)


# Seconds cut from the start and end of every ride (pushing off, braking).
TRIM_S = 2


def load_recording(zip_path, trim_s=TRIM_S):
    """
    The sensors we expect to need for surface type:
      acc  - Accelerometer (gravity removed), columns t, x, y, z, mag
      gyro - Gyroscope, columns t, x, y, z
      loc  - Location, columns t, speed (m/s), latitude, longitude, if present
    t is seconds since the recording started.

    The first and last `trim_s` seconds are removed from every sensor, using
    the accelerometer's start and end as the reference. trim_s=0 keeps everything.
    """
    out = {}
    for key, name in [("acc", "Accelerometer"), ("gyro", "Gyroscope")]:
        s = read_sensor(zip_path, name)
        if s is not None:
            s = s.rename(columns={"seconds_elapsed": "t"})[["t", "x", "y", "z"]]
            if key == "acc":
                s["mag"] = np.sqrt(s.x**2 + s.y**2 + s.z**2)
            out[key] = s.reset_index(drop=True)
    loc = read_sensor(zip_path, "Location")
    if loc is not None and "speed" in loc.columns:
        cols = ["t", "speed"] + [c for c in ["latitude", "longitude"] if c in loc.columns]
        out["loc"] = loc.rename(columns={"seconds_elapsed": "t"})[cols]

    if trim_s and "acc" in out and len(out["acc"]):
        start = out["acc"].t.iloc[0] + trim_s
        end = out["acc"].t.iloc[-1] - trim_s
        for key in out:
            s = out[key]
            out[key] = s[(s.t >= start) & (s.t <= end)].reset_index(drop=True)
    return out


def summarise_recording(rec):
    """A few numbers per recording to sanity-check the data."""
    acc = rec.get("acc")
    if acc is None or len(acc) < 2:
        return {"duration_s": np.nan, "acc_rate_hz": np.nan, "acc_std_mag": np.nan,
                "gyro_rate_hz": np.nan, "mean_speed_kmh": np.nan}
    duration = acc.t.iloc[-1] - acc.t.iloc[0]
    gyro = rec.get("gyro")
    loc = rec.get("loc")
    speed = loc.speed[loc.speed >= 0] if loc is not None else pd.Series(dtype=float)
    return {
        "duration_s": duration,
        "acc_rate_hz": (len(acc) - 1) / duration if duration > 0 else np.nan,
        "acc_std_mag": acc.mag.std(),
        "gyro_rate_hz": ((len(gyro) - 1) / (gyro.t.iloc[-1] - gyro.t.iloc[0])
                         if gyro is not None and len(gyro) > 1 else np.nan),
        "mean_speed_kmh": speed.mean() * 3.6 if len(speed) else np.nan,
    }
