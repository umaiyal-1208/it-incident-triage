# Supporting evidence

All results come from the live AWS account (ap-south-1). The AWS account ID is hidden.
All ticket data is fabricated.

| Criterion | What the evidence shows | Link |
|---|---|---|
| Automated cloud ML pipeline | Every step of the SageMaker Pipeline succeeded | [pipeline](01-pipeline-succeeded.png) |
| Evaluation gate and failure test | A good model passes; a model trained on damaged labels is rejected | [gate results](06-tests-and-gate-failure.png) |
| Registry, versioning and approval | Version 1 pending, deployment refused, then approved | [pending](02-registered-pending-approval.png), [refused](03-unapproved-deployment-refused.png), [approved](04-approved.png) |
| Separate CI/CD deployment | CodeBuild ran the tests, then deployed and verified version 1. The approval event starts it automatically | [deployment](05-deployment-workflow.png), [tests](06-tests-and-gate-failure.png), [started by approval](12-approval-triggers-deployment.png) |
| Authenticated inference | Unsigned request refused (403), signed request accepted (200) | [403 and 200](07-authenticated-inference.png) |
| Rollback strategy | Explained in the decision note; rollback logic covered by tests, not run live | [note](../technical-decision-note.md), [tests](../../tests/test_deploy.py) |
| FM integration and output validation | A validated handover note from Amazon Nova Micro | [result](08-fm-success-and-pii-masking.png) |
| Sensitive data and PII handling | Original and masked ticket in the same output | [result](08-fm-success-and-pii-masking.png) |
| Output safety and guardrails | A simulated dangerous reply is withheld; the live guardrail blocks a real prompt attack | [withheld](09-unsafe-output-withheld.png), [guardrail](10-guardrail-blocks-attack.png) |
| Safe dependency failure | Bedrock unreachable: the ticket is still routed and flagged for a person | [result](11-bedrock-unavailable.png) |
| Demo video | | |
