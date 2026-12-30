# Supporting evidence

Add the screenshots to this folder and link them here. Hide the AWS account ID.

| Criterion | Evidence to capture | Link |
|---|---|---|
| Automated cloud ML pipeline | SageMaker Pipeline run, all steps succeeded | |
| Evaluation gate and failure test | `evaluation.json`; "Gate check 2" in the CodeBuild log | |
| Registry, versioning and approval | Model group with versions; approval status; unapproved deployment refused | |
| Separate CI/CD deployment | Successful CodeBuild run of `it-triage-deploy` | |
| Authenticated inference | Output of `scripts/auth_demo.py` | |
| Rollback strategy | Decision note; `tests/test_deploy.py` results | |
| FM integration and validation | Output of `app.main T-1001` | |
| PII handling | Original and masked text in the same output | |
| Output safety | `--scenario unsafe-output` | |
| Dependency failure | `--scenario bedrock-down` | |
| Demo video | | |
