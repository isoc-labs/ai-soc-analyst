# Report method knowledge cards v0.7 — DRAFT
Source: [targeted Traces comparison](../../research/HF_TRACE_REVIEW_06.md). Viewer row samples inspected; pinned raw source not admitted. No independent adjudication.

| ID | Rule | Required discriminator / counterexample | Application |
|---|---|---|---|
| K-038 | Do not turn one approved deployment or scanner event into a broad detector exclusion. | Exact job/package or scanner identity, allowed targets, time, approval, observed effect; a known management parent or scanner address can be abused outside approved scope. Any tuning is recommended, reviewed, bounded and regression-tested, not executed. | Benign investigation, response QA |
| K-039 | Separate access to credential storage/key material from confirmed extraction, scope and subsequent use. | Selected file/key access does not prove every stored secret was extracted or used. State potential exposure, request appropriate scoped protective review, and seek secret-specific corroboration. | Identity, malware, customer impact |
| K-040 | Require claim-specific discriminators for scheduled tasks and other persistence mechanisms. | Task creation alone proves neither payload identity, signing status, unauthorized timing, execution nor persistence effectiveness. Verify task definition, target binary and execution telemetry. | Process/persistence, evidence QA |
| K-041 | Align narrative, verdict and action; preserve justified abstention rather than copying hidden ground truth. | An inconclusive report needs a concrete evidence gap, next query, priority/owner and escalation criterion. A monitor verdict must explain why escalation is or is not warranted. | All investigation, triage and reporting |
| K-042 | Partition evaluation by scenario lineage/archetype and derived-source family, not just row IDs or host strings. | Two synthetic deployment rows can repeat the same narrative with changed identities. ROOK derives from WitFoo; do not claim independent corroboration or group-disjoint evaluation across descendants without proof. | Source admission, held-out design |

RW-21–25 are authored regression cases, not independent evaluations. Apply with the existing K-034–037 rules. Never automatically change a detection rule, block or isolate in this project.
