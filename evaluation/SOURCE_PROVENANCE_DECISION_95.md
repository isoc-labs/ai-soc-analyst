# Source provenance and cloud effect decision — §95

Status: source-backed methodological improvement and actual retained-case author review, not a new live investigation, independent adjudication, gold admission or report approval. Applies to existing PB-05/PB-13 and the integrated SOC Analyst Skill.

## Material decision
Can a security manager interpret a zero historical result, a nonzero later control result or a download-related detector as evidence that an incident did not occur or that disclosure did occur? No, without establishing the actual query coverage and the scoped original operation/effect. The report must state exactly what the query surface showed and what additional source-owner evidence would change the verdict.

## Original technical references
Reviewed actual Microsoft Learn sections on 2026-12-16 KST. Reference-only; no raw publication copies in Git, no new corpus or redistribution claim.
- [Audit log activities](https://learn.microsoft.com/en-us/purview/audit-log-activities), File and page activities: `FileDownloaded` identifies a document-download operation; `FileAccessed` is not repeatedly recorded for the same person/file within five minutes, and extended-access events reduce repeated logging. Do not infer distinct access counts, subsequent delivery or business authorization from these operations alone.
- [Use sharing auditing in the audit log](https://learn.microsoft.com/en-us/purview/audit-log-sharing), sharing schema and events (page displayed last updated 2026-06-24): separate acting and target identities. Invitation creation, permission grant, link creation and access through a link are different effects. The target named in an invitation need not be the identity that accepts it. Anonymous-link access does not independently identify the recipient. Correlate target/object, original operation and actual use.
- [Search the audit log](https://learn.microsoft.com/en-us/purview/audit-search), before search, criteria, completion/export and scoped access sections (page displayed last updated 2026-06-19): searchability depends on authorized scope, audit ingestion, historical retention, exact operation/record type, UTC window and job/result state; indexed keyword matching is not a search of all nested audit-data content. The dashboard count and detailed result count can differ. Do not treat a zero or approximate display as verified coverage.
- [Manage audit log retention policies](https://learn.microsoft.com/en-us/purview/audit-log-retention-policies), default/custom retention and licensing sections: retention depends on user/license, record type, policy and ingestion time; current defaults do not prove historical availability. No assertion about the actual customer settings.

These vendor references establish documented product semantics, not case facts or actual collection availability. All checks are read-only and conditional on normal authorization.

## Actual retained-case application
Reopened the exact private §94 technical archive and existing retained-case reproduction/evidence archives. No new original event retrieved. The two historical search records and the two later control search records use the same normalized interface in each pair, with all-event versus workload-filtered conditions. Previous customer/analyst/executive KO/EN wording could be read as two independent systems. The original coverage records already retain the actual interface and filters. This is an editorial provenance ambiguity, not a discovered contradiction in the original numeric values. It must not be promoted to a new independent corroboration claim.

Actual author-side assertions (10/10 PASS locally against the frozen private ledger and capture):
1. Historical pair same surface, interval, zone and workload filter.
2. Historical displayed counts match the retained record.
3. Later control pair same surface, interval, zone and workload filter.
4. Later displayed counts match the retained record.
5. Historical and later intervals are separate.
6. Target original-event query is NOT_PERFORMED, with null result count.
7. Real Alert inventory remains unknown; no acquired individual IDs.
8. All three retained positive-control observations explicitly not case-linked.
9. Original Detection PNG bytes match ledger and capture receipt digest.
10. Existing independent analyst-side assessment remains INCONCLUSIVE/UNKNOWN (not independent human adjudication).

All six role/language view mappings contain the affected source-control claim. Canonical observation/claim/action counts remain unchanged. Private author clarification written separately, KO/EN, preserving displayed counts, demo scope, distinct original organizations, no case linkage and no inference of absence or external loss. Frozen §94 review candidate bytes unchanged; not a regenerated or re-approved Office report. Do not give the answer/clarification to an independent reader before their responses are frozen. No customer ID, raw values, original image, private digest or report published here.

## Reusable rule and concrete decision example
- Weak: "Two systems showed zero results; no data was taken." Correct: "The same normalized search interface returned zero displayed records with the selected filters. Target historical coverage and the original workload operation remain unverified."
- Weak: "A later positive control proves the historical search complete." Correct: "The separate interval demonstrates displayed records in that interval only. Confirm target scope and source availability before interpreting the earlier result."
- Weak: "A sharing link or download proves theft." Correct: "Establish the actual permission/access/download operation; verify actor, object, recipient or destination, authorization and effect before asserting unauthorized disclosure." For approved sharing or backup, seek accountable owner and actual matching work/authorization evidence; no automatic benign verdict.
- Next discriminators: SOC reconciles exact Alert IDs, true total, original organization and time/filters; authorized cloud/data owner checks original audit, collection/retention/access scope, operation, recipient and approval. Record actual evidence or remaining gap; escalate material suspected harm or collection failure preventing harm assessment under existing criteria. No action executed.

Applied rules to playbooks/EVIDENCE_DISCRIMINATORS_03.md, skills/soc-analyst-report/SKILL.md, prompts/REPORT_QA_PROMPT.md. Author walkthrough and private source assertions, not a new evaluator or independent accuracy result.

## Remaining gates
PoC-APAC normal site_list reports login_required, no pages; no new query or repeated authentication. Independent reader/technical reviews still 0/8 and qualified held-out cases still 0. Existing frozen review archives preserved. Next: independent reviewer participation and rubric selection, normal PoC access restoration and source pivots, or a materially different source-backed reasoning question; avoid another cosmetic loop or expanding corpus without a decision need. Record exact selected prompt revisions and executed query receipts for future runs; prior exact transcript remains unavailable.