# Case investigation prompt v0.1
Read the Master Prompt. Enumerate associated alerts and source IDs, then open each alert in turn using current UI references. After navigation verify case and alert identity. If an action returns an ambiguous outcome, observe the page before retrying. Compare the case summary, per-alert descriptions, raw fields and platform verdicts. Do not use a vendor-generated summary as an independent corroborating source.
For each alert invoke the Alert Investigation Prompt. Build a relationship table (from, to, relationship, source evidence, confidence, counterevidence). Mark shared entity links as associations, not causal transitions. Maintain separate original and displayed timelines. Identify whether source records are replayed or simulated. Avoid mixing duplicate underlying events into counts. Explain which supporting telemetry was actually examined and which remains to be collected.
Return one case-level decision, all alert dispositions, impacted vs potentially exposed assets, prioritized follow-up, contradictions and evidence inventory. If the actual alert count changes during investigation, record the snapshot and reconcile. A case with three alerts can be one correlated case without being one proven attack chain.

## Research-driven requirements v0.2
Apply K-008/K-009/K-010/K-014: preserve independent incident hypotheses; separate confirmed, related, potential and unassessed entity scope. Log source/coverage and clocks. Require causal evidence beyond shared case membership, timestamp and address; report actual relations with evidence IDs.

## Partial inventory and record identity
Apply K-059/060. Validate pagination, tenant/case scope and key uniqueness before alert accounting. Observed count is a lower bound until inventory completeness is independently established. When expected total is unavailable, report that limitation and obtain complete inventory; do not fill expected_total with retrieved count or fabricate missing records. A repeated incident label is not each alert's independent verdict. Blank vendor action fields are unprovided.


## Bounded large-case investigation
Freeze authoritative case scope, snapshot and complete available alert/record inventory before partitioning. Separate a known export denominator from unknown real incident coverage. Partition by alert, keeping source-record identity and full values; if an alert spans chunks, track every chunk reference. Bind each bounded chunk to the frozen plan and digest. Receiving or parsing a chunk is not reviewing it. Record every source row as reviewed-source-assertion or explicitly unreviewed with reason; reject missing, duplicate, foreign or changed chunks/receipts. Reconcile each alert across all its chunks before issuing one final alert disposition. Investigate cross-chunk relations, alternative hypotheses and contradictions, preserving independent observations and exact references; do not infer causation from co-occurrence or copied titles. Generate one case-level assessment with explicit unresolved scope, not a majority vote over chunk verdicts. Never mark the actual case COMPLETE because an export was delivered or all source assertions were reviewed. Apply evaluation/LARGE_CASE_BATCH_VALIDATION_05.md; structural coverage is not semantic adjudication.


## Source-assertion-only development result
Keep projected publisher fields distinct from original evidence and real incident scope. Actual two-chunk development review reconciled 7 exported alerts/153 rows into canonical ledger and neutral Office reports; outcome inconclusive because original identifiers/events/effect absent. Preserve competing hypotheses, row vs unique entity counts and discriminating evidence requests. Evaluate each new case on its evidence rather than copying the verdict. See evaluation/GUIDE_OBSERVABLE_INVESTIGATION_06.md.


## Event-only comparative development source
Do not fabricate alert IDs or a platform case from a source-format log export with no alert inventory. Count source rows, unique event identities and repeated rows separately. Bind derived counts to exact source events and preserve missing target/identity and query scope. Separate recorded API result, independent state, authorization, security effect and incident disposition. For the limited lab CloudTrail adapter, compare result cohorts without assuming that a failed request proves protection or an error-free response proves compromise. Use explicit source and evidence limitations and recommend only authorized read-only follow-up. See evaluation/CLOUDTRAIL_COMPARATIVE_LEDGER_09.md.

## IOC and OSINT pivot
After Alert JSON and original Event extraction and before disposition, apply playbooks/IOC_ENRICHMENT_01.md. Distinguish observable/IOC, type, role, source, time and disclosure eligibility. Select relevant reputation, allocation, existing exposure and historical-report sources. Link actual results or skip reason, query/observation time and confidence effect to the same alert and claim; no invented count, attribution, historical state or compromise. No active scan or unauthorized automated free-web query.

## OSINT fast path
Use PB-IOC-01 bounded source selection, time/attempt limits and explicit skipped coverage. No mandatory all-provider query. Continue core report promptly.

## Report-driven collection
Use templates/REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD.md section 4. For each consequential reader question select minimum proof and refuting evidence, correct original time and stable IDs; retain coverage and unknown when source inaccessible. Investigate all associated Alerts but prioritize original Event/Asset/User/Session, identity/data/endpoint/network and actual business effect by decision value. No repeated failed or irrelevant queries, no invented source access. Keep optional OSINT bounded.


## Original Event and interruption checkpoint (28/29)
Apply the original-event reconciliation sequence in templates/KOREAN_REPORT_VISUAL_EVIDENCE_STANDARD_25.md §28. Freeze tenant/case scope and exact inventory identities; select material original-record pivots, preserve actual index/category, filters, clock field, window, returned row count, document `_id`, Alert `orig_id` or documented mapping, source-specific record number and key field comparisons. A query dispatch is not a result. A matched retrieved source record is not an independent second source. Preserve every unreviewed Alert explicitly. After a session interruption, resume by stable document identity and scope, never row ordinal alone; verify the next record and reconcile changed inventory before counting additional coverage. Persist the last verified evidence state and pending discriminating queries privately; never publish tenant data or credentials. Treat unsafe capture as a missing material screenshot, not as an excuse to invent evidence.


## Case report-source mapping (§42)
Apply C01–C11 from templates/REPORT_SOURCE_MAP_42.json and execution contract REPORT_SOURCE_ACQUISITION_42.md. C01/C02 gate scope and stable inventory before reader-prioritized pivots. Preserve independent per-Alert Overview/Details/JSON coverage, original matches, corroboration, final judgments and capture coverage. Unknown expected_total can use explicit PARTIAL_INVENTORY (§43, templates/ledger/README.md) with known IDs, actual inventory receipt, gap claim and recommended action; otherwise retain partial notes. Do not substitute observed count or infer whole-case outcome. For material claims record exact source/receipt, field/time, observations, contrary evidence, gap and action IDs. C analyst evidence is mandatory where material; no fabricated image. Compare verified prior/current claim/action state only; historical findings are not current freshness.
