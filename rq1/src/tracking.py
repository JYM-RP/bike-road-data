"""
Save the RQ1 results.

Report files (in Git):
    rq1/tables/    result tables as CSV, with all decimals
    rq1/figures/   figures as PGF for LaTeX

MLflow (local, not in Git): <repo>/mlflow.db and <repo>/mlruns/
    parent run   one per notebook section
    child run    one per model (kind="model") or comparison (kind="comparison")

Open MLflow from the repo folder:
    mlflow ui --backend-store-uri sqlite:///mlflow.db
"""

import subprocess
from contextlib import contextmanager
from pathlib import Path

import matplotlib.pyplot as plt
import mlflow

import sensor_study as ss

RQ1_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = RQ1_DIR / "tables"
FIGURE_DIR = RQ1_DIR / "figures"


def setup(root, experiment="RQ1"):
    """Choose where MLflow saves its results. Returns the Git commit and branch, saved with every run."""
    root = Path(root).resolve()
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    if mlflow.get_experiment_by_name(experiment) is None:
        mlflow.create_experiment(experiment, artifact_location=(root / "mlruns" / experiment).as_uri())
    mlflow.set_experiment(experiment)
    return git_info(root)


def git_info(root):
    """Commit and branch of the code that made the results (+ '-dirty' if there are uncommitted changes)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD")
    if git("status", "--porcelain", "--", "src", "rq1"):
        commit += "-dirty"
    return {"git_commit": commit, "git_branch": git("rev-parse", "--abbrev-ref", "HEAD")}


@contextmanager
def section(name, tags=None):
    """A parent run for one notebook section. Ends any run left open by an interrupted cell."""
    while mlflow.active_run():
        mlflow.end_run()
    with mlflow.start_run(run_name=name, tags={"kind": "section", **(tags or {})}) as r:
        yield r


def log_model_run(name, win, correct, features, target="surface", extra_params=None, tags=None):
    """
    Save one model in MLflow: settings, scores, recall and the result per stretch.
    correct: the "correct" DataFrame from ss.run_cv or ss.run_cv_new_rider.
    """
    row = ss.summarise(win, correct, name, target).iloc[0]
    params = {"sensors": name, "model": "RF", "target": target,
              "n_features": len(features), "n_repeats": correct.shape[1],
              "n_splits": ss.m.PILOT2_N_SPLITS, "cv_group": ss.m.PILOT2_GROUP_COL,
              "n_windows": len(win), **(extra_params or {})}
    with mlflow.start_run(run_name=name, nested=True, tags={"kind": "model", **(tags or {})}):
        mlflow.log_params(params)
        mlflow.log_metrics({k: float(v) for k, v in row.items()})
        ps = ss.per_stretch(win, correct, target).rename("share_correct").reset_index()
        mlflow.log_table(ps, "per_stretch.json")
        mlflow.log_text("\n".join(features), "features.txt")


def _log_comparison_run(a, b, res, tags):
    significant = bool(res["ci_low"] > 0 or res["ci_high"] < 0)
    with mlflow.start_run(run_name=f"{a} vs {b}", nested=True,
                          tags={"kind": "comparison", "significant": "yes" if significant else "no",
                                **(tags or {})}):
        mlflow.log_params({"a": a, "b": b, "n_boot": 5000})
        mlflow.log_metrics({k: float(v) for k, v in res.items() if k != "best_other"})
    return {"a": a, "b": b, **res, "significant": significant}


def log_comparison(a, b, ps_a, ps_b, tags=None):
    """
    Compare two models (A - B) with the paired bootstrap (ss.bootstrap_diff) and save the result.
    ps_a, ps_b: their results per stretch (ss.per_stretch).
    Significant = the 95% interval doesn't include 0.
    """
    return _log_comparison_run(a, b, ss.bootstrap_diff(ps_a, ps_b), tags)


def log_comparison_vs_best(a, ps_a, others, tags=None):
    """
    Compare A with the best of the other models in each bootstrap sample
    (ss.bootstrap_diff_vs_best), and save the result. Used for H0.
    others: {name: results per stretch}.
    """
    res = ss.bootstrap_diff_vs_best(ps_a, others)
    return _log_comparison_run(a, "best of " + ", ".join(others), res, tags)


def log_figure(fig, filename):
    """
    Save a figure as PGF in rq1/figures/, and as PNG in MLflow.
    LaTeX writes the text in a PGF figure, so it uses the report's font.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"pgf.rcfonts": False}):
        fig.savefig(FIGURE_DIR / f"{filename}.pgf", bbox_inches="tight")
    mlflow.log_figure(fig, f"figures/{filename}.png")


def log_df(df, filename, index=True):
    """Save a results table as CSV in rq1/tables/ and in MLflow."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{filename}.csv", index=index)
    mlflow.log_text(df.to_csv(index=index), f"tables/{filename}.csv")
