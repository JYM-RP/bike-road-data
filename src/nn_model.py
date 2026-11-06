"""
Neural network models for surface type.

Step 1: an MLP (multi-layer perceptron) on the same feature table as the
random forest. It plugs into model.evaluate(), so it is tested with exactly
the same ride-based cross-validation and scores:

    import model as m, nn_model as nn
    summary, pred = m.evaluate(win, features, "MLP", model=nn.make_mlp())

Settings are at the top of this file, so the whole group uses the same values.
"""

from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

HIDDEN_LAYERS = (64, 32)  # neurons in each hidden layer: 2 hidden layers
ALPHA = 1e-3              # weight penalty: keeps the weights small so the network doesn't memorise the training rides
MAX_ITER = 1000           # max passes over the training data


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
