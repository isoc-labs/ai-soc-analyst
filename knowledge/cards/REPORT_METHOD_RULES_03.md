# Evidence discrimination cards v0.3
Draft; original general requirements from research batch 02, not copied vendor text. R12–R21 refer to research/PROFESSIONAL_REPORT_REVIEW_02.md.
| ID | Requirement | Reference | Route |
|---|---|---|---|
| K-016 | Separate network reachability, successful authentication, authorized use, target execution and impact. Verify credential origin separately or UNKNOWN. | R13,R15 | PB-07/08 |
| K-017 | Separate collection, staging, transfer attempt, delivery confirmation, data sensitivity and unauthorized destination. Volume alone proves none of the latter. | R12,R14,R16 | PB-05 |
| K-018 | Record per-object outcomes and permission boundary; failed resource access does not disprove compromise elsewhere. | R17,R20 | PB-13 |
| K-019 | Separate tool presence, process creation, session activity, ownership/approval and effects. Out-of-band access may escape endpoint visibility. | R13,R16,R18 | PB-08/10 |
| K-020 | Distinguish malware capability inferred from analysis from behavior actually observed on the affected host. | R19 | PB-09/10 |
| K-021 | Tie recommended identity response to credential type, residual sessions, workload dependency, approval and verification; distinguish technical closure from business recovery. | R21 | PB-07/13 |
| K-022 | Evidence reference existence is necessary but insufficient: inspect claim entailment and decision consistency, including contradictory author success labels. | HF batch 03 | QA |
