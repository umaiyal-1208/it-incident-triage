"""Pipeline step 1: validate the data, mask PII and split it into train and test sets."""
import argparse
import os

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from pii import mask

TEAMS = ["Access Management", "Application", "Database", "Hardware", "Network"]


def prepare(input_csv, out_dir, label_noise=0.0, seed=42):
    df = pd.read_csv(input_csv)
    missing = {"scenario_id", "text", "team"} - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if df[["text", "team"]].isna().any().any() or not set(df["team"]) <= set(TEAMS):
        raise ValueError("Dataset has empty values or unknown teams")
    df["text"] = df["text"].map(lambda t: mask(t)[0])

    # Split by scenario inside each team, so near-identical tickets never sit in both sets.
    train_parts, test_parts = [], []
    for _, part in df.groupby(df["scenario_id"].str[:3]):
        tr, te = next(GroupShuffleSplit(1, test_size=0.25, random_state=seed)
                      .split(part, groups=part["scenario_id"]))
        train_parts.append(part.iloc[tr])
        test_parts.append(part.iloc[te])
    train, test = pd.concat(train_parts), pd.concat(test_parts)

    if label_noise > 0:
        # Failure test: damage only the training labels, so evaluation stays honest.
        idx = train.sample(frac=label_noise, random_state=seed).index
        train.loc[idx, "team"] = train.loc[idx, "team"].map(
            lambda t: TEAMS[(TEAMS.index(t) + 1) % len(TEAMS)])

    for name, part in (("train", train), ("test", test)):
        path = os.path.join(out_dir, name)
        os.makedirs(path, exist_ok=True)
        part.to_csv(os.path.join(path, f"{name}.csv"), index=False)
    print(f"train={len(train)} test={len(test)} label_noise={label_noise}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="/opt/ml/processing/input/data/tickets.csv")
    p.add_argument("--output", default="/opt/ml/processing/output")
    p.add_argument("--label-noise", type=float, default=0.0)
    a = p.parse_args()
    prepare(a.input, a.output, a.label_noise)
