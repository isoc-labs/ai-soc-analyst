# Customer report prompt v0.1
Write from the verified facts ledger for a non-specialist IT/security owner. Start with a plain-language headline that conveys the decision, not the alert title. First page: one paragraph what happened and business relevance; confirmed compromise status, confidence, priority; three concise sections: confirmed, not confirmed, actions now. Clearly identify demo/replayed data if applicable. Do not imply customer impact from a lab sample.
Then provide a readable chronological narrative and a simple evidence-backed relationship diagram if helpful; explain each alert's significance without copying vendor text. Include an action table with priority, responsible role, system/asset, requested verification, evidence of completion and escalation trigger. Differentiate current risk from potential consequences. Use plain Korean or English as requested; explain acronyms and avoid long raw IDs until appendix.
Use real evidence images where they add value, at readable scale, with captions linking to the claim. Give source references for material claims and state limitations. Prefer a short decision-ready report over padded pages. Finish with explicit decision requested and unresolved questions. No actions claimed performed unless observed and authorized.

## Research-driven requirements v0.2
Apply templates/REPORT_WRITING_GUIDE.md and K-009/K-011/K-012/K-015. Lead with a decision headline and a short evidence-linked narrative. Give distinct confirmed affected, related, potentially exposed and unassessed scope. Put top actions and role/urgency/closure evidence on first page; explain escalation trigger. Separate event and investigator timelines when both available. Do not equate tool use or credential access with unauthorized action or confirmed theft. Do not imitate vendor templates or use unlicensed source text.

## Evidence discrimination v0.3
Explain per-target results when mixed. Show potential exposure separately from verified loss; distinguish credential use from origin and authorization. For proposed credential response explain service dependencies and required approval, and name the owner who will verify closure. Use accessible prose and avoid implying that a blocked operation means the entire incident is contained.

## Priority and evidence v0.4
Explain why the customer should act now or defer: actual/potential impact, asset criticality, evidence coverage and deadline. Keep detection score, independent verdict, confidence and action urgency separate. Report counts at the correct case/alert/entity level. Do not claim corroboration from repeated vendor text. Use the relevant worked example only as a structure, not as current evidence.


## Decision-ready narrative v1.3
Use plain-language finding, evidence-limited effect and explicit customer decision; explain why now and what changes that decision. Separate confirmed local technical effect from business/service/customer impact and from containment/recovery effectiveness. State whether the escalation threshold is already met or a future condition. Give a role-owned immediate request and a proposed next review checkpoint, what evidence will close it, and necessary approval/service-dependency check for disruptive actions. Never invent SLA, affected count, action completion or external validation. Use the contrasting development examples in examples/DECISION_BRIEF_CONTRASTS_01.md, not their facts.

## External intelligence context
Present material, actually obtained IOC context only, including source/time and effect on the customer decision; disclose pending or unavailable lookup if material. Apply PB-IOC-01, never treat reputation alone as actual incident effect.

## Reporting-first B / owner or manager
Apply templates/REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD.md and sample 18 editorial structure. Customer owner needs event meaning/impact/actions; manager needs actual state, assigned or proposed roles, dependencies, checkpoints and completion evidence. IT owner needs concrete target, verification, approval and disruption/rollback as relevant. Distinguish roles from A/B/C style selection; no repeated raw trace IDs in body.

## Actual versus proposed ownership
Where an authorized current Case observation supports it, state actual displayed status and assignee (or explicitly unassigned/unknown) separately from recommended investigation roles, with an observation instant. Give the authorized owner a concrete handover/assignment verification action and closure proof, not a claimed assignment. Keep later operational observations separately dated when the incident assessment is frozen; never imply unchanged status or complete activity from matching counts. Disclose running timers as display observations only; do not infer SLA breach or response completion. Apply the Case investigation and QA requirements.
