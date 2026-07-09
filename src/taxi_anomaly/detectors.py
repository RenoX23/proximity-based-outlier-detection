"""Proximity-based outlier detectors.

Two sub-families of proximity-based outlier detection are implemented so they
can be compared side by side in the demo:

Distance-based (global)
    * ``knn_avg``  - average distance to the k nearest neighbours
    * ``knn_kth``  - distance to the k-th nearest neighbour
    * ``db``       - DB(eps, pi): fraction of points *farther* than eps
                     (Knorr & Ng count-based definition)

Density-based (local)
    * ``lof``      - Local Outlier Factor (Breunig et al. 2000)

Every score follows the convention **higher = more outlying**, so the top
`contamination` fraction can be flagged uniformly.
"""

import numpy as np
import pandas as pd
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.preprocessing import StandardScaler

# name -> (display label, family)
METHODS = {
    "knn_avg": ("k-NN average distance", "Distance-based"),
    "knn_kth": ("k-th NN distance", "Distance-based"),
    "db": ("DB(eps, pi) count", "Distance-based"),
    "lof": ("Local Outlier Factor (LOF)", "Density-based"),
}


# --------------------------------------------------------------------------- #
# Individual scorers (input X is assumed already standardized)
# --------------------------------------------------------------------------- #
def knn_avg_distance(X, k=20):
    """Average distance from each point to its k nearest neighbours."""
    nn = NearestNeighbors(n_neighbors=k + 1).fit(X)  # +1: first neighbour is self
    dist, _ = nn.kneighbors(X)
    return dist[:, 1:].mean(axis=1)                  # drop the self-distance column


def knn_kth_distance(X, k=20):
    """Distance from each point to its k-th nearest neighbour."""
    nn = NearestNeighbors(n_neighbors=k + 1).fit(X)
    dist, _ = nn.kneighbors(X)
    return dist[:, -1]


def lof_scores(X, k=20):
    """Local Outlier Factor. Returns the LOF value (~1 normal, >>1 outlier)."""
    lof = LocalOutlierFactor(n_neighbors=k)
    lof.fit_predict(X)
    # sklearn stores the *negative* LOF; flip the sign to get the usual score.
    return -lof.negative_outlier_factor_


def auto_eps(X, k=20, quantile=0.5):
    """A data-driven radius for DB(eps, pi): the median k-th NN distance."""
    nn = NearestNeighbors(n_neighbors=k + 1).fit(X)
    dist, _ = nn.kneighbors(X)
    return float(np.quantile(dist[:, -1], quantile))


def db_scores(X, eps):
    """Knorr & Ng DB(eps, pi): fraction of *other* points farther than eps.

    A point with few neighbours inside radius ``eps`` is isolated, so the
    fraction of points beyond ``eps`` is high -> higher score = more outlying.
    """
    nn = NearestNeighbors(radius=eps).fit(X)
    neigh = nn.radius_neighbors(X, return_distance=False)
    n = len(X)
    within = np.fromiter((len(a) - 1 for a in neigh), dtype=float, count=n)  # minus self
    return 1.0 - within / max(n - 1, 1)


# --------------------------------------------------------------------------- #
# Unified interface
# --------------------------------------------------------------------------- #
def compute_scores(X, method, k=20, eps=None):
    """Dispatch to the requested scorer. `X` must be standardized."""
    if method == "knn_avg":
        return knn_avg_distance(X, k)
    if method == "knn_kth":
        return knn_kth_distance(X, k)
    if method == "lof":
        return lof_scores(X, k)
    if method == "db":
        eps = auto_eps(X, k) if eps is None else eps
        return db_scores(X, eps)
    raise ValueError(f"Unknown method '{method}'. Choose from {list(METHODS)}.")


def flag_top(scores, contamination):
    """Flag the top `contamination` fraction of scores as outliers.

    Returns (boolean_mask, threshold).
    """
    n = len(scores)
    n_out = max(1, int(round(n * contamination)))
    threshold = np.sort(scores)[-n_out]
    return scores >= threshold, float(threshold)


def standardize(df, features):
    """Z-score the selected feature columns (essential for distance metrics)."""
    return StandardScaler().fit_transform(df[features].to_numpy(dtype=float))


def detect(df, features, method="lof", k=20, contamination=0.03, eps=None):
    """Run a detector end-to-end on a trips DataFrame.

    Returns a copy of `df` with two extra columns:
      * ``outlier_score`` - the raw proximity score (higher = more outlying)
      * ``is_outlier``    - 1 if in the top `contamination` fraction, else 0
    plus the score threshold used.
    """
    X = standardize(df, features)
    scores = compute_scores(X, method, k=k, eps=eps)
    mask, threshold = flag_top(scores, contamination)
    out = df.copy()
    out["outlier_score"] = scores
    out["is_outlier"] = mask.astype(int)
    return out, threshold


# --------------------------------------------------------------------------- #
# Teaching aid: why LOF (local) beats plain distance (global)
# --------------------------------------------------------------------------- #
def local_vs_global_demo(seed=7):
    """A 2-D dataset with two clusters of *different density*.

    It contains a **local outlier** sitting just outside the tight dense
    cluster. Its absolute distance to neighbours is small -- smaller than the
    normal spacing inside the sparse cluster -- so global k-NN distance ranks
    ordinary sparse-cluster points above it and *misses* it. LOF compares each
    point to its neighbours' density and flags it correctly. A **global
    outlier**, far from everything, is caught by both.
    """
    rng = np.random.default_rng(seed)
    dense = rng.normal([0.0, 0.0], 0.15, size=(200, 2))   # tight, high density
    sparse = rng.normal([5.0, 5.0], 0.9, size=(25, 2))    # loose, low density
    local_outlier = np.array([[0.9, 0.1]])                # just outside dense
    global_outlier = np.array([[3.0, -3.0]])              # far from both

    X = np.vstack([dense, sparse, local_outlier, global_outlier])
    kind = (["dense"] * len(dense) + ["sparse"] * len(sparse)
            + ["local outlier"] + ["global outlier"])
    return pd.DataFrame({"x": X[:, 0], "y": X[:, 1], "kind": kind})
