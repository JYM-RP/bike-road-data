"""
RQ1: which handlebar-phone sensors are most informative for surface type and
road condition?

Every set of sensors is tested with the same random forest, the same folds
(grouped by stretch) and the same score. Only the sensors change. The
features of each sensor are in src/features.py (shared by all RQs).
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

import model as m


# ---------------------------------------------------------------------------
# Cross-validation that keeps per-stretch results
# ---------------------------------------------------------------------------

def run_cv(win, features, n_repeats=m.N_REPEATS, n_splits=m.PILOT2_N_SPLITS,
           group_col=m.PILOT2_GROUP_COL, permute=None, target="surface"):
    """
    The shared DC2 cross-validation (same folds as model.evaluate with
    group_col="stretch"), repeated `n_repeats` times.

    target  the column to predict: "surface" (default), or "label" for
            smooth vs rough asphalt (pass only the asphalt windows).

    Returns a dict:
      correct     DataFrame, one row per window, one column per repeat:
                  True where that repeat's model got the window right
      permuted    only if `permute` is given ({sensor: [cols]}): the same,
                  but with that sensor's columns shuffled in the test fold.
                  All of a sensor's columns are shuffled TOGETHER, so the
                  sensor loses its information as a whole and correlated
                  features can't cover for each other.
    """
    X = win[features].to_numpy()
    y = win[target].astype(str).to_numpy()
    groups = win[group_col].to_numpy()
    pos = {c: i for i, c in enumerate(features)}

    correct = np.zeros((len(win), n_repeats), dtype=bool)
    perm = {s: np.zeros((len(win), n_repeats), dtype=bool) for s in (permute or {})}
    for seed in range(n_repeats):
        folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        rng = np.random.default_rng(seed)
        for train, test in folds.split(X, y, groups=groups):
            assert not set(groups[train]) & set(groups[test])
            clf = m.make_model(seed).fit(X[train], y[train])
            correct[test, seed] = clf.predict(X[test]) == y[test]
            for s, cols in (permute or {}).items():
                Xp = X[test].copy()
                idx = [pos[c] for c in cols]
                Xp[:, idx] = Xp[rng.permutation(len(test))][:, idx]
                perm[s][test, seed] = clf.predict(Xp) == y[test]

    def frame(a):
        return pd.DataFrame(a, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])

    out = {"correct": frame(correct)}
    if permute:
        out["permuted"] = {s: frame(a) for s, a in perm.items()}
    return out


def run_cv_new_rider(win, features, n_repeats=3, n_splits=m.PILOT2_N_SPLITS,
                     group_col=m.PILOT2_GROUP_COL, rider_col="userId"):
    """
    New rider AND new road: the crowdsourcing case.

    The same stretch folds as run_cv. Inside each fold, every rider takes a
    turn as the test rider: the model trains on the OTHER riders' windows on
    the training stretches, and is tested on the test rider's windows on the
    test stretches. So every window is predicted by a model that has seen
    neither its road nor its rider/phone/mount.

    Leaving a rider out also removes about a third of the training windows.
    So the same loop also trains a control model that may use the test
    rider's other stretches, but on a random sample of exactly the same
    size. The gap between the two is the effect of the rider, not of
    having less data.

    Returns {"new_rider": correct, "seen_rider_same_size": correct}, each a
    DataFrame like run_cv's "correct" (one row per window, one column per repeat).
    """
    X = win[features].to_numpy()
    y = win["surface"].astype(str).to_numpy()
    groups = win[group_col].to_numpy()
    riders = win[rider_col].astype(str).to_numpy()

    new = np.zeros((len(win), n_repeats), dtype=bool)
    ctrl = np.zeros((len(win), n_repeats), dtype=bool)
    for seed in range(n_repeats):
        folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        rng = np.random.default_rng(seed)
        for train, test in folds.split(X, y, groups=groups):
            for r in np.unique(riders):
                te = test[riders[test] == r]
                if len(te) == 0:
                    continue
                tr_new = train[riders[train] != r]
                tr_ctrl = rng.choice(train, size=len(tr_new), replace=False)
                assert not set(riders[tr_new]) & {r}
                assert not set(groups[tr_new]) & set(groups[te])
                new[te, seed] = m.make_model(seed).fit(X[tr_new], y[tr_new]).predict(X[te]) == y[te]
                ctrl[te, seed] = m.make_model(seed).fit(X[tr_ctrl], y[tr_ctrl]).predict(X[te]) == y[te]

    def frame(a):
        return pd.DataFrame(a, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])

    return {"new_rider": frame(new), "seen_rider_same_size": frame(ctrl)}


def per_stretch(win, correct, target="surface"):
    """
    Share of windows correct per stretch (averaged over repeats), with the
    stretch's class (`target`: its surface, or flat/poor_pavement) as the
    first index level.
    """
    df = pd.DataFrame({"stretch": win["stretch"].astype(str),
                       target: win[target].astype(str),
                       "correct": correct.mean(axis=1)})
    return df.groupby([target, "stretch"])["correct"].mean()


def stretch_score(ps):
    """
    Balanced accuracy where every stretch counts equally (the same score as
    balanced_accuracy_per_stretch in model.py): average the stretches per
    surface, then average the surfaces.
    """
    return ps.groupby(level=0).mean().mean()


def window_score(win, correct, target="surface"):
    """The usual balanced accuracy (each class counts equally, windows within it), averaged over repeats."""
    surf = win[target].astype(str).to_numpy()
    per_rep = [pd.Series(correct[c].to_numpy()).groupby(surf).mean().mean() for c in correct]
    return float(np.mean(per_rep))


def summarise(win, correct, name, target="surface"):
    """One row: both scores and the share correct per class (surface, or flat/poor_pavement)."""
    ps = per_stretch(win, correct, target)
    row = {"window_bal_acc": window_score(win, correct, target), "stretch_bal_acc": stretch_score(ps)}
    row.update({f"{s}": v for s, v in ps.groupby(level=0).mean().items()})
    return pd.DataFrame([row], index=[name])


def bootstrap_diff(ps_a, ps_b, n_boot=5000, seed=0):
    """
    Is set A really better than set B? Paired comparison on the same stretches.

    Draws stretches with replacement WITHIN each surface (so each surface
    keeps its number of stretches), and computes stretch_score(A) - stretch_score(B)
    on the same draw. Returns the observed difference, a 95% interval, and the
    share of draws where A was not better.

    With only 4 gravel and 4 cobblestone stretches this interval is rough,
    but it is honest about the main uncertainty: which roads we happened to ride.
    """
    rng = np.random.default_rng(seed)
    a, b = ps_a.sort_index(), ps_b.reindex(ps_a.sort_index().index)
    surfaces = a.index.get_level_values(0)
    blocks = {s: np.flatnonzero(surfaces == s) for s in pd.unique(surfaces)}
    av, bv = a.to_numpy(), b.to_numpy()
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        sa, sb = [], []
        for idx in blocks.values():
            pick = rng.choice(idx, size=len(idx), replace=True)
            sa.append(av[pick].mean())
            sb.append(bv[pick].mean())
        diffs[i] = np.mean(sa) - np.mean(sb)
    obs = stretch_score(a) - stretch_score(b)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": obs, "ci_low": lo, "ci_high": hi, "share_not_better": (diffs <= 0).mean()}


def compare(a, b, ps_a, ps_b):
    """
    Compare two models (A - B) with the paired bootstrap (bootstrap_diff).
    ps_a, ps_b: their results per stretch (per_stretch).
    Significant = the 95% interval doesn't include 0.
    """
    res = bootstrap_diff(ps_a, ps_b)
    return {"a": a, "b": b, **res, "significant": bool(res["ci_low"] > 0 or res["ci_high"] < 0)}


def bootstrap_diff_vs_best(ps_a, others, n_boot=5000, seed=0):
    """
    Is A better than ALL the others? One test instead of one per competitor.

    Same redraws as bootstrap_diff (stretches with replacement within each
    surface), but on each draw: stretch_score(A) minus the HIGHEST score among
    `others` ({name: per-stretch scores}) on that same draw. A only counts as
    better if it beats whichever other model is best on that draw.

    Returns the observed difference (A minus the best other), the 95%
    interval, the share of draws where A was not better (a one-sided p),
    and which other model was best on the full data.
    """
    rng = np.random.default_rng(seed)
    a = ps_a.sort_index()
    names = list(others)
    o = np.vstack([others[n].reindex(a.index).to_numpy() for n in names])   # (models, stretches)
    surfaces = a.index.get_level_values(0)
    blocks = [np.flatnonzero(surfaces == s) for s in pd.unique(surfaces)]
    av = a.to_numpy()
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        picks = [rng.choice(idx, size=len(idx), replace=True) for idx in blocks]
        sa = np.mean([av[p].mean() for p in picks])
        so = np.mean([o[:, p].mean(axis=1) for p in picks], axis=0)   # one score per other model
        diffs[i] = sa - so.max()
    other_scores = {n: stretch_score(others[n]) for n in names}
    best = max(other_scores, key=other_scores.get)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": stretch_score(a) - other_scores[best], "ci_low": lo, "ci_high": hi,
            "share_not_better": (diffs <= 0).mean(), "best_other": best}
