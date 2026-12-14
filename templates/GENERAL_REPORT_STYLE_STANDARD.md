# General report style standard v1.0
Status: owner-directed scope; editable fictional reference modules prepared, actual-data and independent acceptance pending.

## Owner decision
Stop expansion of industry-specific submission templates. Retain the already implemented sector profiles and tests as optional research/extension assets; do not delete them, make them default, or multiply the standard catalog. Offer exactly three general-purpose report presentation styles for each report type. Select one style based on customer preference, regardless of sector. B is the default.

| ID | Style (EN / KO) | Customer preference | Required structure |
|---|---|---|---|
| A | Executive brief / 핵심 요약형 | Decision and escalation focused | Lead with what happened, scope and outcome, why action is needed, decision, owner/timing, compact key facts, limits and closure criteria. |
| B | Operational standard / 표준 운영형 | General operational reporting | Balanced conclusion, verified metric/assessment table, operational status, prioritized action and owner, review timing, limits, source basis and closure criteria. |
| C | Evidence detail / 상세 분석형 | Technical, SOC analyst or audit review | Lead with conclusion and scope; include record-level evidence and claim linkage, coverage and alternative hypotheses as applicable, detailed investigation, actions and verification criteria. |

## Report modules (same three styles for each)
| Module | Body emphasis |
|---|---|
| 01 Case investigation | All associated Alert accounting, scoped verdict/outcome, impact and uncertainty, evidence and response |
| 02 Alert triage | Detection reason, observation, independent verdict, additional investigation and Case escalation |
| 03 Daily | New/changed cases, open items, urgent action and shift handover |
| 04 Weekly | Recurrence, backlog, owner assignment and next-week plan |
| 05 Monthly | Service scope, incidents, SLA, verified trends and improvement requests |
| 06 Quarterly | Risk and control evidence, residual risk, decisions and next-quarter priorities |
| 07 Half-year | Objective progress, recurring risks, improvements and resource adjustments |
| 08 Annual | Strategic outcomes, risk and control effectiveness, investment and next-year priorities |

Language (KO/EN), output format (Word/PPT), audience and service scope are request parameters, not additional styles. This catalog supersedes expansion of industry-default choices; the persona and cadence standards still govern content. Retain one verified Facts Ledger for all variants. Never change tenant, inventory, source timestamps, verdict, outcome, confidence, impact, coverage, numerical values or action semantics because of a selected style. Material uncertainty, source scope and response state must be visible even in A. Unsupported figures stay unknown, not zero; no invented trend, baseline, business impact, SLA target or compliance. Customer-facing labels are readable; internal identifiers remain traceable in appendices/notes. Do not force a fixed page count or hide material evidence to meet the style.

## Reference artifact and qualification
Private editable template package prepared in this chat: three style folders, each with KO/EN Word and PPT collections, eight modules in each collection. A/B have one sample slide per module; C has evidence and response/verification slides per module. All examples use the fictional SYN-FS-04 case from examples/WORKED_FEW_SHOT_CASES_01.json and existing exact synthetic periodic rollup fixture from examples/periodic/ROLLUP_VALIDATED_RESULTS.json. Actual private brand master and logos used; no corporate binary, customer evidence or private report uploaded to public Git. Twelve Office files were generated and reopened, ZIP integrity and per-file SHA-256 manifest checks passed, all 48 Word pages and 64 PPT slides rendered after revision. Visual montage and selected detailed checks only; independent human acceptance and full-size comprehensive review pending. These are editable sample modules, not a validated live-data renderer or approved customer output. Use actual validated data and review before submitting. No live MCP query or response performed in this task.

User selection examples: Case / A / KO / Word; Monthly / B / EN / PPT; Alert / C / KO / Word. Use the same three styles rather than creating another template by customer industry.


