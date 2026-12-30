"""Upload code and data, create or update the SageMaker Pipeline, run it and wait."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from config import MODEL_GROUP, PIPELINE_NAME, REGION, bucket, role_arn
from definition import build

ROOT = Path(__file__).resolve().parents[1]


def main(label_noise):
    account = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
    sm, s3 = boto3.client("sagemaker", region_name=REGION), boto3.client("s3", region_name=REGION)

    # Each run gets its own copy of the code and data, so every version can be reproduced.
    prefix = f"source/{os.environ.get('GITHUB_SHA', 'manual')[:12]}-{int(time.time())}"
    for path in sorted((ROOT / "ml").glob("*.py")):
        s3.upload_file(str(path), bucket(account), f"{prefix}/ml/{path.name}")
    s3.upload_file(str(ROOT / "data/tickets.csv"), bucket(account), f"{prefix}/data/tickets.csv")

    try:
        sm.describe_model_package_group(ModelPackageGroupName=MODEL_GROUP)
    except ClientError as e:
        if e.response["Error"]["Code"] != "ValidationException":
            raise
        sm.create_model_package_group(
            ModelPackageGroupName=MODEL_GROUP, ModelPackageGroupDescription="IT ticket classifier")

    pipeline = dict(PipelineName=PIPELINE_NAME, PipelineDefinition=json.dumps(build(account)),
                    RoleArn=role_arn(account))
    try:
        sm.describe_pipeline(PipelineName=PIPELINE_NAME)
        sm.update_pipeline(**pipeline)
    except sm.exceptions.ResourceNotFound:
        sm.create_pipeline(**pipeline)

    source = f"s3://{bucket(account)}/{prefix}"
    arn = sm.start_pipeline_execution(PipelineName=PIPELINE_NAME, PipelineParameters=[
        {"Name": "CodeUri", "Value": f"{source}/ml/"},
        {"Name": "DataUri", "Value": f"{source}/data/"},
        {"Name": "LabelNoise", "Value": str(label_noise)},
    ])["PipelineExecutionArn"]
    print(f"Started execution {arn.split('/')[-1]}", flush=True)

    while True:
        time.sleep(20)
        run = sm.describe_pipeline_execution(PipelineExecutionArn=arn)
        steps = sm.list_pipeline_execution_steps(
            PipelineExecutionArn=arn, SortOrder="Ascending")["PipelineExecutionSteps"]
        print(run["PipelineExecutionStatus"],
              {s["StepName"]: s["StepStatus"] for s in steps}, flush=True)
        if run["PipelineExecutionStatus"] not in ("Executing", "Stopping"):
            break
    for s in steps:
        if s.get("FailureReason"):
            print(f"{s['StepName']}: {s['FailureReason']}")
        if s["StepName"].startswith("Register") and s["StepStatus"] == "Succeeded":
            package = s["Metadata"]["RegisterModel"]["Arn"].split("/")[-1]
            print(f"Registered model version {package}, waiting for manual approval")
    sys.exit(0 if run["PipelineExecutionStatus"] == "Succeeded" else 1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--label-noise", type=float, default=0.0)
    main(p.parse_args().label_noise)
