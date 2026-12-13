"""
Save the RQ4 results for the report (in Git):
    rq4_rq5/tables/    result tables as CSV, with all decimals
    rq4_rq5/figures/   figures as PGF for LaTeX (copy them to tikz/RQ4 in the report)

The same folders and formats as RQ1 and RQ2 (rq2/src/results.py).
"""

import shutil
import warnings
from pathlib import Path

import matplotlib.pyplot as plt

RQ4_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = RQ4_DIR / "tables"
FIGURE_DIR = RQ4_DIR / "figures"


def save_table(df, filename, index=True, **to_csv):
    """Save a results table as CSV in rq4_rq5/tables/ (extra arguments go to DataFrame.to_csv)."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{filename}.csv", index=index, **to_csv)


def save_figure(fig, filename):
    """
    Save a figure as PGF in rq4_rq5/figures/. In the report: \\input{tikz/RQ4/<filename>.pgf}.
    LaTeX writes the text in a PGF figure, so it uses the report's font.
    A PDF copy is saved next to it, so the figure can be previewed without LaTeX.

    Matplotlib needs a local LaTeX (xelatex) to make a PGF file. Without one, only
    the PDF is saved (\\includegraphics in the report), with a warning.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    if shutil.which(plt.rcParams["pgf.texsystem"]):
        with plt.rc_context({"pgf.rcfonts": False}):
            fig.savefig(FIGURE_DIR / f"{filename}.pgf", bbox_inches="tight")
            fig.savefig(FIGURE_DIR / f"{filename}.pdf", bbox_inches="tight", backend="pgf")  # same look as the PGF
    else:
        warnings.warn(f"{plt.rcParams['pgf.texsystem']} not found, so {filename} is saved as PDF only, not PGF. "
                      "Install LaTeX (e.g. texlive-xetex) and run again to get the PGF version.")
        fig.savefig(FIGURE_DIR / f"{filename}.pdf", bbox_inches="tight")


def save_pdf(fig, filename, dpi=300):
    """
    Save a figure as PDF only in rq4_rq5/figures/ (for figures with a map image,
    where a PGF file is not useful). In the report: \\includegraphics{<filename>.pdf}.
    With a local LaTeX (xelatex) the text uses the report's font, as in save_figure.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURE_DIR / f"{filename}.pdf"
    if shutil.which(plt.rcParams["pgf.texsystem"]):
        with plt.rc_context({"pgf.rcfonts": False}):
            fig.savefig(path, bbox_inches="tight", dpi=dpi, backend="pgf")
    else:
        fig.savefig(path, bbox_inches="tight", dpi=dpi)
    return path
