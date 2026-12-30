"""Deploy an APPROVED model version to the serverless endpoint, then verify it.

python pipeline/deploy.py               newest approved version
python pipeline/deploy.py --version 1   a specific approved version (this is also the rollback)
"""
import argparse
import json
import sys
import time

import boto3
from botocore.exceptions import ClientError

from config import ENDPOINT_NAME, MODEL_GROUP, REGION, role_arn

SMOKE_TESTS = {
    "VPN connection drops and the network is very slow": "Network",
    "SQL query on the orders table is blocked and the database backup failed": "Database",
    "Password expired and the account is locked": "Access Management",
}


def choose_package(sm, version=None):
    """Return the ARN of an approved version. Anything not approved is refused."""
    approved = []
    for page in sm.get_paginator("list_model_packages").paginate(
            ModelPackageGroupName=MODEL_GROUP, ModelApprovalStatus="Approved"):
        approved += page["ModelPackageSummaryList"]
    by_version = {p["ModelPackageVersion"]: p["ModelPackageArn"] for p in approved}
    if not by_version:
        raise SystemExit("REFUSED: no approved model version exists. Approve one first.")
    version = version or max(by_version)
    if version not in by_version:
        raise SystemExit(f"REFUSED: version {version} is not approved. Approved: {sorted(by_version)}")
    return version, by_version[version]


def current_endpoint(sm):
    try:
        return sm.describe_endpoint(EndpointName=ENDPOINT_NAME)
    except ClientError as e:
        if "Could not find" in str(e):
            return None
        raise


def switch(sm, config_name):
    """Point the endpoint at a config and wait. SageMaker keeps the old one if an update fails."""
    current = current_endpoint(sm)
    if current and current["EndpointStatus"] == "Failed":
        sm.delete_endpoint(EndpointName=ENDPOINT_NAME)
        sm.get_waiter("endpoint_deleted").wait(EndpointName=ENDPOINT_NAME)
        current = None
    action = sm.update_endpoint if current else sm.create_endpoint
    action(EndpointName=ENDPOINT_NAME, EndpointConfigName=config_name)
    sm.get_waiter("endpoint_in_service").wait(EndpointName=ENDPOINT_NAME)


def verify(sm, runtime, package_arn):
    """Check that the live endpoint serves exactly this version and answers correctly."""
    config = current_endpoint(sm)["EndpointConfigName"]
    model = sm.describe_endpoint_config(
        EndpointConfigName=config)["ProductionVariants"][0]["ModelName"]
    detail = sm.describe_model(ModelName=model)
    container = detail.get("PrimaryContainer") or detail["Containers"][0]
    if container.get("ModelPackageName") != package_arn:
        raise RuntimeError(f"Endpoint serves {container.get('ModelPackageName')}, not {package_arn}")
    print("Verified: the live endpoint uses", "/".join(package_arn.split("/")[-2:]))
    for text, expected in SMOKE_TESTS.items():
        response = runtime.invoke_endpoint(
            EndpointName=ENDPOINT_NAME, ContentType="application/json",
            Body=json.dumps({"text": text}))
        result = json.loads(response["Body"].read())
        print(f"Smoke test: expected={expected} got={result['team']} ({result['confidence']})")
        if result["team"] != expected:
            raise RuntimeError("Smoke test failed")


def deploy(sm, runtime, account, version=None):
    version, package_arn = choose_package(sm, version)
    current = current_endpoint(sm)
    previous = (current["EndpointConfigName"]
                if current and current["EndpointStatus"] == "InService" else None)

    name = f"it-triage-v{version}-{int(time.time())}"
    print(f"Deploying approved version {version} as {name}", flush=True)
    sm.create_model(ModelName=name, ExecutionRoleArn=role_arn(account),
                    Containers=[{"ModelPackageName": package_arn}])
    sm.create_endpoint_config(EndpointConfigName=name, ProductionVariants=[{
        "VariantName": "AllTraffic", "ModelName": name,
        "ServerlessConfig": {"MemorySizeInMB": 2048, "MaxConcurrency": 5}}])
    try:
        switch(sm, name)
        verify(sm, runtime, package_arn)
    except Exception as error:
        live = current_endpoint(sm)
        if previous and live and live["EndpointConfigName"] != previous:
            print(f"Verification failed, restoring {previous}", flush=True)
            switch(sm, previous)
        raise SystemExit(f"DEPLOYMENT FAILED: {error}")
    print(f"DEPLOYED version {version}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", type=int)
    a = p.parse_args()
    deploy(boto3.client("sagemaker", region_name=REGION),
           boto3.client("sagemaker-runtime", region_name=REGION),
           boto3.client("sts", region_name=REGION).get_caller_identity()["Account"], a.version)
    sys.exit(0)
