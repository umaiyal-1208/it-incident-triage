# Technical Decision Note: IT Incident Triage

**What I built.** An IT service desk gets many tickets written in free text. My prototype does two things with each ticket. A machine learning model predicts which team should handle it, and a foundation model (Amazon Nova Micro on Bedrock) writes a short summary and handover note.

**Main decisions.** I used SageMaker Pipelines for training, CodeBuild for deployment and Bedrock for the foundation model. My new AWS account had no quota for normal CPU training jobs, so all the steps run as small `ml.t3.medium` processing jobs. This is enough because the model (TF-IDF with logistic regression) is small. I used a serverless endpoint because it costs nothing when nobody is using it. The downside is that the first request is slower.

**When a model can be registered.** I test the model only on ticket scenarios it did not see in training. It must pass all four checks:

| Check | Minimum | Why I chose it |
|---|---|---|
| Macro F1 | 0.80 | Every team counts the same, even the small ones |
| Lowest team recall | 0.60 | No team should lose most of its tickets |
| Gain over guessing | 0.40 | The model must be clearly better than having no model |
| Test tickets | 100 | With fewer tickets the scores are not reliable |

My model got a macro F1 of 0.92 and passed. To test the gate, I trained a model on data with 80% wrong labels. It got 0.19 and was rejected.

**When a model can be released.** Passing the gate is not enough. The model waits as *PendingManualApproval* until a person checks the scores and approves it. The approval starts a separate CodeBuild workflow, which runs the tests, deploys the model and checks it. A version that is not approved is refused. The endpoint only accepts requests signed with AWS credentials.

**Keeping the foundation model safe.** Before a ticket goes to any model, names, emails, phone numbers, passwords and similar data are masked. If the masking is not complete, nothing is sent. A Bedrock guardrail blocks harmful content and prompt attacks. The app then checks the reply. It must have the correct JSON format and must not contain dangerous commands, links or personal data. An unsafe reply is never shown. One weak point is that a name is only found if it belongs to the requester or comes after words like "my name is".

**When something fails.** If Bedrock is down, the ticket still goes to the predicted team, and a person is asked to write the summary. If the classifier is down or its confidence is below 0.50, the ticket goes to a manual queue. Each call has a time limit and at most three attempts.

**Rollback.** If a new version causes problems, I would run the deployment workflow again with the older approved version number. To check it, I would confirm that the endpoint is using the older version, that the smoke tests pass, and that CloudWatch shows no increase in errors. Then I would mark the bad version as *Rejected* so that it cannot be deployed again. I did not do a live rollback, but the logic is covered by tests.
