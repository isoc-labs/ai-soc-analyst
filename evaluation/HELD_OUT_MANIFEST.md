# Held-out evaluation admission and separation v0.1
Status: structural preflight tested; no independently adjudicated held-out cases admitted yet.

1. Pin source revision and terms, acquire permitted original bytes privately, record digest and parse. Never publish private incident data or restricted originals.
2. Assign source_family (upstream lineage), scenario_group (common generating template or incident), and leakage_group (global cross-source duplicate/near-duplicate grouping) before choosing development/heldout. Treat unknown lineage or unadmitted source as quarantine. Review actual text and metadata for near duplicates; exact hashes alone are insufficient.
3. Separate observable payload (only approved alert/log/asset/user/enrichment/coverage/source metadata) and evaluator payload (gold, verdict rationale, expected response, human adjudication). Freeze both independently and restrict agent access to observable bytes. Do not embed gold in allowed nested fields or source metadata.
4. Store metadata entries with id, source_id, source_family, source_revision, scenario_group, leakage_group, split (development/heldout/quarantine), data_kind, adjudication (AUTHOR_ONLY/HUMAN_INDEPENDENT/UNREVIEWED), admission (ADMITTED/PENDING), group_status (VERIFIED/UNKNOWN), observable_sha256, evaluator_sha256, observable_fields. Verify actual bytes and group assignments separately. Manifest is not itself proof of rights, digest authenticity, near-duplicate detection or blind evaluation. In production, reviewer identities and approval records must be independently confirmed.
5. Run validateSplitManifest on manifest before each evaluation. Use only group-disjoint qualified records for final human-reviewed metrics; author-only heldout candidates may be used for explicitly labeled preliminary metrics. Do not count quarantine. Compare baseline and revised prompt on the same frozen observable evidence. Capture abstention and coverage separately from TP/BP/FP accuracy. Collect independent verdicts and resolve disagreements; apply REPORT_QUALITY_RUBRIC.md. Never present synthetic programmatic checks as analyst performance.

## Execution — 2026-12-13
Functions validate_split_manifest.mjs and test_split_manifest.mjs executed using exact function definitions in ChatGPT JS runtime; 2 positive, 14 negative, 16/16 expected outcomes. Saved exact code and read back. Negative checks: same family/scenario across splits, global group overlap, exact digest overlap including cross-payload, gold or expected response field exposure, missing admission/group verification/revision/digest, duplicate ID, identical observable/evaluator digest, invalid split/adjudication. Positive checks include author-only heldout not counted as qualified and quarantined pending sample. Standalone Node command `node evaluation/test_split_manifest.mjs` available but not yet executed here. No independent adjudication or actual heldout corpus claimed. Test digest values are fictional placeholders, not source file hashes.

## SIABench label leakage review
Apply K-045: expected answers, original TP/FP directory names, label-bearing filenames and metadata must not reach the analyst. Use neutral opaque IDs and inspect actual sanitized payload including nested text. The three inspected source scenarios are development-only; no PCAP or blind evaluation obtained.

## Standalone Node verification — 2026-12-13
Reconstructed exact committed files locally; git hash-object matches validator 4c3ef5554af0bd600ef9e8b0c165c52f036d0ecb and test 6234c326e4683cffcc412f9e50d969faa9c15e6b. Node v22.16.0 executed test_split_manifest.mjs, exit 0, 16/16 expected outcomes (2 positive/14 negative). Standalone test no longer pending. No real admitted heldout corpus, no independently adjudicated examples. ROOK/WitFoo share upstream lineage and sampled fixed confidence/label probability vectors; preserve provenance, do not use these as independent gold.

## Pinned Bench full-corpus audit
Three original Parquet splits verified at 4f4233dcfa28ba68ae67bc992951dca5bf742453, 120 rows parsed and inspected for development. All 18 validation and 18 test rows share train scenario name-families (terminal _vN heuristic); all 120 use generic seven-log pattern. No independent adjudication. Do not admit any of these rows to blind heldout, and do not treat split overlap as a measured model accuracy defect. Raw provenance verified for this dataset only. See research/SOC_AGENT_BENCH_PINNED_REVIEW_02.md.

## Pinned Traces and GUIDE follow-up
Traces revision d69237c8890dea0f34400a33af488bc5ac108e83: original 3 files hash-verified against publisher LFS; 10,000 rows parsed, 32 archetypes. 487/487 validation and 528/528 test rows share train archetypes; all inspected for development at aggregate level. Top-level verdict is author metadata (matches hidden label throughout), not final prediction. Use actual final assistant JSON; 8,498/10,000 agreement with author labels, not independent accuracy. No Traces row qualifies for blind project gold. GUIDE v2 ranking CSV verified 9,980 pairs/499 complete selected top-20 lists; no full eligible incident queues or evidence obtained, so no ranking-performance metric or heldout admission. Preserve actual rank scope and avoid label leakage. See research/SOC_AGENT_TRACES_PINNED_REVIEW_03.md and GUIDE_V2_RANKINGS_AUDIT_01.json.

## Bounded GUIDE source candidate build
60 organization-distinct development/quarantine candidates (30 multi-alert, 30 single-alert within retrieved prefix) created from versioned first 4 MiB of GUIDE_Test.csv. Selection did not use gold/rank. Actual observable/evaluator payload hashes and source reconstruction verified 60/60. Exact Python three unittest methods pass (10 observable negative subcases and altered-source negative); existing exact Node manifest preflight reports quarantine=60, heldout=0, qualified=0; unqualified promotion rejected. Observable allowlist excludes explicit labels/ranks/action/verdict and uses opaque case/alert aliases. Same-server file separation is not independent reviewer access enforcement. All expected alert totals unknown, original events not independently verified, no human adjudication or cross-source group qualification. Do not promote or calculate accuracy. See research/GUIDE_V2_PREFIX_REVIEW_02.md and research/tools/build_guide_candidates.py. All source and evaluator payload bytes private.


