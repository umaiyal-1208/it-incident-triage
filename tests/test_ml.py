import json
import tarfile

import pytest

import inference
from definition import build
from gate import CRITERIA, check
from local_pipeline import run


def test_good_model_passes_and_serves(tmp_path):
    assert run(tmp_path)["gate"]["passed"] == 1
    with tarfile.open(tmp_path / "model/model.tar.gz") as tar:
        assert set(tar.getnames()) == {"model.joblib", "code/inference.py"}
        tar.extractall(tmp_path / "served")
    model = inference.model_fn(str(tmp_path / "served"))
    text = inference.input_fn('{"text": "VPN connection drops"}', "application/json")
    body, content_type = inference.output_fn(inference.predict_fn(text, model), "application/json")
    assert json.loads(body)["team"] == "Network" and content_type == "application/json"


def test_bad_model_is_rejected(tmp_path):
    gate = run(tmp_path, label_noise=0.8)["gate"]
    assert gate["passed"] == 0 and any("macro_f1" in f for f in gate["failures"])


def test_train_and_test_share_no_scenario(tmp_path):
    import pandas as pd
    run(tmp_path)
    train, test = (pd.read_csv(tmp_path / n / f"{n}.csv") for n in ("train", "test"))
    assert not set(train.scenario_id) & set(test.scenario_id)
    assert not train.text.str.contains("@example.com").any()


@pytest.mark.parametrize("metric", CRITERIA)
def test_each_criterion_can_fail_the_gate(metric):
    good = {k: v for k, v in CRITERIA.items()}
    assert check(good)["passed"] == 1
    assert check({**good, metric: CRITERIA[metric] - 0.01})["passed"] == 0
    assert check({**good, metric: float("nan")})["passed"] == 0
    del good[metric]
    assert check(good)["passed"] == 0


def test_register_is_only_reachable_through_the_gate():
    steps = build("123456789012")["Steps"]
    assert "RegisterModel" not in [s["Type"] for s in steps]
    gate = steps[-1]["Arguments"]
    assert [s["Type"] for s in gate["IfSteps"]] == ["RegisterModel"]
    assert [s["Type"] for s in gate["ElseSteps"]] == ["Fail"]
    assert gate["IfSteps"][0]["Arguments"]["ModelApprovalStatus"] == "PendingManualApproval"


@pytest.mark.parametrize("body", ['{}', '{"text": ""}', '{"text": 5}'])
def test_endpoint_rejects_bad_input(body):
    with pytest.raises(ValueError):
        inference.input_fn(body, "application/json")
