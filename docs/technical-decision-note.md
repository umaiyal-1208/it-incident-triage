# Technical Decision Note: IT Incident Triage

**Architecture.** SageMaker Pipelines trains the classifier, AWS CodeBuild deploys it, and Bedrock provides the foundation model (FM). Both models are called from one small app, so masking and failure handling live in one place. All steps run as `ml.t3.medium` processing jobs because new AWS accounts have no training-job quota on CPU instances; the model (TF-IDF with logistic regression) trains in seconds. A serverless endpoint is used because it costs nothing while idle, at the price of a cold start.

**Registration criteria.** The test set contains only ticket scenarios not seen in training. A model is registered only if all of these hold:

| Criterion | Minimum | Why |
|---|---|---|
| Macro F1 | 0.80 | Every team counts equally, so a busy team cannot hide a weak one |
| Lowest team recall | 0.60 | No team may have most of its tickets sent elsewhere |
| Accuracy gain over majority guess | 0.40 | The model must be clearly better than no model |
| Test tickets | 100 | Fewer would make the scores unreliable |

A missing metric counts as a failure. The same `gate.py` runs locally and in the cloud. A model trained on 80% damaged labels is rejected, and the pipeline ends in a Fail step.

**Release criteria.** Passing the gate only registers a version as *PendingManualApproval*. A person reviews the metrics and approves it. The approval event starts a separate CodeBuild workflow, which runs all tests, refuses unapproved versions, deploys and verifies. The training and deployment roles are separate, neither can approve a model, and no access keys are stored. The endpoint accepts only IAM-signed requests.

**FM safety controls.** (1) Names, emails, phones, IDs, cards, IP addresses and secrets are masked before either model is called; if the check after masking still finds any, nothing is sent. (2) A Bedrock guardrail filters harmful content, prompt attacks and security-weakening advice. (3) The reply must match a strict JSON format and is rejected if it contains destructive commands, links, markup or personal data. Unsafe replies are withheld, never repaired. *Limitation:* free-text names are found only when they match the requester or follow a cue such as "my name is".

**Failure handling.** Calls have timeouts and at most three attempts. If the FM fails, the ticket keeps its predicted team and is flagged for a manual summary. If the classifier fails, or its confidence is below 0.50, the ticket goes to the manual queue. A malformed reply is retried once. Logs record reasons, never ticket text.

**Rollback.** I would run the deployment workflow with the previous approved version number. SageMaker switches the endpoint only once the new configuration is healthy. I would verify it by checking that the live endpoint's model package ARN matches the requested version, that the smoke tests pass, and that CloudWatch shows no rise in 5xx errors. I would then mark the faulty version *Rejected* so it cannot be redeployed. If verification fails during any deployment, the script restores the previous configuration automatically.
