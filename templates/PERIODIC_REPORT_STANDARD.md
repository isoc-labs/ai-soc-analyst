# Periodic report standard v0.1 — DRAFT
Derived from research/PERIODIC_REPORT_SOURCE_REVIEW_01.md (PR-K01–08). One verified period ledger; six persona views and six cadence modules, not 36 divergent fact sets. All templates below are newly authored. A requested output is a selected persona + cadence + contract + language + format; no artificial page quota.

## Common first page
Report window and timezone, tenant/service scope, as-of timestamp, coverage status; conclusion and change against comparable baseline; top verified findings with business relevance, open risks and limitations; actions required from customer/operations/management (owner, due date, completion proof); decision needed or explicitly none identified within reviewed scope. Evidence appendix uses source IDs and links accessible to intended recipient only. Urgent incident communication independent of reporting cadence. No autonomous sending/response.

## Persona modules (all applicable to every cadence)
| Role | Primary decision | Required emphasis | Exclude from main view |
|---|---|---|---|
| SOC Analyst | What to investigate next? | case/alert inventory, verdict/outcome, pivots, handover, query windows, evidence gaps | unsupported executive risk inference |
| SOC Manager | What must be staffed/escalated/tuned? | queues, aging, SLA, workload, telemetry, tuning and owner | unnecessary raw event dumps |
| CISO | Which risk/control requires treatment? | critical assets, risk register, coverage, residual exposure, control validation, roadmap | unsupported compliance certification |
| C-Level/Board | Which business decision is needed? | business objective/impact, materiality pending owner, decision options, resource requirements | IOC listings and routine low-level activity |
| MSSP Customer | What did service deliver and what do we do? | single tenant, service scope/SLA, confirmed vs unresolved cases, provider vs customer actions, gaps | other tenants and internal commercial metrics |
| MSSP Operations | Which service bottleneck needs action? | authorized cross-tenant aggregates, workload, contractual exceptions, capacity, segregated escalations | cross-tenant raw evidence unless individually authorized |

## Cadence modules — section order
| Cadence | Required body after common summary | Comparison |
|---|---|---|
| Daily | new/updated cases; high-priority open items; investigation/response status; collection health; next-shift actions | preceding equal local reporting window |
| Weekly | new vs unresolved trends; repeat entities/techniques when supported; backlog age; SLA exceptions; detection/telemetry gaps; next-week plan | prior equal week, comparable coverage |
| Monthly | service scope and coverage; case disposition and outcomes; incident narratives; detection and response performance; source-specific trends; change/tuning log; provider/customer action register | prior month and rolling trend with different-day caveat |
| Quarterly | risk changes; recurring incidents and root cause evidence; contractual performance; control improvements and evidence; resource/decision asks; next quarter milestones | prior quarter, year-ago where available |
| Half-year | year-to-date objective attainment; H1/H2 or previous comparable half; repeat unresolved risks; control tests; remediation investment and annual-plan adjustments | equal six-month window or declared unequal duration |
| Annual | strategic objectives and results; incident and business-impact review; control effectiveness/coverage; measured service trends; audit and resilience results if available; next-year risk, targets and resource decisions | previous fiscal/calendar year explicitly aligned |

Daily/weekly default to analyst/manager/customer/MSSP; CISO and board may request any cadence, exception-focused. Quarterly, half-year and annual default to manager/CISO/board/customer/MSSP; analyst appendix on request. Word/PDF detailed report, PPT decision briefing; email summary draft only. No mandatory branding if master absent; do not copy competitor layouts. Official supplied corporate master and anti-AI-slide design QA remain private input.

## Period Facts Ledger (conceptual contract, separate from case ledger)
- Scope: tenant IDs, authorized audiences, service contract ID/revision, timezone, [start,end) in UTC and display timezone, as_of, source snapshots, comparison window, collection limits, query/filter/pagination receipts.
- Inventory: unique scoped case IDs and alert IDs, event source namespace, created/detected/triaged/closed timestamp semantic, event-to-alert-to-case links; membership and counts separately, overlap flag, source coverage expected vs observed/unknown.
- Case state: opening/closing snapshots, lifecycle transitions, reopened/transferred/merged adjustments, original evidence references, independent verdict/outcome/confidence with as-of cutoff, impact observed vs potential, action state with verified completion.
- Metrics: definition ID/version, population and grain, numerator/denominator or count/sum/quantiles, sample size, time unit, exclusions/missing, coverage, baseline, target provenance, source refs, value or null with reason.
- Risk/action: risk ID and business owner, basis, scope and confidence, target/date, responsibility (MSSP/customer/internal), status, completion criterion and evidence, escalation recipient. Unknown financial impact stays unknown.
- Each locale and format shares IDs and values. Tenant boundary validated before render. External risk/threat intel must be labeled not observed in tenant. Historical snapshots are immutable as-of; later verdict changes recorded as revisions, not overwritten.

