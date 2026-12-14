# Decision-ready SOC report writing guide v0.2
Independent project-authored specification. Draft; not a copied vendor template. Format follows the reader's task, not an arbitrary page target. Use a single facts ledger for every audience and language.

## Customer decision brief (first page)
Headline: plain-language finding plus status (for example, "Remote management observed; unauthorized access not established"). Avoid claiming more than evidence supports.
Metadata strip: case ID, scope/tenant, investigation snapshot, status (including demo/partial), source score separately from analyst priority.
Decision paragraph: what happened to whom, why it matters, actual outcome and confidence, recommended decision. Follow with a compact confirmed/potential/unknown distinction and the top 1–3 actions. Show named organizational role (not invented person), urgency, target, reason and completion evidence. Make escalation condition explicit. Only include affected counts if denominator and status are known.
Use narrative paragraphs, not a grid of field labels. Explain the significance of each item. Raw IDs, full technical fields and long query details go in analyst appendix.

## Investigation body
Start each section with the finding; then observed evidence, interpretation, counterevidence, missing discriminator and resulting decision. Example structure: "The network alert records a request; endpoint execution evidence is not available. A vulnerable service and process effect are unverified. Therefore the attempt is suspected, successful compromise unknown. The endpoint owner should supply the matching process/service record." Do not use this example as fact for any tenant.
For every alert include independent verdict, outcome, confidence and source verdict; explain disagreements. Source lineage identifies raw log, correlated alert and platform AI assertion. A vendor summary is not another independent sensor.
Use separate original-event, display and investigation times. For network graphs, edges have evidence IDs and relation types. An observed network connection may be drawn as a directed edge; causal/attack transitions require additional proof. Unknown links shown dashed with label or omitted, not implied by placement. Separate investigation and recommended action timelines, avoid fictional stages. Use readable tables/figures only when they help a decision. Capture pixels unchanged; caption outside image with view, time, record and evidence ID.
 
## Action and escalation register
Action ID | priority/urgency | responsible role | scope/target | why/evidence | requested check or authorized recommendation | completion evidence | escalation trigger | state.
Prefer targeted verification where authorization or compromise is uncertain; contain/escalate when evidence warrants and human authority permits. Never execute or state actions performed through this project. A report must distinguish immediate containment, investigation, hardening and recovery recommendations; no unsupported blanket blocking or isolation. For OT/critical services note operational approval and disruption risk.

## Analyst appendix and reproducibility
Alert accounting, claim→evidence crosswalk, source vs derived values, scope/search ledger, asset/user/session identity links, hypotheses, ATT&CK (only evidence-supported; distinguish custom taxonomy), capture provenance, open gaps, review disposition and report revision. Absence claims require searched source, time interval, filters, coverage and limitations; if missing, use "not assessed".
 
## Visual standard
Use restrained editorial typography, generous whitespace, consistent headings and numbered figures/tables. Lead with meaningful findings; reserve accent colors for severity/outcome and use text labels too. No fake dashboard or screenshot. Charts need a purpose and correct denominator; do not create a risk trend from one score. Use a concise executive deck with one decision per slide and evidence captions, not screenshots alone. Render actual KO/EN files and inspect every page/slide; repair overflow, illegible text and broken tables. Do not pad pages.

## Acceptance
First-page reader should independently answer seven questions: what, why, compromise status, affected scope, immediate action, owner/escalation, unresolved uncertainty. Analyst should reproduce every material claim. Record reader's answers and corrections during independent review. Require the existing hard gates and evaluation rubric. Do not substitute model self-score for reader evaluation.


## Competitor-based presentation gate (2026-12-14)
Follow the canonical general style standard's redesign section and source-page observations in research/PERIODIC_REPORT_SOURCE_REVIEW_01.md. The owner has rejected the prior sample format; technical rendering integrity is not visual approval. Use actual vendor report hierarchy as reference, Stellar Cyber supplied master/logo/brand skill for identity, and original written/visual content. Avoid artificially symmetrical cards, exaggerated decorative rules or watermarks, redundant headings, empty space reserved for nonexistent content, and numbers without scope/baseline. Do not reject official master design elements merely because they also appear in generic AI design checklists; preserve approved corporate branding. Put an evidence-supported conclusion and actionable decision on first substantive page. Use a narrative-led investigation with tables for comparison/traceability, not field-label grids. Evaluate full-size output against benchmark information density, editorial quality, typography, chart legends, and action usability before broad replication.


## Decision quality: finding → decision → next review
Use a short original narrative that connects evidence to the reader's decision. Keep technical effect, business/customer impact and recovery/containment effectiveness separately scoped. First page/slide should make the current escalation condition explicit (already met vs future), identify the proposed owner and timing/checkpoint, and state evidence that can change the assessment. If urgency is high on a confirmed local effect, explain why waiting for full scoping is not appropriate; if evidence is insufficient, request targeted investigation. Explain the consequence of an unavailable source and feasible alternate check, not merely 'more logs needed'. For disruptive action, identify approval and service dependency; distinguish execution evidence from effectiveness and residual scope. Proposed checkpoints are not promised SLAs. These are content rules for A/B/C, not a fourth template. See examples/DECISION_BRIEF_CONTRASTS_01.md; independent reader and visual acceptance still required.

## Reader-led writing and validation
Use REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD.md. Determine who must decide what after reading; lead with a material conclusion and actual effect, compose coherent evidence-led prose, and use role-specific sections/action register. For executives, translate technical findings to supported business risks; managers need owner/state/closure/checkpoint; analysts need exact discriminating proof; operators need scoped target and safe validation. Test readers' understanding before claiming quality. Reference sample 18 as positive direction, not approved production baseline.
