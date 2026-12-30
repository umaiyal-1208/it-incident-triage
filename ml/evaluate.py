"""Pipeline step 3: score the packaged model on held-out scenarios and apply the gate."""
import argparse
import json
import os
import tarfile
import tempfile

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, recall_score

from gate import check


def evaluate(model_tar, test_csv, out_dir):
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(model_tar) as tar:
            tar.extract("model.joblib", tmp)
        model = joblib.load(os.path.join(tmp, "model.joblib"))
    test = pd.read_csv(test_csv)
    y, pred = test["team"], model.predict(test["text"])
    teams = sorted(y.unique())
    recalls = recall_score(y, pred, labels=teams, average=None, zero_division=0)
    accuracy = accuracy_score(y, pred)
    metrics = {
        "macro_f1": round(float(f1_score(y, pred, average="macro")), 4),
        "accuracy": round(float(accuracy), 4),
        "min_team_recall": round(float(min(recalls)), 4),
        "gain_over_baseline": round(float(accuracy - y.value_counts(normalize=True).max()), 4),
        "test_rows": int(len(test)),
    }
    report = {
        "metrics": metrics,
        "recall_by_team": {t: round(float(r), 4) for t, r in zip(teams, recalls)},
        "gate": check(metrics),
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "evaluation.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="/opt/ml/processing/input/model/model.tar.gz")
    p.add_argument("--test", default="/opt/ml/processing/input/test/test.csv")
    p.add_argument("--output", default="/opt/ml/processing/output/evaluation")
    a = p.parse_args()
    evaluate(a.model, a.test, a.output)
