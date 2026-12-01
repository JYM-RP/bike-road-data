"""
Train and evaluate surface-type models on the window table.

The key rule: windows from the same ride are never in both training and
test data. Neighbouring windows overlap and look almost identical, so if they
were split up, the model would be tested on things it has practically
already seen, and the score would look better than it really is.

Usage (in a notebook):
    import model as m
    res = m.evaluate(win, features, name="vibration only")
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import accuracy_score, balanced_accuracy_score, recall_score

N_SPLITS = 5      # cross-validation: rides are split into 5 groups
N_REPEATS = 5     # the whole thing is repeated 5 times with different groupings
N_TREES = 300     # trees in the random forest
GROUP_COL = "uploadId"   # what is kept together in one fold: a ride (pilot 1)

# Pilot 2: keep whole stretches together, so the model is always tested on a
# road it has never seen. 4 folds, because there are only 4 cobblestone
# stretches: then every test fold gets exactly one.
PILOT2_GROUP_COL = "stretch"
PILOT2_N_SPLITS = 4


def make_model(seed=0):
    """
    A random forest: many decision trees, each trained on a random part of the
    data, voting on the answer. class_weight="balanced" makes mistakes on the
    smaller surfaces (gravel, cobblestone) count as much as mistakes on asphalt.
    """
    return RandomForestClassifier(n_estimators=N_TREES, class_weight="balanced",
                                  random_state=seed, n_jobs=-1)


def cross_val_predict_by_ride(win, features, seed=0, model="forest", n_splits=N_SPLITS,
                              group_col=GROUP_COL):
    """
    Predict a surface for every window, using models that never saw that
    window's ride (group_col="uploadId") or stretch (group_col="stretch").

    The rides are divided into `n_splits` groups with about the same mix of
    surfaces in each (StratifiedGroupKFold). Each group takes a turn as the
    test set while the model trains on the others. In the end every window has
    exactly one prediction, made by a model that didn't train on its ride.

    model="forest"   the random forest on `features`
    model="majority" always guess the most common surface in the training data
    model=<function> any other model: a function that takes a seed and returns
                     a new, untrained scikit-learn model (e.g. nn_model.make_mlp())
    """
    X = win[features].to_numpy()
    y = win["surface"].astype(str).to_numpy()
    groups = win[group_col].to_numpy()

    pred = np.empty(len(win), dtype=object)
    folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for train, test in folds.split(X, y, groups=groups):
        assert not set(groups[train]) & set(groups[test])   # no ride/stretch in both
        if model == "majority":
            pred[test] = pd.Series(y[train]).mode()[0]
        else:
            build = make_model if model == "forest" else model
            clf = build(seed).fit(X[train], y[train])
            pred[test] = clf.predict(X[test])
    return pred


def scores(y_true, y_pred, classes):
    """
    accuracy           share of windows predicted correctly
    balanced_accuracy  the average of the per-surface scores below, so every
                       surface counts equally no matter how many windows it has
    recall_<surface>   of the windows that really are this surface, the share
                       the model got right
    """
    out = {
        "accuracy": accuracy_score(y_true, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_true, y_pred),
    }
    rec = recall_score(y_true, y_pred, labels=classes, average=None, zero_division=0)
    out.update({f"recall_{c}": r for c, r in zip(classes, rec)})
    return out


def balanced_accuracy_equal_groups(y_true, y_pred, groups, classes):
    """
    Balanced accuracy where every group (e.g. every stretch) counts equally,
    no matter how many windows it has.

    1. For each stretch: the share of its windows predicted correctly.
    2. For each surface: the average over its stretches.
    3. The average over the surfaces.

    Why: in pilot 2 the shared stretches (ridden by all three riders) have
    about three times as many windows. C4 alone is 75% of the cobblestone
    windows, so the normal score mostly measures C4. Here C4 counts as 1 of
    the 4 cobblestone stretches.
    """
    df = pd.DataFrame({"surface": y_true, "group": groups, "correct": y_true == y_pred})
    per_group = df.groupby(["surface", "group"])["correct"].mean()
    per_surface = per_group.groupby(level="surface").mean()
    return per_surface.reindex(classes).mean()


def evaluate(win, features, name, model="forest", n_repeats=N_REPEATS, n_splits=N_SPLITS,
             group_col=GROUP_COL):
    """
    Run the cross-validation `n_repeats` times with different groupings of
    rides (or stretches, with group_col="stretch"), and return:
      summary  one row: the average score over the repeats, and the spread (std)
      pred     the predictions from the first repeat, one per window, for
               confusion matrices and ride-level results
    With so few rides, the score depends on which rides end up in the test
    groups. Repeating shows how much it jumps around.

    When grouping by something other than ride (e.g. stretch), the summary
    also has balanced_accuracy_per_<group>: the same score, but with every
    stretch counting equally (see balanced_accuracy_equal_groups).
    """
    classes = [c for c in win["surface"].cat.categories if c in set(win["surface"].astype(str))]
    y = win["surface"].astype(str).to_numpy()
    groups = win[group_col].to_numpy()
    equal_col = f"balanced_accuracy_per_{group_col}"
    runs, first_pred = [], None
    for seed in range(n_repeats):
        pred = cross_val_predict_by_ride(win, features, seed=seed, model=model,
                                         n_splits=n_splits, group_col=group_col)
        if first_pred is None:
            first_pred = pred
        run = scores(y, pred, classes)
        if group_col != "uploadId":
            run[equal_col] = balanced_accuracy_equal_groups(y, pred, groups, classes)
        runs.append(run)
    runs = pd.DataFrame(runs)
    summary = runs.mean().to_frame(name).T
    summary["balanced_accuracy_std"] = runs["balanced_accuracy"].std()
    summary.insert(0, "windows", len(win))
    summary.insert(1, "rides", win["uploadId"].nunique())
    if group_col != "uploadId":
        plural = {"stretch": "stretches"}.get(group_col, f"{group_col}s")
        summary.insert(2, plural, win[group_col].nunique())
    return summary, pd.Series(first_pred, index=win.index, name="predicted")


def ride_level(win, pred):
    """
    Long stretches of road: let all windows of a ride vote, and give the ride
    the most common predicted surface. Returns one row per ride.
    """
    df = win[["uploadId", "label", "surface"]].copy()
    df["predicted"] = pred
    rides = df.groupby("uploadId", observed=True).agg(
        label=("label", "first"),
        surface=("surface", "first"),
        predicted=("predicted", lambda p: p.mode()[0]),
        windows=("predicted", "size"),
        share_agreeing=("predicted", lambda p: (p == p.mode()[0]).mean()),
    )
    rides["correct"] = rides["surface"].astype(str) == rides["predicted"]
    return rides


def feature_importance(win, features, seed=0):
    """
    Train one forest on all windows and ask which features it used most.
    A rough guide only: when two features measure almost the same thing
    (like acc_std and acc_rms), they share the credit.
    """
    clf = make_model(seed).fit(win[features].to_numpy(), win["surface"].astype(str))
    return pd.Series(clf.feature_importances_, index=features).sort_values(ascending=False)


def train_final(win, features, seed=0):
    """
    Train one model on ALL the windows. Cross-validation is for measuring how
    good the model is; this is the model we actually use on new rides.
    """
    return make_model(seed).fit(win[features].to_numpy(), win["surface"].astype(str))


def predict(clf, windows, features):
    """
    Predicted surface for each window, plus how sure the model is:
    prob_<surface> is the share of the forest's trees that voted for that
    surface (0 to 1).
    """
    out = windows.copy()
    probs = clf.predict_proba(windows[features].to_numpy())
    for c, p in zip(clf.classes_, probs.T):
        out[f"prob_{c}"] = p
    out["predicted"] = clf.classes_[probs.argmax(axis=1)]
    out["confidence"] = probs.max(axis=1)
    return out
