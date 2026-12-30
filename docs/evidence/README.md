# Supporting evidence

Add the screenshots to this folder and link them here. Hide the AWS account ID.

| Criterion | Evidence to capture | Link |
|---|---|---|
| Automated cloud ML pipeline | SageMaker Pipeline run, all steps succeeded | |
| Evaluation gate and failure test | `evaluation.json`; "Gate check 2" in the CodeBuild log | [gate results](06-tests-and-gate-failure.png) |
| Registry, versioning and approval | Model group with versions; approval status; unapproved deployment refused | [pending](02-registered-pending-approval.png), [refused](03-unapproved-deployment-refused.png), [approved](04-approved.png) |
| Separate CI/CD deployment | Successful CodeBuild run of `it-triage-deploy` | [deployment](05-deployment-workflow.png), [tests](06-tests-and-gate-failure.png) |
| Authenticated inference | Output of `scripts/auth_demo.py` | [403 and 200](07-authenticated-inference.png) |
| Rollback strategy | Decision note; `tests/test_deploy.py` results | |
| FM integration and validation | Output of `app.main T-1001` | |
| PII handling | Original and masked text in the same output | |
| Output safety | `--scenario unsafe-output` | |
| Dependency failure | `--scenario bedrock-down` | |
| Demo video | | |
