"""
Small MLflow helpers, so the notebooks only need one line per thing they log.

What is logged where
--------------------
experiment   one per question, e.g. "SQ1 sensor comparison"
parent run   one per notebook section ("1 single sensor", ...). The section's
             figure and summary table are attached here.
child run    one per evaluated model (kind="model") or per paired bootstrap
             comparison (kind="comparison"). Filter on tags.kind in the UI.

The results live in <root>/mlflow.db (+ <root>/mlruns/ for the files). Both
are local and kept out of git. Figures for the report are ALSO saved as plain
files in <root>/figures/<question>/, so the report doesn't depend on MLflow.

Browse with:  mlflow ui --backend-store-uri sqlite:///mlflow.db
"""

import subprocess
from contextlib import contextmanager
from pathlib import Path

import matplotlib.pyplot as plt
import mlflow
import pandas as pd

import sensor_study as ss


_TABLE_DIR = None   # set by setup(question=...): log_df also saves tables there


def setup(root, experiment, question=None):
    """
    Point MLflow at the project's local store and pick the experiment.
    With `question` (e.g. "rq1"), every table logged with log_df is also saved
    as LaTeX + CSV in <root>/tables/<question>/, for the report.
    """
    global _TABLE_DIR
    root = Path(root)
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_experiment(experiment)
    _TABLE_DIR = root / "tables" / question if question else None
    return git_info(root)


def git_info(root):
    """Commit and branch of the code that produced the results (+ '-dirty' if uncommitted changes)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD")
    if git("status", "--porcelain", "--", "src", "notebooks"):
        commit += "-dirty"
    return {"git_commit": commit, "git_branch": git("rev-parse", "--abbrev-ref", "HEAD")}


@contextmanager
def section(name, tags=None):
    """A parent run for one notebook section. Ends any run left open by an interrupted cell."""
    while mlflow.active_run():
        mlflow.end_run()
    with mlflow.start_run(run_name=name, tags={"kind": "section", **(tags or {})}) as r:
        yield r


def log_model_run(name, win, correct, features, version, model="RF", target="surface",
                  n_repeats=None, extra_params=None, tags=None):
    """
    One evaluated model as a child run of the open section.

    correct   the "correct" DataFrame from ss.run_cv / ss.run_cv_new_rider
    version   "as recorded" or "evened out"
    Logs the scores from ss.summarise as metrics and the per-stretch scores as a table.
    Returns the summary row (a Series).
    """
    row = ss.summarise(win, correct, name, target).iloc[0]
    params = {"sensors": name, "version": version, "model": model, "target": target,
              "n_features": len(features), "n_repeats": n_repeats or correct.shape[1],
              "n_splits": ss.m.PILOT2_N_SPLITS, "cv_group": ss.m.PILOT2_GROUP_COL,
              "n_windows": len(win), **(extra_params or {})}
    with mlflow.start_run(run_name=f"{name} ({version})", nested=True,
                          tags={"kind": "model", **(tags or {})}):
        mlflow.log_params(params)
        mlflow.log_metrics({k: float(v) for k, v in row.items()})
        ps = ss.per_stretch(win, correct, target).rename("share_correct").reset_index()
        mlflow.log_table(ps, "per_stretch.json")
        mlflow.log_text("\n".join(features), "features.txt")
    return row


def log_comparison(a, b, ps_a, ps_b, version, tags=None):
    """
    The significance test as a child run: paired bootstrap over stretches (ss.bootstrap_diff).

    a, b        names of the two models (A - B)
    ps_a, ps_b  their per-stretch scores (ss.per_stretch)
    Logged: metrics diff, ci_low, ci_high, share_not_better; tag significant = yes/no
    (yes when the 95% interval doesn't include 0). Returns the result as a dict.
    """
    res = ss.bootstrap_diff(ps_a, ps_b)
    significant = res["ci_low"] > 0 or res["ci_high"] < 0
    with mlflow.start_run(run_name=f"{a} vs {b} ({version})", nested=True,
                          tags={"kind": "comparison", "significant": "yes" if significant else "no",
                                **(tags or {})}):
        mlflow.log_params({"a": a, "b": b, "version": version, "n_boot": 5000,
                           "test": "paired bootstrap over stretches, within surface"})
        mlflow.log_metrics({k: float(v) for k, v in res.items()})
    return {"a": a, "b": b, "version": version, **res, "significant": significant}


def log_comparison_vs_best(a, ps_a, others, version, tags=None):
    """
    A against the best of several others as ONE test (ss.bootstrap_diff_vs_best),
    logged as a comparison child run. others: {name: per-stretch scores}.
    """
    res = ss.bootstrap_diff_vs_best(ps_a, others)
    significant = res["ci_low"] > 0 or res["ci_high"] < 0
    b = "best of " + ", ".join(others)
    with mlflow.start_run(run_name=f"{a} vs {b} ({version})", nested=True,
                          tags={"kind": "comparison", "significant": "yes" if significant else "no",
                                **(tags or {})}):
        mlflow.log_params({"a": a, "b": b, "best_other": res["best_other"], "version": version,
                           "n_boot": 5000, "test": "paired bootstrap over stretches, A minus the best other per draw"})
        mlflow.log_metrics({k: float(v) for k, v in res.items() if k != "best_other"})
    return {"a": a, "b": b, "version": version, **res, "significant": significant}


def log_figure(fig, root, question, filename):
    """
    Save a figure to figures/<question>/ as PNG, PDF and PGF, and attach the PNG to the open run.
    The PGF is for LaTeX (\\input{...pgf}): its text is typeset by the report itself,
    so it uses the report's font.
    """
    out = Path(root) / "figures" / question
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{filename}.png", dpi=200, bbox_inches="tight")
    fig.savefig(out / f"{filename}.pdf", bbox_inches="tight")
    with plt.rc_context({"pgf.rcfonts": False}):   # the report's own fonts (rp.style() sets serif)
        fig.savefig(out / f"{filename}.pgf", bbox_inches="tight")
    if mlflow.active_run():
        mlflow.log_artifact(str(out / f"{filename}.png"), "figures")
    return out / f"{filename}.png"


def log_df(df, filename):
    """
    Attach a results table to the open run as CSV. If setup() got a question,
    also save it as tables/<question>/<filename>.tex (booktabs, 3 decimals) and .csv.
    """
    mlflow.log_text(df.to_csv(), f"tables/{filename}.csv")
    if _TABLE_DIR is not None:
        _TABLE_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(_TABLE_DIR / f"{filename}.csv")
        (_TABLE_DIR / f"{filename}.tex").write_text(df.to_latex(float_format="%.3f", escape=True))
