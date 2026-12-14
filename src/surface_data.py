"""
Load the pilot recordings for the surface-type task.

The surface task uses four of the recording labels from labels.csv and groups
them into three surface types:

    label            surface
    ---------------  -----------
    flat             asphalt (smooth asphalt in the report)
    poor_pavement    asphalt (rough asphalt in the report)
    gravel           gravel
    cobblestone      cobblestone

labels.csv itself is NOT changed. The new `surface` column is added in code,
so the original `label` column is kept and the mapping is in one place.
"""

import os
import re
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


# ---------------------------------------------------------------------------
# Pilot 2: labels come from the recording name, not from labels.csv
# ---------------------------------------------------------------------------

# <surface>_<stretch>_<speed>-<timestamp>.zip, e.g. gravel_G2_slow-2026-10-26_11-18-05.zip
# (Sensor Logger adds the timestamp.)
PILOT2_NAME = re.compile(
    r"^(?P<surface>[a-z]+)_(?P<stretch>[a-z]\d+)_(?P<speed_class>[a-z]+)"
    r"(?:_\d+)?"     # optional repeat number, e.g. asphalt_A5_fast_2
    r"-(?P<date>\d{4}-\d\d-\d\d)_(?P<time>\d\d-\d\d-\d\d)",
    re.IGNORECASE,
)

# Typos found in the recording names -> the word that was meant.
# The files themselves are never renamed; the fix happens only here.
NAME_FIXES = {
    "cobbleestone": "cobblestone",
    "medium": "normal",
}

SPEED_ORDER = ["slow", "normal", "fast"]

# Stretches that should not be used at all. The recordings stay in the raw
# data; they are only left out here, so the whole group drops the same ones.
EXCLUDED_STRETCHES = {
    "G3": "should have been deleted (decided by the group)",
}

# Pilot 2 asphalt stretches were chosen on purpose as smooth or rough asphalt.
# Same names as the pilot 1 labels, so `label` means the same in both pilots.
# Gravel and cobblestone stretches get their surface as label.
PILOT2_ASPHALT_LABELS = {
    # In the report: flat = smooth asphalt, poor_pavement = rough asphalt
    "A1": "flat", "A3": "flat", "A5": "flat", "A7": "flat",
    "A2": "poor_pavement", "A4": "poor_pavement", "A6": "poor_pavement", "A8": "poor_pavement",
}


def load_pilot2_labels(repo_root, raw_dir, verbose=True):
    """
    One row per pilot 2 recording, with the same columns as load_surface_labels()
    plus:
      name         the original recording name (kept as it is, typos and all)
      stretch      which piece of road, e.g. G2
      speed_class  slow / normal / fast, as the rider intended
      pilot        2

    Steps:
      1. Take all recordings in recordings.csv that are not pilot 1 (labels.csv).
      2. Keep the ones whose name follows <surface>_<stretch>_<speed>.
         Commutes, test routes etc. are left out.
      3. Fix known typos (NAME_FIXES).
      4. Drop double uploads: the same ride uploaded twice gets two uploadIds,
         but has the same name, rider and file size. We keep the first one.
      5. Drop stretches listed in EXCLUDED_STRETCHES.
    `label` is flat / poor_pavement for asphalt (PILOT2_ASPHALT_LABELS), and
    the surface for gravel and cobblestone, like the pilot 1 labels.
    """
    recs = pd.read_csv(raw_dir / "recordings.csv")
    pilot1 = set(pd.read_csv(repo_root / "labels.csv")["uploadId"])
    recs = recs[~recs["uploadId"].isin(pilot1)]

    parts = recs["name"].str.extract(PILOT2_NAME)
    for col in ["surface", "speed_class"]:
        parts[col] = parts[col].str.lower().replace(NAME_FIXES)
    parts["stretch"] = parts["stretch"].str.upper()
    df = pd.concat([recs[["uploadId", "name", "userId", "size"]], parts], axis=1)

    ok = df["surface"].isin(SURFACE_ORDER) & df["speed_class"].isin(SPEED_ORDER)
    skipped = df.loc[~ok, "name"].sort_values().tolist()
    df = df[ok]

    dup = df.duplicated(subset=["name", "userId", "size"], keep="first")
    duplicates = df.loc[dup, "name"].sort_values().tolist()
    df = df[~dup].copy()

    excluded = df.loc[df["stretch"].isin(EXCLUDED_STRETCHES), "name"].sort_values().tolist()
    df = df[~df["stretch"].isin(EXCLUDED_STRETCHES)].copy()

    df["start_time"] = df["date"] + " " + df["time"].str.replace("-", ":")
    is_asphalt = df["surface"] == "asphalt"
    df["label"] = df["surface"].where(~is_asphalt, df["stretch"].map(PILOT2_ASPHALT_LABELS))
    unknown = sorted(df.loc[df["label"].isna(), "stretch"].unique())
    if unknown:   # a new asphalt stretch: add it to PILOT2_ASPHALT_LABELS
        print(f"WARNING: asphalt stretches without a flat/poor_pavement label: {unknown}")
    df["pilot"] = 2
    df["zip_path"] = df["uploadId"].map(lambda u: raw_dir / f"{u}.zip")
    df["zip_exists"] = df["zip_path"].map(Path.exists)

    df["label"] = pd.Categorical(df["label"], LABEL_ORDER, ordered=True)
    df["surface"] = pd.Categorical(df["surface"], SURFACE_ORDER, ordered=True)
    df["speed_class"] = pd.Categorical(df["speed_class"], SPEED_ORDER, ordered=True)

    if verbose:
        print(f"{len(df)} pilot 2 rides kept")
        print(f"{len(duplicates)} double uploads dropped: {duplicates}")
        print(f"{len(excluded)} rides on excluded stretches {sorted(EXCLUDED_STRETCHES)} dropped: {excluded}")
        print(f"{len(skipped)} recordings not named <surface>_<stretch>_<speed> (left out):")
        for n in skipped:
            print("   ", n)

    cols = ["uploadId", "name", "start_time", "label", "surface", "stretch",
            "speed_class", "userId", "pilot", "zip_path", "zip_exists"]
    return df[cols].sort_values(["surface", "stretch", "start_time"]).reset_index(drop=True)


def read_sensor(zip_path, name):
    """Read one sensor CSV (e.g. 'Accelerometer') from a recording zip. None if missing or empty."""
    with zipfile.ZipFile(zip_path) as zf:
        match = [n for n in zf.namelist() if Path(n).name == f"{name}.csv"]
        if not match:
            return None
        with zf.open(match[0]) as f:
            try:
                return pd.read_csv(f)
            except pd.errors.EmptyDataError:   # the file exists but has nothing in it
                return None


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
