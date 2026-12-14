# Three-audience report reader tasks and review protocol — 21
2026-12-14 KST. Draft operationalization of existing report-first role standard and 85/100 quality rubric, not a new style or automatic acceptance. See research/REPORT_EVIDENCE_AND_READER_QUALITY_BENCHMARK_21.md; FIRST Metrics v1.0 §§6.5a, 6.5.3–6.5.5 supplies survey concepts, not our project scoring thresholds.

## Controlled comparison procedure
1. Freeze the exact private Facts Ledger, evidence manifest and assessment as-of, report stage, audience, scope and prompt version. Use sample 18 and new A/B/C drafts only where same scope/reader task is appropriate; compare A against previous equivalent decision section, B against full B, C against previous technical view. Do not treat unequal coverage as design improvement. No raw private input in Git.
2. First independent technical reviewer checks same facts, source claims, uncertainty, scope/alert inventory, actual versus proposed action, authority and timestamps in both languages. Preserve hard gates: 100% Alert accounting (in actual Case, inaccessible explicitly accounted but not verified), 100% material claim lineage, no fabricated evidence or unsupported successful compromise, no KR/EN material difference. For periodic exact comparable scope/period/denominator; otherwise qualify as snapshot, suppress unsupported metrics. Unverified images never presented as originals.
3. Readers representative of each role see one report at a time without ledger or answer key; counterbalance order between comparable drafts if practical. Ask them to answer in their own words and indicate where they found the answer. Record elapsed time per task, incorrect/missing answers, unnecessary searching, requests for clarification and feedback. Use a separately held answer key and intended scope to score; evaluator is not the author. A time budget is a test design target, not a claim about actual reading speed.
4. Use 0 = incorrect/missing; 1 = partly correct or needs clarification; 2 = correct independent answer. Mark not-applicable only with reason agreed in advance; a genuine unknown in source must be correctly identified as unknown, not excluded. Task score = sum / (2 × applicable tasks). No minimum new aggregate imposed in lieu of 85/100 project rubric. Any materially wrong understanding of outcome, affected scope, required approval, priority or performed response is a critical failure regardless of total. Identify reader burden even when answers correct.
5. Ask separately (1–5 or N/A with justification) whether information was relevant, delivered in time for their decision, and whether report was understandable; collect comments, distribution and respondent count, no cross-role averaging without disclosure. This adapts FIRST's stakeholder feedback model. Record timestamps to calculate report delivery latency separately from investigation/response; no automatic external delivery or claimed SLA.
6. Rework specific failed task, not just word count/layout. Recheck all hard gates and affected role tasks. Human approval required; model self-review not independent. Preserve previous baseline and latest version.

## A — C-level, first substantive page / brief
| Task | Expected answer content | Fail examples |
|---|---|---|
| A1 What happened? | Event/incident description in ordinary language, as-of and confirmed vs unconfirmed | detector name only; unsupported compromise |
| A2 What business effect? | Affected service/data/customers, severity of confirmed impact, plausible risk and what remains unknown; maintained services only if evidenced | no impact inferred from missing data; score interpreted as risk |
| A3 What decision is requested and why now? | Concrete decision or explicitly none, authority and consequence of delay, material dependency | generic improve security; fabricated approval |
| A4 What is already being done and what remains? | Executed versus recommended, verified containment/recovery only if evidenced, residual risk | recommendation shown as performed |
| A5 When should leadership be updated? | Proposed checkpoint/conditional escalation and responsible role, verified deadline basis if applicable | invented SLA/deadline or assumed legal conclusion |
| A6 What is the important uncertainty? | Most decision-relevant missing evidence and effect on judgment | false certainty or technical appendix required to find main limitation |

## B — security manager, summary plus operational body
| Task | Expected answer content | Fail examples |
|---|---|---|
| B1 What should be worked first? | Prioritized case/task, rationale, uncertainty, target and dependency | priority solely platform score |
| B2 Who owns the next step? | Verified owner or explicitly proposed accountable role and target | invented assignment/identity |
| B3 What changed since prior update? | Verified state transition or explicitly no prior comparable record; actual performed vs proposal | inferred progress from current snapshot |
| B4 What closes the work? | Specific validation evidence and completion condition, action reference, status and approval | closed ticket equated with verified risk reduction |
| B5 When to escalate? | Condition that changes outcome/impact/priority, responsible role and checkpoint | unconditional response or invented statutory deadline |
| B6 Which evidence supports the decision? | Meaningful observation, screenshot/source if acquired, limitation; related vs affected entities | platform assertion copied as finding |
| B7 For periodic reports, what do metrics mean? | Actual period, eligible denominator, source completeness, comparable baseline and actionable exception | mixing alerts/cases/incidents, unknown = zero, borrowed SLA |
B7 N/A for single-case brief, reason predeclared. Optional role-specific additional tasks allowed without changing base rubric.

## C — SOC analyst, full technical report and authorized evidence annex
| Task | Expected answer content | Fail examples |
|---|---|---|
| C1 What is the independent verdict? | Scoped verdict/outcome/confidence with evidence, difference from platform score or assertion | detector claim accepted as proof |
| C2 Can you reproduce material findings? | Source IDs/fields, original time, filter/scope, observation vs interpretation, evidence refs/availability | unavailable source implied queried |
| C3 Which alternative explanations remain? | Plausible benign/hostile hypotheses, contrary evidence, discriminating next query and expected result | only one assumed attack narrative |
| C4 Which assets, users and sessions are linked? | Stable IDs, supported relation, time provenance; affected vs related vs unknown | time proximity alone as causation |
| C5 Were all alerts accounted for? | Expected/accessed/unavailable and reason; every disposition or unknown; publication/export vs real scope | dropped alert or false completeness |
| C6 What would change or close the assessment? | Next authorized pivot, target, expected discriminator and criterion, action owner/trigger | unsupported attack success, external enrichment without eligibility |
| C7 Are actual/claimed effects distinguishable? | Logged outcome, authorization and observed effect separated; IOC and ATT&CK conditional on evidence | HTTP success = successful compromise |
No answer key exposed to investigating author for independent held-out evaluation; this document defines question domains, not hidden ground truth.

## Minimal review record
Record review_id, case_or_period_private_ref, facts_digest, evidence_manifest_digest, report_digest, style, audience, language, stage, baseline_ref, reviewer_role, reviewer_independence, order, applicable tasks, responses with evidence of answer location, per-task scores and elapsed seconds, critical misunderstanding, hard_gate_results, stakeholder ratings (or null), design feedback, revision action, approval status. Preserve private responses outside public Git; only authorized aggregate or sanitized method. Never fill missing evaluation with assumed values.

## Status
Method authored, not administered. No scores, no reader approval, no new gold. Actual sample 18 and identical-ledger reports required; full-size render review and independent technical/reader testing remain. Existing A/B/C and period cadences unchanged.
