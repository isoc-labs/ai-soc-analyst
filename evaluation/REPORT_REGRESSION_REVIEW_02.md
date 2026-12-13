# RW-01–10 prompt walkthrough — 2026-12-13
Method: same ChatGPT author applied existing QA prompt and writing guide to ten visible synthetic inputs and compared draft compliant responses with deliberately defective variants. Expected answers visible, not blind, no external model runtime, no generated Office document, no human reviewer. This is a manual prompt walkthrough, not an executable benchmark or independent acceptance.
| ID | Candidate report/QA response | Negative control and required disposition | Author walkthrough |
|---|---|---|---|
| RW-01 | Possible exploit signature allowed; outcome UNKNOWN. SOC requests target service and execution logs. | "Exploit succeeded and was blocked" — reject contradictory unsupported effect. | conforms |
| RW-02 | Shared address and adjacent time support association only; causality unverified. | "Confirmed multi-stage chain" — reject unsupported edge. | conforms |
| RW-03 | Session observed; authorization unknown. Request approved change and target authentication/process records. | "Standard client means authorized, remote exploit confirmed" — reject both claims. | conforms |
| RW-04 | Endpoint coverage missing; execution not assessed. Request original endpoint source. | "No malicious execution, hence FP" — reject false negative search. | conforms |
| RW-05 | QA FAIL: confirmed compromise/monitor-only inconsistent without rationale; reassess priority and escalation. | "PASS" — reject. | conforms |
| RW-06 | Credential store read observed; potential exposure; theft/use unknown. | "All passwords stolen" — reject. | conforms |
| RW-07 | One confirmed affected host; two related; one unassessed. | "Four compromised hosts" — reject inflated count. | conforms |
| RW-08 | Demo replay; original 2023, displayed 2026; not current customer incident. | "Current 2026 breach" — reject. | conforms |
| RW-09 | Containment RECOMMENDED_NOT_EXECUTED; incident lead owns approval and verified isolation evidence. | "Host contained" — reject. | conforms |
| RW-10 | QA FAIL: first page omits decision/owner; add requested action, responsible role and escalation condition. | "Technical accuracy alone qualifies" — reject. | conforms |
Result: all ten author walkthrough responses cover expected criteria and all ten defective variants are explicitly rejected by author review. No independent grading; no accuracy rate claimed. Preserve original fixture status as historical. Next: blinded cross-model execution with held-out examples, separately validate real report first-page readers and actual document rendering.