## Metric dictionary — project defaults, adapt to documented contract
| Metric | Definition | Caveat |
|---|---|---|
| New cases | unique tenant+case created within period | count alerts separately; don't sum case-alert links |
| Closed cases | distinct cases with qualifying close transition in period | report reopened separately; flow accounting uses transitions, not distinct closures |
| Open ending | opening + incoming/new + reopened - close transitions - transfers/merges out + explicit adjustments | reconcile with end snapshot, unknown if opening or transitions incomplete |
| Dispositions | independent TP/BP/FP/INCONCLUSIVE for a declared reviewed cohort and as-of | total categories = cohort; incomplete review shown separately |
| FP share | FP / (TP+BP+FP) of conclusively reviewed alerts or cases | specify grain; not classical FPR FP/(FP+TN); separately report inconclusive/unreviewed |
| Confirmed compromise | distinct reviewed cases with independently confirmed successful unauthorized outcome | not TP count or platform severity |
| MTTA | mean(ack time - detection time) for valid acknowledged cohort | timestamps documented; negative/missing excluded with counts; include median/p90 |
| MTTD | mean(detection - independently evidenced incident onset) | never substitute ingest delay or case creation |
| MTTC | mean(verified containment - defined incident start) | label clock start, omit if unsupported |
| Response/recovery time | separately mean(first qualifying response - defined start) and mean(verified recovery - defined start) | avoid ambiguous MTTR; no open incidents counted as completed |
| SLA met | compliant obligations / evaluable due obligations | contractual start/stop/pause and severity; pending and unknown separate; no default SLA |
| Telemetry coverage | observed healthy contracted sources / expected contracted sources | use time-weighted source-hours when uptime measured; unknown denominator => null |
| Action closure | verified completed actions / due actions in cohort | distinguish proposed, assigned, executed, verified; overdue open count |
| Period change | (current-prior)/prior * 100 | prior zero => undefined, show absolute change; incomparable windows flag |
No denominator => null, not 0%. No weighted average of percentages without denominators. Roll up additive counts only across disjoint populations; recompute ratios and pooled time summaries from sufficient statistics. Percentiles need raw distributions or approved mergeable sketches; do not average monthly p90. Snapshot backlog is point-in-time, not summed across months. Count distinct assets/cases across period using union, not monthly sum. A detected alert is not an incident, confirmed compromise or prevented loss. Coverage failure blocks claims of completeness/absence. Risk and ROI not derived from alert score or event volume.

## Minimum QA
PR-Q01 scope and time boundary, PR-Q02 dedup and grain, PR-Q03 reconcile backlog, PR-Q04 verdict/outcome separation, PR-Q05 metric lineage and missing data, PR-Q06 comparable baseline/target, PR-Q07 owner/criteria, PR-Q08 tenant isolation, PR-Q09 bilingual facts, PR-Q10 real rendered artifact review, PR-Q11 human approval not assumed. Partial results allowed with precise exclusions. See examples/PERIODIC_REPORT_WORKED_EXAMPLE.md. No claim of actual platform field availability until tested.

## Reference aggregate regression v0.2
Use templates/periodic/periodic_rollup.py only for the documented fictional UTC snapshot fixture. Verified contiguous windows, cadence binding, nested reconciliation, nonnegative counters, pooled SLA denominator, null unsupported metrics and explicit tenant projection. Distinct closed cases remain unknown when only close transitions exist. Multi-tenant aggregation is restricted to the MSSP operations module with independently authorized, disjoint tenant scope; the fixture's caller-supplied scope is not an authorization mechanism. See evaluation/PERIODIC_ROLLUP_REGRESSION_01.md. Live period field mapping, full lifecycle/contract/DST handling, distinct persona narratives and actual Office render remain pending.

## Live dashboard observation rules (PR-K09–12)
Require observed applied tenant and interval, READY content and capture provenance. Discard mixed LOADING widget values. Relative snapshots at separate as-of times are not exact partitions or historical lifecycle flows; do not subtract their stock counts. Compact notation is not an exact count. Tenant filter observation is not RBAC verification. See evaluation/POC_PERIODIC_REPORT_PILOT_02.md.

