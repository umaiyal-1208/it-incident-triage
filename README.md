# IT Incident Triage on AWS

An IT service desk receives free-text tickets. This prototype:

1. **predicts the resolver team** with a custom ML classifier on Amazon SageMaker, and
2. **writes a summary and handover note** with a managed foundation model (Amazon Nova Micro on Bedrock).

If either part fails, the ticket is still handled: it goes to a person with a clear reason.
All tickets, names and contact details in this repository are **fabricated**.

## Architecture

```mermaid
flowchart TB
  subgraph W1["Training workflow (SageMaker Pipeline)"]
    A[tickets.csv] --> B[Prepare<br/>mask PII, split] --> C[Train] --> D[Evaluate]
    D --> E{Evaluation gate}
    E -- fail --> F[Pipeline fails<br/>nothing registered]
    E -- pass --> G[(Model Registry<br/>PendingManualApproval)]
  end
  G --> H[/Human approves/]
  subgraph W2["Deployment workflow (CodeBuild, separate role)"]
    H -- approval event --> U[Run all tests] --> I[Deploy approved version] --> J[Verify version<br/>and smoke tests]
  end
  J --> K[SageMaker serverless endpoint<br/>IAM-authenticated]
  subgraph APP["Triage app"]
    T[Ticket] --> M[Mask PII<br/>stop if incomplete]
    M --> P[Bedrock guardrail<br/>+ Nova Micro] --> V[Validate output<br/>and safety rules]
    V -- safe --> R[Team + handover note]
    V -- unsafe or invalid --> S[Withhold, flag for a person]
  end
  M --> K --> R
  K -. unavailable .-> S
  P -. unavailable .-> S
```

## Repository map

| Path | Purpose |
|---|---|
| `data/` | Synthetic dataset and demo tickets |
| `ml/` | Pipeline step scripts, evaluation gate (`gate.py`), PII masking, inference handler |
| `pipeline/` | SageMaker Pipeline definition, run script, deployment script |
| `app/` | Triage workflow, Bedrock client, output validation |
| `infra/` | CloudFormation stack, setup and cleanup scripts |
| `ci/` | Deployment workflow for AWS CodeBuild |
| `.github/workflows/` | The same tests, training and deployment as GitHub Actions workflows |
| `docs/` | [Technical decision note](docs/technical-decision-note.md) and [evidence](docs/evidence/README.md) |

## Run locally (no AWS account needed)

Requires Python 3.9, the version used by the SageMaker image.

```bash
pip install -r requirements-dev.txt
python -m pytest -v
python scripts/local_pipeline.py                     # good model: gate passes
python scripts/local_pipeline.py --label-noise 0.8   # bad model: gate rejects it
```

## Run in AWS (region ap-south-1)

1. In AWS CloudShell, clone this repository and create the resources:
   ```bash
   bash infra/setup.sh <github-owner>/<github-repo>
   ```
2. Train, evaluate and register a model:
   ```bash
   pip install -r requirements.txt
   python3 pipeline/run_pipeline.py
   ```
3. Review the metrics, then approve the version:
   ```bash
   ARN=$(aws sagemaker list-model-packages --region ap-south-1 --model-package-group-name it-triage-classifier --sort-by CreationTime --sort-order Descending --query 'ModelPackageSummaryList[0].ModelPackageArn' --output text)
   aws sagemaker update-model-package --region ap-south-1 --model-package-arn "$ARN" --model-approval-status Approved --approval-description "Metrics reviewed"
   ```
4. The approval starts the CodeBuild project `it-triage-deploy`. It runs the tests, deploys the
   version and verifies it. To start it by hand:
   ```bash
   aws codebuild start-build --region ap-south-1 --project-name it-triage-deploy
   ```
5. Optional: the workflows in `.github/workflows/` do the same from GitHub Actions. They need the
   repository secret `AWS_ACCOUNT_ID`. No AWS keys are stored: GitHub obtains short-lived
   credentials through OIDC.
6. Try it from CloudShell:
   ```bash
   python3 scripts/auth_demo.py
   python3 -m app.main T-1001
   python3 -m app.main T-1001 --scenario bedrock-down
   python3 -m app.main T-1001 --scenario unsafe-output
   ```
7. After saving the evidence, delete everything:
   ```bash
   bash infra/cleanup.sh
   ```

## Rollback

Run the deployment workflow with an older approved version number:

```bash
aws codebuild start-build --region ap-south-1 --project-name it-triage-deploy --environment-variables-override name=VERSION,value=1
```

It redeploys that version, checks that the live endpoint uses it, and runs the smoke tests.
See the decision note for details.

## Reused code and contributions

- No workshop code was reused.
- Third-party components: scikit-learn, pandas, boto3, the AWS-managed SageMaker scikit-learn image,
  and the GitHub actions `checkout`, `setup-python` and `configure-aws-credentials`.
- AI assistance: the code and first drafts of the documents were produced with Claude Code.
- My own contributions: I chose AWS and the IT incident triage use case. I created the AWS account
  and the GitHub repository, checked the account limits and the regions, and set up the resources.
  I ran the SageMaker pipeline. When the register step failed because of a missing permission,
  I traced the error in AWS, applied the corrected setup and ran the step again. I reviewed the evaluation scores and
  approved model version 1. I also ran all the live tests (authentication, PII masking, unsafe
  output, guardrail and Bedrock failure) and collected the evidence.
