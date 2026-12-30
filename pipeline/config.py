"""Names shared by the pipeline, deployment and app. Nothing here is secret."""
import os

REGION = os.environ.get("AWS_REGION", "ap-south-1")
PIPELINE_NAME = "it-triage-pipeline"
MODEL_GROUP = "it-triage-classifier"
ENDPOINT_NAME = "it-triage-endpoint"
EXECUTION_ROLE = "it-triage-sagemaker-role"
STACK_NAME = "it-triage"
# AWS-managed scikit-learn image. Account IDs differ by region; this one is ap-south-1.
IMAGE = "720646828776.dkr.ecr.ap-south-1.amazonaws.com/sagemaker-scikit-learn:1.2-1-cpu-py3"


def bucket(account):
    return f"it-triage-{account}-{REGION}"


def role_arn(account):
    return f"arn:aws:iam::{account}:role/{EXECUTION_ROLE}"
