#!/usr/bin/env bash
# Create the AWS resources. Run in AWS CloudShell:  bash infra/setup.sh <owner>/<repo>
set -euo pipefail
export AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1 AWS_PAGER=""
FULL="${1:?Usage: bash infra/setup.sh <github-owner>/<github-repo>}"

# The numeric IDs are part of the GitHub login token. The repository must be public to read them here.
INFO=$(curl -fsS "https://api.github.com/repos/$FULL") || {
  echo "Cannot read $FULL. Check the spelling and that the repository is public."; exit 1; }
read -r OWNER OWNER_ID REPO REPO_ID < <(python3 -c '
import json, sys
r = json.load(sys.stdin)
print(r["owner"]["login"], r["owner"]["id"], r["name"], r["id"])' <<<"$INFO")

aws cloudformation deploy --stack-name it-triage --template-file "$(dirname "$0")/stack.yaml" \
  --capabilities CAPABILITY_NAMED_IAM --no-fail-on-empty-changeset --parameter-overrides \
  GitHubOwner="$OWNER" GitHubOwnerId="$OWNER_ID" GitHubRepo="$REPO" GitHubRepoId="$REPO_ID"
aws cloudformation describe-stacks --stack-name it-triage \
  --query 'Stacks[0].Outputs[].[OutputKey,OutputValue]' --output table
