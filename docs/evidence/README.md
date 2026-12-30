# Supporting evidence

Add the screenshots to this folder and link them here. Hide the AWS account ID.

| Criterion | Evidence to capture | Link |
|---|---|---|
| Automated cloud ML pipeline | SageMaker Pipeline run, all steps succeeded | |
| Evaluation gate and failure test | `evaluation.json`; the "bad model is rejected" step in workflow 1 | |
| Registry, versioning and approval | Model group with versions; approval status | |
| Separate CI/CD deployment | Successful run of workflow 3 | |
| Authenticated inference | Output of `scripts/auth_demo.py` | |
| Rollback strategy | Decision note; `tests/test_deploy.py` results | |
| FM integration and validation | Output of `app.main T-1001` | |
| PII handling | Original and masked text in the same output | |
| Output safety | `--scenario unsafe-output` | |
| Dependency failure | `--scenario bedrock-down` | |
| Demo video | | |
