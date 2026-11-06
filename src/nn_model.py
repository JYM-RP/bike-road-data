"""
Neural network models for surface type.

Step 1: an MLP (multi-layer perceptron) on the same feature table as the
random forest. It plugs into model.evaluate(), so it is tested with exactly
the same ride-based cross-validation and scores:

    import model as m, nn_model as nn
    summary, pred = m.evaluate(win, features, "MLP", model=nn.make_mlp())

Step 3: a GRU (and LSTM) on the raw signal per window (see sequences.py).
It plugs into model.evaluate() the same way. evaluate() hands the model a
table, not raw signals, so the trick is: give every window a row number
(`seq_row`), use that as the only "feature", and let the GRU look up the
signal for those rows itself:

    import sequences as sq
    X_seq = sq.window_sequences(win, recs)
    win_seq = win.assign(seq_row=np.arange(len(win)))
    summary, pred = m.evaluate(win_seq, ["seq_row"], "GRU", model=nn.make_gru(X_seq))

Settings are at the top of this file, so the whole group uses the same values.
"""

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

HIDDEN_LAYERS = (64, 32)  # neurons in each hidden layer: 2 hidden layers
ALPHA = 1e-3              # weight penalty: keeps the weights small so the network doesn't memorise the training rides
MAX_ITER = 1000           # max passes over the training data

# GRU / LSTM settings
SEQ_HIDDEN = 32       # size of the memory (hidden state): 32 numbers that sum up the window so far
SEQ_EPOCHS = 20       # passes over all training windows
SEQ_BATCH = 64        # windows per training step
SEQ_LR = 1e-3         # learning rate: how big a step the weights take each time
SEQ_THREADS = 4       # CPU threads for PyTorch. Its default (all cores) was ~100x SLOWER for
                      # this small network on an 8-core laptop: the threads get in each other's way


