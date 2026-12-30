"""Pipeline step 2: train the classifier and package it as a SageMaker model.tar.gz."""
import argparse
import os
import tarfile

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


def train(train_csv, out_dir):
    df = pd.read_csv(train_csv)
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english"),
        LogisticRegression(C=10, max_iter=1000, random_state=42),
    )
    model.fit(df["text"], df["team"])

    os.makedirs(out_dir, exist_ok=True)
    model_path = os.path.join(out_dir, "model.joblib")
    joblib.dump(model, model_path)
    handler = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inference.py")
    archive = os.path.join(out_dir, "model.tar.gz")
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(model_path, arcname="model.joblib")
        tar.add(handler, arcname="code/inference.py")
    os.remove(model_path)
    print(f"Trained on {len(df)} tickets -> {archive}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--train", default="/opt/ml/processing/input/train/train.csv")
    p.add_argument("--output", default="/opt/ml/processing/output/model")
    a = p.parse_args()
    train(a.train, a.output)
