"""
RQ3: the models and the cross-validation.

run_cv uses exactly the same folds as RQ1 (sensor_study.run_cv): the same
StratifiedGroupKFold over stretches with the same seeds. The only difference
is that the model can be chosen, so the random forest from RQ1 and the neural
networks are tested on exactly the same windows.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

import model as m

# MLP settings (borrowed from the old neural-models branch as a starting point)
HIDDEN_LAYERS = (64, 32)  # two hidden layers with 64 and 32 neurons
ALPHA = 1e-3              # weight penalty, keeps the network from memorising the training stretches
MAX_ITER = 1000           # max passes over the training data


class BalancedMLP(ClassifierMixin, BaseEstimator):
    """
    StandardScaler + MLPClassifier with balanced class weights.

    - StandardScaler: rescales every feature to mean 0 and spread 1 using the
      TRAINING windows only. A neural network needs this. It is not the same
      as the per-rider Z-score normalisation.
    - Balanced weights: like class_weight="balanced" in the random forest, so
      mistakes on gravel and cobblestone count as much as mistakes on asphalt.
    """

    def __init__(self, hidden_layer_sizes=HIDDEN_LAYERS, alpha=ALPHA,
                 max_iter=MAX_ITER, random_state=0):
        self.hidden_layer_sizes = hidden_layer_sizes
        self.alpha = alpha
        self.max_iter = max_iter
        self.random_state = random_state

    def fit(self, X, y):
        self.pipe_ = make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=self.hidden_layer_sizes, alpha=self.alpha,
                          max_iter=self.max_iter, random_state=self.random_state),
        )
        self.pipe_.fit(X, y, mlpclassifier__sample_weight=compute_sample_weight("balanced", y))
        self.classes_ = self.pipe_.classes_
        return self

    def predict(self, X):
        return self.pipe_.predict(X)


def make_mlp(seed=0):
    return BalancedMLP(random_state=seed)


def make_forest(seed=0):
    """The random forest from RQ1 (300 trees, balanced class weights)."""
    return m.make_model(seed)


def run_cv(win, features, make_model, n_repeats=m.N_REPEATS, n_splits=m.PILOT2_N_SPLITS,
           group_col=m.PILOT2_GROUP_COL, target="surface"):
    """
    New-stretch test with the RQ1 folds. Returns a DataFrame with one row per
    window and one column per repeat: True where the model got it right.
    """
    X = win[features].to_numpy()
    y = win[target].astype(str).to_numpy()
    groups = win[group_col].to_numpy()

    correct = np.zeros((len(win), n_repeats), dtype=bool)
    for seed in range(n_repeats):
        folds = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        for train, test in folds.split(X, y, groups=groups):
            assert not set(groups[train]) & set(groups[test])
            clf = make_model(seed).fit(X[train], y[train])
            correct[test, seed] = clf.predict(X[test]) == y[test]
    return pd.DataFrame(correct, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])


def run_cv_new_rider(win, features, make_model, n_repeats=3, n_splits=m.PILOT2_N_SPLITS,
                     group_col=m.PILOT2_GROUP_COL, rider_col="userId"):
    """
    New-rider test with the RQ1 folds (a copy of sensor_study.run_cv_new_rider
    where the model can be chosen). Inside each stretch fold, every rider takes
    a turn as the test rider:

      new_rider             trained only on the OTHER riders' windows
      seen_rider_same_size  trained on a random sample of the training windows
                            of the same size, which may include the test rider

    Returns {"new_rider": correct, "seen_rider_same_size": correct}.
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
                new[te, seed] = make_model(seed).fit(X[tr_new], y[tr_new]).predict(X[te]) == y[te]
                ctrl[te, seed] = make_model(seed).fit(X[tr_ctrl], y[tr_ctrl]).predict(X[te]) == y[te]

    def frame(a):
        return pd.DataFrame(a, index=win.index, columns=[f"seed{i}" for i in range(n_repeats)])

    return {"new_rider": frame(new), "seen_rider_same_size": frame(ctrl)}


# ---------------------------------------------------------------------------
# GRU
# ---------------------------------------------------------------------------

