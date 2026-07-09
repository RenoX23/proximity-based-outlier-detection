"""Evaluation helpers.

Because the demo dataset carries ground-truth labels, we can quantify how well
an unsupervised proximity detector recovers the injected anomalies -- precision,
recall, F1, a confusion matrix, and threshold-free ranking metrics (ROC-AUC and
average precision).
"""

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate(y_true, y_pred, scores=None):
    """Return a dict of classification metrics for flagged outliers.

    `scores` (optional, higher = more outlying) adds ranking metrics that do not
    depend on the chosen threshold.
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()

    metrics = {
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }
    if scores is not None and len(np.unique(y_true)) > 1:
        metrics["roc_auc"] = float(roc_auc_score(y_true, scores))
        metrics["avg_precision"] = float(average_precision_score(y_true, scores))
    return metrics


def confusion_frame(y_true, y_pred):
    """Confusion matrix as a labelled DataFrame (for display)."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    return pd.DataFrame(
        cm,
        index=["Actual: normal", "Actual: anomaly"],
        columns=["Predicted: normal", "Predicted: anomaly"],
    )


def recall_by_type(df, truth_col="is_anomaly", pred_col="is_outlier",
                   type_col="anomaly_type"):
    """Per-anomaly-type recall: how many of each injected type were caught."""
    sub = df[df[truth_col] == 1]
    grouped = sub.groupby(type_col)[pred_col].agg(caught="sum", total="count")
    grouped["recall"] = grouped["caught"] / grouped["total"]
    return grouped.reset_index().rename(columns={type_col: "anomaly_type"})
