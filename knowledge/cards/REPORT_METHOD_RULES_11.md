# Report method knowledge cards v1.1 — DRAFT
Source: research/SOC_AGENT_TRACES_PINNED_REVIEW_03.md. Exact pinned corpus 10,000 rows machine-audited, 12 selected traces manually compared; no independent adjudication.
| ID | Rule | Required discriminator |
|---|---|---|
| K-056 | Separate dataset metadata, hidden truth and actual agent output. | Parse final emitted verdict, outcome, action and confidence independently. A top-level label is not a model prediction; verify semantic field mapping before calculating any metric. |
| K-057 | Monitoring is a response decision, not a verdict. | A verified benign activity can have bounded monitoring conditions; uncertainty can warrant urgent escalation. Reconcile summary, verdict, urgency, owner, duration, evidence gap and escalation trigger. Do not blindly penalize abstention or reward close/escalate. |
| K-058 | Separate authentication mechanism indicators from credential acquisition and use. | Service-ticket requests, encryption choice and NTLM logons do not prove offline cracking, hash reuse or compromised accounts. Verify exact principal/session/target, authorization, contextual baselines and independently supported credential-access or subsequent misuse; scope approved protective recommendations. |
