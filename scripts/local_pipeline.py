"""Run prepare -> train -> evaluate -> gate on this machine, with no AWS calls.

python scripts/local_pipeline.py                     a good model: would be registered
python scripts/local_pipeline.py --label-noise 0.8   a bad model: rejected, exit code 1
"""
import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml"))
from evaluate import evaluate  # noqa: E402
from prepare import prepare  # noqa: E402
from train import train  # noqa: E402


def run(out, label_noise=0.0):
    prepare(ROOT / "data" / "tickets.csv", str(out), label_noise)
    train(f"{out}/train/train.csv", f"{out}/model")
    return evaluate(f"{out}/model/model.tar.gz", f"{out}/test/test.csv", f"{out}/evaluation")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--label-noise", type=float, default=0.0)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        gate = run(tmp, a.label_noise)["gate"]
    if gate["passed"]:
        print("\nGATE PASSED: the model would be registered as PendingManualApproval")
    else:
        print("\nGATE FAILED: the model is NOT registered\n - " + "\n - ".join(gate["failures"]))
        sys.exit(1)