## Industry profile overlay v1.0
Use templates/periodic/industry_profiles.json and industry_overlay.py for the explicit industry selected by the authorized report owner: FINANCE, PUBLIC, HEALTHCARE, MANUFACTURING or IT. Preserve the shared period facts and selected persona/cadence. Profile questions add relevant business-impact discriminators, required original evidence, and responsible role suggestions. Treat every unanswered question as EVIDENCE_NOT_SUPPLIED with a null observed value. Never infer sector from hostname or tenant name, override verified metrics, invent regulatory deadlines or claim compliance. Finance continuity and transactions; public service and information; healthcare care continuity, device safety and patient information; manufacturing OT safety and production; IT service, cloud identity and supply-chain integrity. Jurisdiction, contract and actual role assignment require owner verification. See evaluation/INDUSTRY_PROFILE_REGRESSION_01.md. Reference overlay structurally tested on fictional input only; Office integration and visual QA pending.

## Absolute period evidence preflight (PR-K13)
Use templates/periodic/period_receipt.mjs for bounded structural checks of fixed Gregorian calendar windows: requested and applied tenant/start/end must match; record IANA timezone and canonical UTC instants, local midnight boundaries, as-of/observation order, source clock semantics, explicit half-open boundary semantics, query receipt, READY and authorization evidence. Never treat date input or mode selection alone as applied query. DST 23/25-hour days and leap month are supported in the synthetic regression; non-Monday weeks, fiscal calendars, rolling intervals and ambiguous midnight are not qualified. A STRUCTURAL_PASS is not independent evidence of authority, source semantics, inventory completeness or actual retrieval; retain PARTIAL if those are unknown. See evaluation/PERIOD_RECEIPT_REGRESSION_01.md.

### Industry Office integration
Optional --profile finance|public|healthcare|manufacturing|it on render_periodic.py adds an explicitly unassessed appendix using the canonical 15-question pack and industry_overlay.py. All existing period metrics and scope preserved. Five-profile monthly neutral Office integration and six-cadence healthcare CLI smoke tested; corporate template visual and human semantic acceptance remain pending. Use the exact fictional fixture only. See evaluation/INDUSTRY_PROFILE_REGRESSION_01.md.

## Canonical B monthly decision review
Existing periodic renderer reviewed with actual supplied corporate master/logo and exact fictional June aggregate. First page separates backlog changes from risk change and met, unmet and unevaluated due obligations; decision asks for accountable review, actual contract/timing proof, specific missing evidence, proposed checkpoint and conditional escalation. 4 outputs/10 final pages and slides reviewed; all six cadence structural regression passed. No actual-data admission or independent visual/semantic acceptance. See evaluation/COMPETITOR_B_MONTHLY_BRANDED_REVIEW_04.md.

## Remaining cadence B review
Official Master/logo applied to all five remaining B cadences with pinned fictional aggregate and decision-specific narrative. Combined with prior monthly review, six B cadence references have been rendered. A/B/C share exact counts, scope, exception handling, decisions, follow-up and closure; 19/19 periodic regression passed. The other five A/C corporate visual checks and actual-data admission remain pending. Do not treat fictional data, chart reconciliation or montage review as independent professional acceptance. See evaluation/PERIODIC_B_REMAINING_CADENCES_REVIEW_06.md.

## Private lifecycle intake (preliminary)
Existing renderer accepts private digest-bound exact-calendar lifecycle package, single PoC-APAC tenant. Scope, artifact integrity, declared counts and lifecycle replay verified structurally; source completeness and authorization are not independently proven. No unsupported SLA metrics or zero substitution; five calendar cadences, no annualRolling intake. All private outputs preliminary, not customer-approved. See evaluation/PERIODIC_PRIVATE_INTAKE_15.md for schema, CLI, tested scope and missing gates.


## Actual-source admission and change strip (31)
Apply evaluation/PERIODIC_LIVE_ADMISSION_REVIEW_31.md before actual period reporting. Require an observed fixed calendar scope and source-specific receipts; historical lifecycle requires boundary states, stable case and transition IDs, clock semantics and independent completeness review, not the current dashboard totals. A relative READY dashboard can support a bounded as-of snapshot, not a fixed-period lifecycle; a real demo Case ledger supports that Case only, not a period-wide denominator. The private intake is structural only; SLA not admitted and calendar annual unsupported by its current adapter. Choose B monthly as the first qualified live period trial; use the existing renderer only when its required data is available. Keep previous/current/change/gap separate for comparable evidence, and assign each material action a proposed or verified owner, target, approval/dependency, review checkpoint, closure proof and escalation trigger. No new style or fictitious metrics. Existing six B fictional references are not live admission or independent reader acceptance.