class BalancedMLP(ClassifierMixin, BaseEstimator):
    """
    StandardScaler + MLPClassifier, with balanced class weights.

    - StandardScaler: rescales every feature to mean 0 and spread 1. A neural
      network needs this; otherwise features with big numbers (acc_ptp) drown
      out features with small numbers (acc_band_20_50hz). The random forest
      doesn't care, because it only compares values within one feature.
    - Balanced weights: MLPClassifier has no class_weight="balanced" like the
      forest, so we give each window a weight instead. Windows from the smaller
      surfaces (gravel, cobblestone) count more, so all three count equally.
    - Output layer: for 3 classes MLPClassifier uses softmax automatically,
      so predict_proba gives 3 probabilities that add up to 1.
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
        weights = compute_sample_weight("balanced", y)
        self.pipe_.fit(X, y, mlpclassifier__sample_weight=weights)
        self.classes_ = self.pipe_.classes_
        return self

    def predict(self, X):
        return self.pipe_.predict(X)

    def predict_proba(self, X):
        return self.pipe_.predict_proba(X)


def make_mlp(hidden_layer_sizes=HIDDEN_LAYERS, **kwargs):
    """A function seed -> new untrained MLP, the form model.evaluate() expects."""
    return lambda seed: BalancedMLP(hidden_layer_sizes, random_state=seed, **kwargs)


# ---------------------------------------------------------------------------
# Sequence models: GRU and LSTM on the raw signal
# ---------------------------------------------------------------------------

def _build_net(n_channels, n_classes, hidden, cell):
    """The network: a GRU (or LSTM) that reads the window, then one output layer."""
    import torch.nn as tnn

    class SeqNet(tnn.Module):
        def __init__(self):
            super().__init__()
            rnn = tnn.GRU if cell == "gru" else tnn.LSTM
            self.rnn = rnn(n_channels, hidden, batch_first=True)
            self.out = tnn.Linear(hidden, n_classes)   # memory -> one score per surface

        def forward(self, x):
            _, h = self.rnn(x)          # h: the memory after the last step
            if cell == "lstm":
                h = h[0]                # an LSTM returns (memory, cell state)
            return self.out(h[-1])      # raw scores; softmax turns them into probabilities

    return SeqNet()


class SequenceClassifier(ClassifierMixin, BaseEstimator):
    """
    GRU or LSTM on the raw signal of each window.

    `sequences` is the array from sequences.window_sequences(), shape
    (windows, steps, channels). X passed to fit/predict is one column: the row
    number into `sequences` (seq_row). That lets model.evaluate() use its usual
    folds and scores without knowing anything about sequences.

    The same three things as for the MLP:
    - Scaling: every channel to mean 0, spread 1, using the training windows only.
      (Raw acc z shakes ~14 m/s2, gyro y ~0.2 rad/s; unscaled, acc z would dominate.)
    - Balanced weights: mistakes on each surface cost the same, whatever its size.
    - Softmax output: 3 probabilities that add up to 1.
    """

    def __init__(self, sequences=None, cell="gru", hidden=SEQ_HIDDEN, epochs=SEQ_EPOCHS,
                 batch_size=SEQ_BATCH, lr=SEQ_LR, random_state=0, verbose=False):
        self.sequences = sequences
        self.cell = cell
        self.hidden = hidden
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.random_state = random_state
        self.verbose = verbose   # True: print the loss after every epoch, to follow the training

    def _windows(self, X):
        rows = np.asarray(X)[:, 0].astype(int)
        return (self.sequences[rows] - self.mean_) / self.std_

    def fit(self, X, y):
        import os
        import time
        import torch

        torch.set_num_threads(min(SEQ_THREADS, os.cpu_count() or 1))
        torch.manual_seed(self.random_state)
        rows = np.asarray(X)[:, 0].astype(int)
        train = self.sequences[rows]
        self.mean_ = train.mean(axis=(0, 1))
        self.std_ = train.std(axis=(0, 1)) + 1e-8

        self.classes_, y_int = np.unique(np.asarray(y), return_inverse=True)
        counts = np.bincount(y_int, minlength=len(self.classes_))
        class_weight = len(y_int) / (len(self.classes_) * counts)   # same as "balanced"

        xs = torch.tensor(self._windows(X), dtype=torch.float32)
        ys = torch.tensor(y_int, dtype=torch.long)
        self.net_ = _build_net(xs.shape[2], len(self.classes_), self.hidden, self.cell)
        loss_fn = torch.nn.CrossEntropyLoss(weight=torch.tensor(class_weight, dtype=torch.float32))
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)
        gen = torch.Generator().manual_seed(self.random_state)

        # Training: show the windows in random order, a batch at a time. After each
        # batch, nudge the weights so the right surface gets a higher probability.
        self.loss_history_ = []
        self.net_.train()
        started = time.time()
        for epoch in range(self.epochs):
            order = torch.randperm(len(xs), generator=gen)
            total = 0.0
            for start in range(0, len(xs), self.batch_size):
                batch = order[start:start + self.batch_size]
                opt.zero_grad()
                loss = loss_fn(self.net_(xs[batch]), ys[batch])
                loss.backward()
                opt.step()
                total += loss.item() * len(batch)
            self.loss_history_.append(total / len(xs))   # should go down epoch by epoch
            if self.verbose:
                print(f"  epoch {epoch + 1}/{self.epochs}  loss {self.loss_history_[-1]:.3f}  "
                      f"({time.time() - started:.0f} s)", flush=True)
        return self

    def predict_proba(self, X):
        import torch

        xs = torch.tensor(self._windows(X), dtype=torch.float32)
        self.net_.eval()
        with torch.no_grad():
            probs = [torch.softmax(self.net_(xs[i:i + 1024]), dim=1) for i in range(0, len(xs), 1024)]
        return torch.cat(probs).numpy()

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]


def make_gru(sequences, **kwargs):
    """A function seed -> new untrained GRU, the form model.evaluate() expects."""
    return lambda seed: SequenceClassifier(sequences, cell="gru", random_state=seed, **kwargs)


def make_lstm(sequences, **kwargs):
    """A function seed -> new untrained LSTM, the form model.evaluate() expects."""
    return lambda seed: SequenceClassifier(sequences, cell="lstm", random_state=seed, **kwargs)