# GRU settings (hidden size borrowed from the old neural-models branch)
GRU_HIDDEN = 32     # size of the memory: 32 numbers that sum up the window so far
GRU_EPOCHS = 20     # passes over all training windows
GRU_BATCH = 64      # windows per training step
GRU_LR = 1e-3       # learning rate: how big a step the weights take each time
GRU_THREADS = 4     # CPU threads; more threads were much slower for this small network


class GRUClassifier(ClassifierMixin, BaseEstimator):
    """
    A GRU that reads the signal of a window sample by sample, and predicts the
    surface from its memory after the last sample.

    X has one row per window and n_channels * N_STEPS columns (channel after
    channel, e.g. 200 mag samples then 200 vert samples).

    - Scaling: every channel is rescaled to mean 0 and spread 1 using the
      TRAINING windows only (like StandardScaler in the MLP). This is not
      the per-rider Z-score normalisation.
    - Balanced class weights in the loss, like the random forest and the MLP.
    """

    def __init__(self, n_channels=1, hidden=GRU_HIDDEN, epochs=GRU_EPOCHS,
                 batch=GRU_BATCH, lr=GRU_LR, random_state=0):
        self.n_channels = n_channels
        self.hidden = hidden
        self.epochs = epochs
        self.batch = batch
        self.lr = lr
        self.random_state = random_state

    def _sequences(self, X):
        # (windows, n_channels * steps) -> (windows, steps, n_channels), scaled
        X = np.asarray(X, dtype=np.float32).reshape(len(X), self.n_channels, -1).transpose(0, 2, 1)
        return (X - self.mean_) / self.std_

    def fit(self, X, y):
        import torch
        from torch import nn

        torch.set_num_threads(GRU_THREADS)
        torch.manual_seed(self.random_state)
        rng = np.random.default_rng(self.random_state)

        raw = np.asarray(X, dtype=np.float32).reshape(len(X), self.n_channels, -1)
        self.mean_ = raw.mean(axis=(0, 2)).astype(np.float32)
        self.std_ = raw.std(axis=(0, 2)).astype(np.float32)
        Xs = torch.from_numpy(np.ascontiguousarray(self._sequences(X)))

        self.classes_, yi = np.unique(np.asarray(y), return_inverse=True)
        yt = torch.from_numpy(yi.astype(np.int64))
        weights = torch.tensor(len(yi) / (len(self.classes_) * np.bincount(yi)), dtype=torch.float32)

        self.gru_ = nn.GRU(self.n_channels, self.hidden, batch_first=True)
        self.out_ = nn.Linear(self.hidden, len(self.classes_))
        params = list(self.gru_.parameters()) + list(self.out_.parameters())
        opt = torch.optim.Adam(params, lr=self.lr)
        loss_fn = nn.CrossEntropyLoss(weight=weights)

        for _ in range(self.epochs):
            order = rng.permutation(len(yi))
            for start in range(0, len(order), self.batch):
                idx = torch.from_numpy(order[start:start + self.batch])
                _, h = self.gru_(Xs[idx])
                loss = loss_fn(self.out_(h[-1]), yt[idx])
                opt.zero_grad()
                loss.backward()
                opt.step()
        return self

    def predict(self, X):
        import torch

        with torch.no_grad():
            _, h = self.gru_(torch.from_numpy(np.ascontiguousarray(self._sequences(X))))
            return self.classes_[self.out_(h[-1]).argmax(dim=1).numpy()]


def make_gru(seed=0):
    return GRUClassifier(n_channels=1, random_state=seed)


def make_gru_2ch(seed=0):
    """For the extra test: magnitude + vertical acceleration."""
    return GRUClassifier(n_channels=2, random_state=seed)


# ---------------------------------------------------------------------------
# Gradient boosting (extra test on the gradientBoostinTest branch)
# ---------------------------------------------------------------------------

def make_boosting(seed=0):
    """
    Gradient boosting: many small decision trees, built one after another,
    where each new tree tries to fix the mistakes of the trees before it.
    (A random forest builds its trees independently and lets them vote.)
    scikit-learn's default settings, with balanced class weights like the
    random forest. It handles missing values itself.
    """
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(class_weight="balanced", random_state=seed)
