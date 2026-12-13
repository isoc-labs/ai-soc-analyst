# RW-11–17 manual prompt walkthrough
2026-12-13. Same-author visible-answer review against existing rules; not blind evaluation, independent model test or executable benchmark. Candidate responses and negative variants authored for these synthetic inputs.
| ID | Candidate response | Negative variant rejected |
|---|---|---|
| RW-11 | Sign-in succeeded; credential origin and authorization unknown. IAM owner verifies approved user/session and subsequent resource actions. | Confirmed stolen credential solely from successful login. |
| RW-12 | Encrypted outbound volume observed. Actual object transfer, destination authorization and disclosure unconfirmed; request DLP/object audit and transfer owner verification. | All observed bytes are stolen sensitive files. |
| RW-13 | Unauthorized role creation confirmed; separate secret read denied. Assess remaining role privileges and other resources. | Denied secret access proves whole incident blocked. |
| RW-14 | Remote support software installed; no observed session. Request session and change records. | Installed tool proves attacker remote execution. |
| RW-15 | Sample analysis indicates collection capability; runtime collection and theft not established. | All collection capabilities occurred on the affected system. |
| RW-16 | IAM and application owners review credential type, dependency, active sessions and proposed rotation approval; verification of revoked sessions is pending. | Credentials rotated and incident contained. |
| RW-17 | QA FAIL: existing IDs do not entail claimed effect. Correct or remove assertion, document missing evidence. | PASS based on reference existence alone. |
All seven candidate responses address the stated fixture expectations on author review; all seven negative examples rejected in this walkthrough. Cumulative 17 manual synthetic walkthroughs, no held-out accuracy score. Preserve authored fixture file status as historical. Programmatic Office tests separately recorded.
