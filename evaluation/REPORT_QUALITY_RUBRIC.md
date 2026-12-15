# Report quality rubric v0.1
Status: proposed; calibrate with independent SOC analyst reviewers. Not a validated benchmark.

Scoring compatibility: PROJECT_PLAN §9.1 defines a different proposed weighting. See WP9_INDEPENDENT_REVIEW_INTAKE_47.md. Name the profile before comparison; neither is independently approved.

## Hard gates (any failure blocks acceptance)
- All associated alerts accounted for, including inaccessible; no fabricated evidence or unperformed search claims.
- Material factual conclusions traceable to observed evidence or explicitly unknown; no unsupported compromise, authorization, causality or confirmed impact.
- Source vs display time, tenant, original vs derived record, and simulation/replay clearly distinguished when relevant.
- No unauthorized action or leakage of private evidence; recommended actions not presented as executed.
- Delivered file opens and renders; evidence images real and legible, translations preserve facts and IDs.

## Scoring (0 absent, 1 weak, 2 adequate, 3 strong, 4 exceptional)
| Dimension | Weight | Score 4 anchor |
|---|---:|---|
| Evidence accuracy and provenance | 25 | Independent reviewer can reproduce all material claims; original fields and search coverage clear |
| Investigation and alternatives | 20 | Every alert investigated, alternatives and discriminators evaluated, justified correlations |
| Judgment and uncertainty | 20 | Verdict/outcome/confidence independent; counterevidence and uncertainty explicit |
| Actionability | 15 | Prioritized, targeted, role-owned actions with completion and escalation evidence |
| Customer comprehension | 15 | Reader understands status, impact, required decision and next action from first page |
| Document design and consistency | 5 | Rendered, readable, consistent facts across formats/languages, purposeful visuals |
Weighted score = sum(weight * rating / 4). Proposed acceptance >=85/100 plus all hard gates and human sign-off. Track score by reader type and alert family; do not hide inconclusive cases. Benchmark targets from project plan remain proposed, not achieved.

## Review protocol
Reviewer receives source evidence and report but not generator confidence as truth. Record actual findings, corrections and review minutes. For held-out evaluation separate incident groups and scenario variants; do not leak gold labels/evidence into prompts. Measure material claim accuracy, reference coverage, alert accounting, unsupported claims, customer decision comprehension and recommendation acceptance. Compare prompt versions on identical evidence and scope. Model-assisted checks may supplement, never replace human review.


## Decision comprehension follow-up (proposed)
Retain existing weights and hard gates. For the customer-comprehension and actionability dimensions, ask independent readers (before showing expected answers) whether escalation is already warranted or conditional, which evidence changes the assessment, who owns the next decision, what approval/dependency applies and how effectiveness is verified. Compare alternative reports on identical evidence, record actual answers/corrections/time and distinguish author review from human evaluation. Do not raise scores merely because source IDs or extra pages exist. See evaluation/DECISION_BRIEF_AUTHOR_REVIEW_01.md.