## Owner-directed competitor benchmark redesign — 2026-12-14 KST
The existing 12-file package is a preliminary reference, not the visual acceptance baseline. Owner rejected its professional format quality. Retain A/B/C only; B default. Rebuild existing canonical renderers instead of adding style families. Use actual customer-deliverable examples as structural and visual references: Rapid7 Incident Report (case/alert narrative and evidence appendices), Rapid7 MDR Elite monthly example (service activity and comparison), Sophos MDR monthly (pipeline, case status, trend and response). See research/PERIODIC_REPORT_SOURCE_REVIEW_01.md, competitor follow-up. Reproduce useful information hierarchy, chart/table grammar and density with original wording, original editable graphics and supplied Stellar Cyber brand master/logo/skill; do not transplant vendor logos, proprietary graphics, documents or sample data. Reference-only sources are not redistribution licenses. Use appropriate structure even if a source example places the executive summary after administrative pages: first substantive page must support the customer decision. Apply the same facts/uncertainty/coverage/action semantics in all three styles.

Word: concise editorial document, substantive prose, tables with meaningful columns, numbered evidence figures and appendices. PPT: official master layouts, conclusion-led titles, readable analytic charts and evidence panels; avoid arbitrary decorative card grids, slogans, repeated filler, unexplained figures, and marketing-style dashboards. Each KPI needs period/scope/denominator and comparison only when verified. Use customer-facing status and action priorities with source basis, responsible role, timing, verification and escalation. Case: executive assessment, impact/scope, incident narrative/timeline, investigation findings, immediate response and corrective action, alert accounting, affected entities, IOC/evidence and limitations as applicable. Periodic: executive service assessment, coverage/collection, event-to-case funnel (only comparable definitions), case/detection trends and dispositions, notable cases, response and backlog, service improvement/next-period plan; longer cadences emphasize outcomes and decisions rather than repeating monthly tables. Alert: concise evidence-led triage and next discriminator, not a miniature slide deck.

Acceptance: first redesign a filled B-style Case and Monthly reference in both languages/formats; inspect all pages/slides at full size against actual source examples and the supplied corporate assets; record source-page mapping and explicit deviations, check semantic parity and evidence gates, then propagate the approved layout grammar to A/C and other cadences. Do not treat a ZIP/hash or montage as professional design approval. Independent human review pending. No new render or implementation in this documentation unit.


## Canonical B case/event presentation review
See evaluation/COMPETITOR_B_BRANDED_REVIEW_03.md: decision-led bilingual headline with claim references; preserve required mixed-scope title, scope and uncertainty; place disposition and prioritized decision on first page, consolidate actions with owner/closure/escalation, compact repetitive supported event registers without losing source references and use full fallback otherwise. Corporate master/logo direct render demonstrated on lab and fictional cases; no independent or full-size approval. B Monthly, A/C and actual authorized case remain to qualify. Preserve exactly A/B/C.


## Canonical explicit selection
Existing render_evidence.py and render_periodic.py now accept --style A|B|C, B default. A preserves all material selected claim/action/decision references in compact form; C adds source/discriminator lineage within existing authorized audience scope. Periodic A shows exact denominators and unknowns; C adds methodology and missing-source verification, not fictitious records. See evaluation/CANONICAL_AC_STYLE_REVIEW_05.md for actual corporate A/C render results and limitations. No fixed page limit or expanded audience authorization. Actual periodic data intake and independent visual/semantic approval pending.

## Unified editorial contract (owner feedback 18)
Existing A/B/C remain. Apply templates/UNIFIED_REPORT_EDITORIAL_CONTRACT.md (draft; user review pending), based on research/UNIFIED_REPORT_BENCHMARK_18.md. Separate validated Facts Ledger from decision-led narrative and audience-specific publication. User rejected prior reports' professional usability; structural passes do not constitute approval. One actual-console demo private Korean B reference authored and rendered, not automatic integration. Require review before propagating to other types. See evaluation/UNIFIED_EDITORIAL_SAMPLE_REVIEW_18.md.
