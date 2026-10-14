"""
Download new recordings from Sensor Logger Cloud.

Usage:
    python src/sync.py

Each recording is saved as <uploadId>.zip in the raw data folder, and a list
of everything downloaded is kept in recordings.csv in the same folder.
Recordings that are already there are skipped, so it is safe to run as often
as you like.

Settings are read from the .env file in the repo:
    SENSOR_LOGGER_STUDY_ID   the study ID (required)
    SENSOR_LOGGER_SECRET     the secret code (required)
    RAW_DATA_DIR             where to save the zips (optional, default data/raw)
"""

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

API_LIST = "https://sensorlogger.app/api/study/v1"
API_FILE = "https://sensorlogger.app/api/study/file/v1"
REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_COLUMNS = ["uploadId", "name", "userId", "size", "downloaded_at"]


def load_settings():
    """Read the study ID, secret code and target folder from .env."""
    load_dotenv(REPO_ROOT / ".env")
    study_id = os.getenv("SENSOR_LOGGER_STUDY_ID")
    secret = os.getenv("SENSOR_LOGGER_SECRET")
    if not study_id or not secret:
        sys.exit("Missing SENSOR_LOGGER_STUDY_ID or SENSOR_LOGGER_SECRET in .env")

    raw_dir = Path(os.getenv("RAW_DATA_DIR") or REPO_ROOT / "data" / "raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    return study_id, secret, raw_dir


def list_recordings(study_id, secret):
    """Ask the API which recordings exist in the study."""
    response = requests.get(
        API_LIST,
        params={"studyId": study_id},
        headers={"Authorization": secret},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["recordings"]


def download_recording(study_id, secret, upload_id, target):
    """Download one recording and save it as target. Returns its size in bytes."""
    response = requests.get(
        API_FILE,
        params={"studyId": study_id, "uploadId": upload_id},
        headers={"Authorization": secret},
        timeout=120,
    )
    response.raise_for_status()

    # Write to a temporary file first, so a failed download never leaves a broken zip behind
    temp = target.with_suffix(".part")
    temp.write_bytes(response.content)
    temp.replace(target)
    return len(response.content)


def read_manifest(path):
    """Load recordings.csv as {uploadId: row}. Empty if it doesn't exist yet."""
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {row["uploadId"]: row for row in csv.DictReader(f)}


def write_manifest(path, manifest):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(manifest.values())


def main():
    study_id, secret, raw_dir = load_settings()
    manifest_path = raw_dir / "recordings.csv"
    manifest = read_manifest(manifest_path)

    recordings = list_recordings(study_id, secret)
    print(f"{len(recordings)} recordings in Sensor Logger Cloud")
    print(f"Saving to {raw_dir}")

    new, failed = 0, 0
    for rec in recordings:
        upload_id = rec["uploadId"]
        target = raw_dir / f"{upload_id}.zip"

        if target.exists():
            # Already downloaded. Make sure it's in the list (e.g. if copied in by hand).
            if upload_id not in manifest:
                manifest[upload_id] = {
                    "uploadId": upload_id,
                    "name": rec["name"],
                    "userId": rec["userId"],
                    "size": target.stat().st_size,
                    "downloaded_at": "",
                }
            continue

        try:
            size = download_recording(study_id, secret, upload_id, target)
        except requests.RequestException as error:
            print(f"  FAILED  {rec['name']}: {error}")
            failed += 1
            continue

        manifest[upload_id] = {
            "uploadId": upload_id,
            "name": rec["name"],
            "userId": rec["userId"],
            "size": size,
            "downloaded_at": datetime.now().isoformat(timespec="seconds"),
        }
        write_manifest(manifest_path, manifest)  # save after each file, in case we stop halfway
        new += 1
        print(f"  downloaded  {rec['name']}")

    write_manifest(manifest_path, manifest)
    print(f"Done: {new} new, {len(recordings) - new - failed} already had, {failed} failed")


if __name__ == "__main__":
    main()