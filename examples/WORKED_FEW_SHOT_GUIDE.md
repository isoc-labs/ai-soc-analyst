# Worked few-shot development pack v1.0
Status: AUTHOR_WALKTHROUGH_ONLY; not Gold or blind held-out evaluation.

[Ten worked cases](WORKED_FEW_SHOT_CASES_01.json) are wholly fictional, self-contained inputs and worked examples, using the current Facts Ledger v0.4. Each input records the finite supplied source records, exact scope, expected/accessed/unavailable alerts and missing evidence. The output contains observation and claim IDs, alternate hypotheses, per-alert and case decisions, scoped verdict/outcome/confidence, observed/potential impact explanation, role-owned recommended action with completion and escalation criteria, and KO/EN customer/analyst/executive mappings. No source screenshots, fake hashes or real tenant records. PERFORMED in these examples denotes a supplied fictional record being inspected within the exercise, never an actual search performed against a live environment.

| ID | Family | Case verdict | Scoped outcome | Key discriminator |
|---|---|---|---|---|
| SYN-FS-01 | IDS exploit indicator | INCONCLUSIVE | UNKNOWN | Signature match + historical scan do not establish independently verified attempt or execution |
| SYN-FS-02 | Approved scanner | BP | NOT_APPLICABLE | Exact identity, target, job and approved window |
| SYN-FS-03 | Successful-login mapping error | FP | NOT_APPLICABLE | Same transaction's final IdP result contradicts normalized success |
| SYN-FS-04 | Unauthorized encryption | TP | SUCCESS_CONFIRMED | Process-linked effect on three designated fictional files; explicit authorization denial |
| SYN-FS-05 | DNS anomaly | INCONCLUSIVE | UNKNOWN | Query pattern and unlinked enrichment; no established process/content/outcome |
| SYN-FS-06 | Unauthorized cloud session | TP | SUCCESS_CONFIRMED | Exact session and authorization denial; one observed list operation, not data theft |
| SYN-FS-07 | WAF unauthorized request | TP | BLOCKED_OBSERVED | Exact denied request and gateway trace, not global containment |
| SYN-FS-08 | Approved cloud inventory | BP | NOT_APPLICABLE | Job and request correlation, exact authorization |
| SYN-FS-09 | Multi-alert partial | INCONCLUSIVE | UNKNOWN | One BP, one unavailable/INCONCLUSIVE; no verdict propagation |
| SYN-FS-10 | Phishing attempt | TP | ATTEMPT_OBSERVED | Delivered deceptive message and supplied content-analysis record, no credential submission evidence |

## Runtime use
Select one or two examples by alert family and actual evidence gap, not by desired verdict. Use these only to demonstrate the investigation and reporting structure; do not supply worked examples as facts, transfer fictional identifiers/values, or copy conclusions. Use the current case's observed evidence and tools. For no matching scenario use the general playbook. Prefer the exact evidence criteria over analogy. Gold labels and worked outputs stay outside blind evaluation inputs. Customer and executive views are conservative shared claim summaries; audience-specific compression and semantic language review remain unqualified. Multiple actions and entity relationships still need broader examples.

## Actual validation
Final JSON blob 116dacf26e834db0a34bc795496b598a5762c9e6; validator blob 377f8c7ea130d0f696fedf332a7fbad058122512. Readback exact. Ran actual validator function from fetched source and pack preflight in ChatGPT JS runtime: 10/10 ledgers; 11 alerts, 28 observations, 30 claims, 21 decisions, 10 actions, 35 coverage entries, 60 views; 4 verdicts and all 5 outcome enums exercised. 14/14 negative mutations rejected (input value/clock mismatch, alert accounting, unavailable verdict, missing effect reference, executed response, fabricated evidence, incomplete coverage, view selection/parity, missing impact explanation, false review, heldout exposure and duplicate family). Source review corrected IDS outcome from attempt to unknown, historical scan clock and multi-alert entity scope before final validation. Code `node evaluation/test_worked_few_shots.mjs` committed, not yet executed in standalone Node for this pack. No external model evaluation, Office rendering or independent human approval claimed. See REPORT_QUALITY_RUBRIC.md.

## Standalone follow-up
Node v24.21.0 on the isolated dev-dratlas QA directory executed the exact Git blobs for the ten-case pack, test script and ledger validator; exit 0, 10/10 cases and 14/14 negative mutations. See evaluation/LAYOUT_REGRESSION_03.md. This resolves the earlier standalone-runtime pending item, not independent analyst or blind evaluation.
