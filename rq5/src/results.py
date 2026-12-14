"""
Save the RQ5 map for the report (in Git):
    rq5/figures/   the map as PDF

The same folders as RQ1, RQ2 and RQ4 (rq4/src/results.py).
"""

import shutil
from pathlib import Path

import matplotlib.pyplot as plt

RQ5_DIR = Path(__file__).resolve().parents[1]
FIGURE_DIR = RQ5_DIR / "figures"


def save_pdf(fig, filename, dpi=300):
    """
    Save a figure as PDF only in rq5/figures/ (for figures with a map image,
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