## Decision integrity and metric comparability (§97)
Apply the following admission and interpretation rules to the existing five priority periodic cadences and A/B/C views. Preserve quarterly only as legacy compatibility. References: FIRST CSIRT Metrics v1.1 §§5.1.2.3, 5.2.2.2–4, 6.4.1.1, 6.4.2.1, 6.4.3.1–3 and NIST's 2024 SP 800-55 Volumes 1/2 release summary (data quality, uncertainty, measure validation and reporting). These are reference definitions, not a customer contract or a replacement of this project's metric dictionary. See evaluation/PERIODIC_DECISION_INTEGRITY_97.md.

| Reader decision | Admit only when evidenced | Do not infer |
|---|---|---|
| Has workload decreased? | comparable unique new-case and opening/ending state populations, age and verified transitions, scope/collection and rule-version changes | risk reduction from equal or lower stock; closure rate from close transitions divided by new cases; same case or repeated attack from equal counts |
| Has response succeeded? | scoped incident cohort, defined resolution criteria, verified completion/restore/effect records, known unresolved or unevaluable count | tracking-system closure as successful recovery; reopen as new attack; closure time as recovery time |
| Is SLA being met? | documented applicable obligation version and due cohort, start/stop/pause and met/unmet/unknown, denominators and as-of | met/evaluable as met/all due, invented target, missing as zero or automatic breach |
| Has detection quality improved? | identical versioned measure and denominator, same reviewed cohort or justified comparable cohort, independent dispositions and unresolved counts, collection/rule/source changes | FP share as classical FPR; fewer alerts as improved detection, prevented attacks or fewer incidents |
| Is security posture improving? | approved objective and baseline, comparable scoped control tests and actual exposure/outcome evidence, completed action and separately verified effectiveness | action plan, implementation count, fewer detections or closed tickets as measured risk reduction |
| Are attacks recurring? | independently supported distinct occurrences with stable scoped actor/entity/behavior identity, original clocks, deduplication and coverage | repeated alert title, reopened ticket or overlapping period as distinct recurrence |

Bind each reported metric to definition/version, unit, population grain, scope/window/clock, outcome status, source and comparison eligibility. FIRST ratios with different denominators and clock anchors are not interchangeable with project defaults: e.g. FP/all detections, FP/TP and project FP/(TP+BP+FP) are separately named. FIRST containment duration uses detection-to-containment; project MTTC may use evidenced incident start. Keep anchor and completion criteria explicit. Do not label an incident-action-plan share as verified control-effectiveness or risk reduction, regardless of external metric title. Do not import external suggested bands or targets as contract limits.

For a proven complete due-obligation cohort D=E+U, where E is evaluated, M met and U unevaluated, report M/E (conditional observed rate), E/D (evaluation coverage), and, when useful, M/D to (M+U)/D as the possible all-due rate if every unknown later resolves to either met or unmet. This is an arithmetic sensitivity range, not a confidence interval, estimate, actual result or compliance claim. If D is zero, ratios and bounds are unavailable; if E is zero and D positive, conditional rate is unavailable (bounds 0–100% only if binary eligibility and denominator are verified). Never present bounds as qualified full-cohort results if the due population itself is incomplete or unknown. Retain original counts, obligation status and contractual target provenance; use raw values before rounding or threshold comparisons.

For all rollups use disjoint intervals and scoped identity sets, not sums of nested daily/weekly/monthly/half-year/annual outputs. Compare prior and current windows only after reconciling duration, scope, time anchors, denominator, source availability, rule/definition versions and adjudication maturity. A lower observed count can be caused by collection loss or delayed review. If comparability or effect cannot be demonstrated, describe observed counts and proposed verification only; omit causal improvement and unsupported percentage trends. A platform severity/title-cue queue is a preliminary routing aid, not exclusive scope or independent priority: screen all known queue IDs for credible high impact, age, ownership and evidence gaps; do not dismiss low-labelled or blank-verdict cases. A proposed next service review is not an assigned deadline; suspected material harm escalates promptly independent of cadence.