## SecOps ES benchmark source — evaluation-only quarantine
Pinned case-stage telemetry acquired and verified; see research/SECOPS_ES_BENCHMARK_QUALIFICATION_01.md. One campaign family, one parsed stage; 57,176 documents, 17 dataset values; 11 question objects are not cases. No answer key acquired, no independent adjudication, no held-out admission. Do not use benchmark content in development prompts, few-shots or RAG; quarantine until separation, lineage and reviewer validation. GUIDE candidates and qualified count unchanged.

## Consolidated source qualification follow-up
Existing GUIDE 60 candidates remain quarantined. Targeted 16 MiB versioned source extension found 457 previously unseen alert IDs across 28 candidates (218 to 675 visible IDs); no full source inventory or independent original evidence, do not promote. See research/GUIDE_CANDIDATE_SCOPE_EXTENSION_01.json and GUIDE_V2_PREFIX_REVIEW_02.md. SecOps ES source audit now covers all five released stages, 239,468 rows, 10/10 telemetry/manifest publisher hashes, 5/5 combined host/network counts. Exact released line overlap 30,721 across two exports; entire linked chain one quarantined evaluation-only group. Keep answer/ground truth, task leakage, attack scripts and source content out of training and prompts; no model accuracy claims. Even all-source file integrity and exact export inventories do not prove live collection completeness or independent labels. Both source families remain unqualified; admitted independent heldout cases = 0. See research/SECOPS_ES_BENCHMARK_QUALIFICATION_01.md. Preserve existing 60 candidate payloads as historical quarantine receipts.


## GUIDE complete published export inventory (continuation 03)
All bytes of version 2 GUIDE_Test.csv were retrieved and verified by contiguous range receipts, local digest and separate bounded stream reconciliation. Existing 60 groups have 9,011 distinct scoped alert identities in the export (47,686 rows); 38 groups gained IDs vs the original 4 MiB sample. Export scope is not a verified real investigation denominator. Earlier quarantined payloads remain partial and unchanged. Rebuild restricted evaluation candidates before considering admission, verify label isolation, source evidence, family disjointness and independent human judgement. Qualified heldout remains 0. No original telemetry or ground truth inferred from full file coverage.


## GUIDE full-export candidate rebuild 04
Private v2 rebuilt and verified 60 observable/evaluator pairs (47,686 exported rows, 9,011 alerts), preserving prior v1 and aliases. Full published-export coverage is separate from unknown real incident denominator. Explicit label-field/token separation verified, not independent reviewer access or absence of statistical leakage. All quarantined, 0 admitted/qualified; publisher grades not independently adjudicated. Maximum payload 3,834,153 bytes/10,147 records; require bounded case coverage receipts before analysis. No raw data or evaluator payloads in Git.


## Bounded candidate delivery 05
60 frozen GUIDE v2 observables mechanically reconciled across 413 chunks, 47,686 records/9,011 scoped alert identities. Transport receipts are NOT_PERFORMED for analysis. Synthetic author-review receipt tests do not demonstrate human or model review. All candidates remain quarantined, qualified heldout 0; no evaluator data used in delivery. See LARGE_CASE_BATCH_VALIDATION_05.md.


## Observable-only development investigation 06
One GUIDE candidate actually reviewed by implementing ChatGPT author, 153 exported rows/7 alerts across two chunks; no evaluator read during this execution but no independently enforced isolation. Reviewed candidate remains development-only; not blind gold. All 60 quarantined, qualified heldout 0. No human adjudication or accuracy claim. See evaluation/GUIDE_OBSERVABLE_INVESTIGATION_06.md.


## Diverse observable-only development review 07
Four additional author-investigated GUIDE candidates (11 alerts/869 rows); cumulative five candidates reviewed, 18 alerts/1,022 rows. No evaluator read in this execution, no enforced independent isolation, original telemetry, human adjudication or measured accuracy. All 60 remain quarantined, five reviewed development-only and not eligible for blind evaluation by the same author. Qualified heldout 0. See GUIDE_DIVERSE_INVESTIGATIONS_07.md.

## Original telemetry contrast 08
Two pinned Splunk attack-range CloudTrail exports verified against Git LFS hashes. Development-only because expected source path labels exposed; 135 unique events across 143 rows, no independent resource-state or incident adjudication. Zero key overlap is not family independence. TII archive contains zero PCAP; CIC warning not accepted as evidence. No new heldout admissions, qualified 0. See research/ORIGINAL_TELEMETRY_QUALIFICATION_08.md.

## CloudTrail comparative ledger 09
Actual two lab event cohorts reviewed in comparative development ledger, 143 source rows/135 unique events; no supplied alert inventory, no independently authenticated original state or authorization, three inconclusive decisions. Exposed source group labels remain development-only, not gold. Six neutral reports checked structurally; independent adjudication and visual acceptance pending. Qualified heldout 0. See CLOUDTRAIL_COMPARATIVE_LEDGER_09.md.


## Paired evaluation arithmetic 48
After actual admission and independent adjudication, use WP9_PAIRED_METRICS_48.md and paired_verdict_metrics.mjs for frozen same-cohort Case comparisons. Do not drop abstentions/failed runs or mix case and alert grain. No independent performance measurement or new admission occurred; qualified heldout remains 0.
