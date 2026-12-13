# Report method knowledge cards v0.6 — DRAFT
Source: [Pinned SOC-AgentBench preview](../../research/HF_PINNED_SOURCE_REVIEW_05.md). Source metadata and preview verified; raw bytes not admitted. No independent adjudication.

| ID | Decision rule | Counterexample / check | Application |
|---|---|---|---|
| K-035 | Treat author expected response and verdict as separate objects. Escalation must cite an incident-specific reason, target, urgency and trigger. | A gold benign backup with generic escalate-to-IR text is not a sufficient escalation rationale. A separate verified risk can still justify escalation. | Alert investigation, report QA, customer action register |
| K-036 | Require an observed relationship before treating IOC enrichment as evidence of the case. | A malicious reputation entry with no demonstrated connection to the affected session is an unlinked lead, not proof of compromise. | Alert investigation, evidence lineage |
| K-037 | Separate author/vendor confidence from analyst confidence. | A high source confidence with absent or conflicting corroboration cannot automatically justify HIGH analyst confidence. | Alert investigation, report QA |

These are provisional source-derived discriminators, not new human-adjudicated labels. See the source review for exact revision and limitations. Test against RW-18–20 before promoting; independent evaluation pending.
