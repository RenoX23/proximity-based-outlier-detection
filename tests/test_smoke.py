"""Smoke tests: data generation, detectors, and evaluation all behave sanely."""

import numpy as np
import pytest

from taxi_anomaly import detectors as D
from taxi_anomaly import evaluation as E
from taxi_anomaly.data_generator import generate_dataset
from taxi_anomaly.features import BASE_COLUMNS, DEFAULT_FEATURES, add_derived_features


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(n_normal=800, seed=1)


def test_dataset_has_required_and_derived_columns(dataset):
    for col in BASE_COLUMNS + DEFAULT_FEATURES + ["is_anomaly", "anomaly_type"]:
        assert col in dataset.columns
    assert dataset["is_anomaly"].sum() > 0            # anomalies were injected
    assert dataset["is_anomaly"].isin([0, 1]).all()


def test_add_derived_features_is_idempotent_columns(dataset):
    again = add_derived_features(dataset)
    assert "speed_mph" in again and "coord_distance" in again


@pytest.mark.parametrize("method", list(D.METHODS))
def test_every_method_scores_and_flags(dataset, method):
    out, thr = D.detect(dataset, DEFAULT_FEATURES, method=method, k=15,
                        contamination=0.03)
    assert len(out) == len(dataset)
    assert out["outlier_score"].notna().all()
    assert out["is_outlier"].isin([0, 1]).all()
    assert out["is_outlier"].sum() > 0                # something was flagged


@pytest.mark.parametrize("method", list(D.METHODS))
def test_recall_is_high_on_injected_anomalies(dataset, method):
    # Flag at the true anomaly rate so recall is not capped by too few flags.
    contamination = float(dataset["is_anomaly"].mean())
    out, _ = D.detect(dataset, DEFAULT_FEATURES, method=method, k=15,
                     contamination=contamination)
    m = E.evaluate(dataset["is_anomaly"], out["is_outlier"], out["outlier_score"])
    assert m["recall"] >= 0.8                         # catches most anomalies
    assert m["roc_auc"] >= 0.9                         # strong ranking separability


def test_higher_score_means_more_outlying(dataset):
    out, _ = D.detect(dataset, DEFAULT_FEATURES, method="lof", k=15,
                     contamination=0.03)
    mean_anom = out.loc[out["is_anomaly"] == 1, "outlier_score"].mean()
    mean_norm = out.loc[out["is_anomaly"] == 0, "outlier_score"].mean()
    assert mean_anom > mean_norm


def test_local_vs_global_demo_distinguishes_methods():
    demo = D.local_vs_global_demo()
    X = demo[["x", "y"]].to_numpy()
    lo = demo.index[demo["kind"] == "local outlier"][0]

    knn = D.compute_scores(X, "knn_avg", k=20)
    lof = D.compute_scores(X, "lof", k=20)
    knn_flag, _ = D.flag_top(knn, contamination=0.02)
    lof_flag, _ = D.flag_top(lof, contamination=0.02)

    # The whole point: global k-NN misses the local outlier, LOF catches it.
    assert not knn_flag[lo]
    assert lof_flag[lo]


def test_evaluate_perfect_prediction():
    y = np.array([0, 0, 1, 1])
    m = E.evaluate(y, y, scores=np.array([0.1, 0.2, 0.9, 0.8]))
    assert m["precision"] == 1.0 and m["recall"] == 1.0 and m["f1"] == 1.0
    assert m["roc_auc"] == 1.0
