#!/usr/bin/env bash
# Delete everything this project created. Capture your evidence first!
set -uo pipefail
export AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1 AWS_PAGER=""
read -r -p "Delete ALL it-triage resources? Type yes: " ok; [ "$ok" = yes ] || exit 1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

aws sagemaker delete-endpoint --endpoint-name it-triage-endpoint
for n in $(aws sagemaker list-endpoint-configs --name-contains it-triage- --query 'EndpointConfigs[].EndpointConfigName' --output text); do
  aws sagemaker delete-endpoint-config --endpoint-config-name "$n"; done
for n in $(aws sagemaker list-models --name-contains it-triage- --query 'Models[].ModelName' --output text); do
  aws sagemaker delete-model --model-name "$n"; done
for a in $(aws sagemaker list-model-packages --model-package-group-name it-triage-classifier --query 'ModelPackageSummaryList[].ModelPackageArn' --output text); do
  aws sagemaker delete-model-package --model-package-name "$a"; done
aws sagemaker delete-model-package-group --model-package-group-name it-triage-classifier
aws sagemaker delete-pipeline --pipeline-name it-triage-pipeline
aws logs delete-log-group --log-group-name /aws/sagemaker/Endpoints/it-triage-endpoint
aws logs delete-log-group --log-group-name /aws/sagemaker/ProcessingJobs
aws logs delete-log-group --log-group-name /aws/codebuild/it-triage-deploy
aws s3 rm "s3://it-triage-$ACCOUNT-ap-south-1" --recursive --only-show-errors
aws cloudformation delete-stack --stack-name it-triage
aws cloudformation wait stack-delete-complete --stack-name it-triage && echo "All resources deleted"
