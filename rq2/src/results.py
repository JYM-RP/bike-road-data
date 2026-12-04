"""
Save the RQ2 results for the report (in Git):
    rq2/tables/    result tables as CSV, with all decimals
    rq2/figures/   figures as PGF for LaTeX (copy them to tikz/RQ2 in the report)

The same folders and formats as RQ1 (rq1/src/tracking.py), without MLflow.
"""

import shutil
import warnings
from pathlib import Path

import matplotlib.pyplot as plt

RQ2_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = RQ2_DIR / "tables"
FIGURE_DIR = RQ2_DIR / "figures"


def save_table(df, filename, index=True, **to_csv):
    """Save a results table as CSV in rq2/tables/ (extra arguments go to DataFrame.to_csv)."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{filename}.csv", index=index, **to_csv)


def save_figure(fig, filename):
    """
    Save a figure as PGF in rq2/figures/. In the report: \\input{tikz/RQ2/<filename>.pgf}.
    LaTeX writes the text in a PGF figure, so it uses the report's font.

    Matplotlib needs a local LaTeX (xelatex) to make a PGF file. Without one, the
    figure is saved as PDF instead (\\includegraphics in the report), with a warning.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    if shutil.which(plt.rcParams["pgf.texsystem"]):
        with plt.rc_context({"pgf.rcfonts": False}):
            fig.savefig(FIGURE_DIR / f"{filename}.pgf", bbox_inches="tight")
    else:
        warnings.warn(f"{plt.rcParams['pgf.texsystem']} not found, so {filename} is saved as PDF, not PGF. "
                      "Install LaTeX (e.g. texlive-xetex) and run again to get the PGF version.")
        fig.savefig(FIGURE_DIR / f"{filename}.pdf", bbox_inches="tight")
