"""
Save the RQ1 results for the report (in Git):
    rq1/tables/    result tables as CSV, with all decimals
    rq1/figures/   figures as PGF for LaTeX
"""

from pathlib import Path

import matplotlib.pyplot as plt

RQ1_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = RQ1_DIR / "tables"
FIGURE_DIR = RQ1_DIR / "figures"


def save_table(df, filename, index=True):
    """Save a results table as CSV in rq1/tables/."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{filename}.csv", index=index)


def save_figure(fig, filename):
    """
    Save a figure as PGF in rq1/figures/.
    LaTeX writes the text in a PGF figure, so it uses the report's font.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"pgf.rcfonts": False}):
        fig.savefig(FIGURE_DIR / f"{filename}.pgf", bbox_inches="tight")
