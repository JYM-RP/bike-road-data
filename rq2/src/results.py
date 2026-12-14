"""
Save the RQ2 results for the report (in Git):
    rq2/tables/    result tables as CSV, with all decimals
"""

from pathlib import Path

RQ2_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = RQ2_DIR / "tables"


def save_table(df, filename, index=True, **to_csv):
    """Save a results table as CSV in rq2/tables/ (extra arguments go to DataFrame.to_csv)."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{filename}.csv", index=index, **to_csv)
