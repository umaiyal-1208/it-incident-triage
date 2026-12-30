"""The SageMaker Pipeline: Prepare -> Train -> Evaluate -> Gate -> Register or Fail."""
from config import IMAGE, MODEL_GROUP, bucket, role_arn

CODE = "/opt/ml/processing/input/code"
RUN_ID = {"Get": "Execution.PipelineExecutionId"}


def _s3(account, *parts):
    return {"Std:Join": {"On": "/", "Values": [f"s3://{bucket(account)}/runs", RUN_ID, *parts]}}


def _input(name, uri):
    return {"InputName": name, "AppManaged": False, "S3Input": {
        "S3Uri": uri, "LocalPath": f"/opt/ml/processing/input/{name}", "S3DataType": "S3Prefix",
        "S3InputMode": "File", "S3DataDistributionType": "FullyReplicated",
        "S3CompressionType": "None"}}


def _processing(account, name, script, inputs, outputs, args=(), depends_on=()):
    step = {"Name": name, "Type": "Processing", "Arguments": {
        "RoleArn": role_arn(account),
        # ml.t3.medium processing jobs are available on new accounts; training jobs are not.
        "ProcessingResources": {"ClusterConfig": {
            "InstanceCount": 1, "InstanceType": "ml.t3.medium", "VolumeSizeInGB": 5}},
        "StoppingCondition": {"MaxRuntimeInSeconds": 900},
        "AppSpecification": {
            "ImageUri": IMAGE, "ContainerEntrypoint": ["python3", f"{CODE}/{script}"],
            **({"ContainerArguments": list(args)} if args else {})},
        "ProcessingInputs": [_input("code", {"Get": "Parameters.CodeUri"}), *inputs],
        "ProcessingOutputConfig": {"Outputs": [
            {"OutputName": o, "AppManaged": False, "S3Output": {
                "S3Uri": _s3(account, o), "LocalPath": f"/opt/ml/processing/output/{o}",
                "S3UploadMode": "EndOfJob"}} for o in outputs]}}}
    if depends_on:
        step["DependsOn"] = list(depends_on)
    return step


def build(account):
    prepare = _processing(
        account, "Prepare", "prepare.py",
        [_input("data", {"Get": "Parameters.DataUri"})], ["train", "test"],
        ["--label-noise", {"Get": "Parameters.LabelNoise"}])
    train = _processing(
        account, "Train", "train.py", [_input("train", _s3(account, "train"))], ["model"],
        depends_on=["Prepare"])
    evaluate = _processing(
        account, "Evaluate", "evaluate.py",
        [_input("model", _s3(account, "model")), _input("test", _s3(account, "test"))],
        ["evaluation"], depends_on=["Train"])
    evaluate["PropertyFiles"] = [{
        "PropertyFileName": "EvaluationReport", "OutputName": "evaluation",
        "FilePath": "evaluation.json"}]

    register = {"Name": "Register", "Type": "RegisterModel", "Arguments": {
        "ModelPackageGroupName": MODEL_GROUP,
        "ModelPackageDescription": "IT ticket classifier. Passed the evaluation gate.",
        "ModelApprovalStatus": "PendingManualApproval",
        "ModelMetrics": {"ModelQuality": {"Statistics": {
            "ContentType": "application/json",
            "S3Uri": _s3(account, "evaluation", "evaluation.json")}}},
        "InferenceSpecification": {
            "Containers": [{
                "Image": IMAGE, "ModelDataUrl": _s3(account, "model", "model.tar.gz"),
                "Environment": {
                    "SAGEMAKER_PROGRAM": "inference.py",
                    "SAGEMAKER_SUBMIT_DIRECTORY": "/opt/ml/model/code",
                    "SAGEMAKER_CONTAINER_LOG_LEVEL": "20"}}],
            "SupportedContentTypes": ["application/json"],
            "SupportedResponseMIMETypes": ["application/json"],
            "SupportedRealtimeInferenceInstanceTypes": ["ml.t2.medium", "ml.m5.large"]}}}
    fail = {"Name": "RejectModel", "Type": "Fail", "Arguments": {
        "ErrorMessage": "The model failed the evaluation gate and was not registered. "
                        "See evaluation.json for the failed criteria."}}
    gate = {"Name": "EvaluationGate", "Type": "Condition", "DependsOn": ["Evaluate"], "Arguments": {
        "Conditions": [{
            "Type": "GreaterThanOrEqualTo",
            "LeftValue": {"Std:JsonGet": {
                "PropertyFile": {"Get": "Steps.Evaluate.PropertyFiles.EvaluationReport"},
                "Path": "gate.passed"}},
            "RightValue": 1}],
        "IfSteps": [register], "ElseSteps": [fail]}}

    return {
        "Version": "2020-12-01", "Metadata": {},
        "Parameters": [
            {"Name": "CodeUri", "Type": "String"},
            {"Name": "DataUri", "Type": "String"},
            {"Name": "LabelNoise", "Type": "String", "DefaultValue": "0.0"}],
        "Steps": [prepare, train, evaluate, gate]}
