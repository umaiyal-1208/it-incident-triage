import io
import json

import pytest

import deploy as d

ARN = "arn:aws:sagemaker:ap-south-1:123456789012:model-package/it-triage-classifier/"


class FakeSageMaker:
    """Holds just enough state to test version choice, verification and automatic restore."""

    def __init__(self, approved):
        self.approved, self.models, self.configs, self.live = approved, {}, {}, None

    def get_paginator(self, _):
        outer = self

        class P:
            def paginate(self, **kw):
                assert kw["ModelApprovalStatus"] == "Approved"
                return [{"ModelPackageSummaryList": [
                    {"ModelPackageVersion": v, "ModelPackageArn": f"{ARN}{v}"}
                    for v in outer.approved]}]
        return P()

    def create_model(self, ModelName, ExecutionRoleArn, Containers):
        self.models[ModelName] = {"Containers": Containers}

    def create_endpoint_config(self, EndpointConfigName, ProductionVariants):
        self.configs[EndpointConfigName] = {"ProductionVariants": ProductionVariants}

    def describe_endpoint(self, EndpointName):
        if not self.live:
            raise d.ClientError({"Error": {"Code": "ValidationException",
                                           "Message": "Could not find endpoint"}}, "x")
        return {"EndpointStatus": "InService", "EndpointConfigName": self.live}

    def create_endpoint(self, EndpointName, EndpointConfigName):
        self.live = EndpointConfigName
    update_endpoint = create_endpoint

    def get_waiter(self, _):
        return type("W", (), {"wait": lambda self, **kw: None})()

    def describe_endpoint_config(self, EndpointConfigName):
        return self.configs[EndpointConfigName]

    def describe_model(self, ModelName):
        return self.models[ModelName]


class Runtime:
    def __init__(self, ok=True):
        self.ok = ok

    def invoke_endpoint(self, Body, **_):
        team = d.SMOKE_TESTS[json.loads(Body)["text"]] if self.ok else "Hardware"
        return {"Body": io.BytesIO(json.dumps({"team": team, "confidence": 0.9}).encode())}


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    ticks = iter(range(1000, 2000))
    monkeypatch.setattr(d.time, "time", lambda: next(ticks))


def test_unapproved_versions_are_refused():
    with pytest.raises(SystemExit, match="REFUSED"):
        d.deploy(FakeSageMaker([]), Runtime(), "1")
    with pytest.raises(SystemExit, match="version 3 is not approved"):
        d.deploy(FakeSageMaker([1, 2]), Runtime(), "1", version=3)


def test_deploy_latest_then_roll_back():
    sm = FakeSageMaker([1, 2])
    d.deploy(sm, Runtime(), "1")
    assert sm.live.startswith("it-triage-v2")
    d.deploy(sm, Runtime(), "1", version=1)
    assert sm.live.startswith("it-triage-v1")


def test_failed_smoke_test_restores_previous_version():
    sm = FakeSageMaker([1, 2])
    d.deploy(sm, Runtime(), "1", version=1)
    before = sm.live
    with pytest.raises(SystemExit, match="DEPLOYMENT FAILED"):
        d.deploy(sm, Runtime(ok=False), "1", version=2)
    assert sm.live == before
