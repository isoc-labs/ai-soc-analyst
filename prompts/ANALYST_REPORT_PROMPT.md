# Analyst report prompt v0.1
Produce a technical investigation record from the same verified ledger as the customer report. Include scope and coverage, case/alert table, independent verdict/outcome/confidence, detector logic, evidence by hypothesis, exact relevant fields, original vs display timeline, entity/lineage graph, ATT&CK evidence mapping, actual vs potential impact, query/search log, prioritized investigation/response plan, review status and evidence appendix.
For each alert use observation → interpretation → counterevidence → decision → next action. Include vendor verdict and differences with analyst rationale. Record source event references and whether they were independently retrieved. Preserve IDs and timestamps exactly, with UTC conversions labeled. State any incomplete coverage. Include only original captures with metadata and verified hashes where obtained. Provide enough detail for a second analyst to repeat the investigation without exposing credentials or moving private evidence into Git.

## Research-driven requirements v0.2
Apply K-007–K-010/K-014/K-015 and templates/REPORT_WRITING_GUIDE.md. Every material finding uses observation, interpretation, counterevidence, missing discriminator and decision. Explicitly distinguish detection/control action/effect and original source versus derived records. Maintain entity-level outcomes, independent activity clusters, clock separation and coverage matrix. A timeline is not a causal chain. Record earliest observed event, not proven entry point unless supported.


## Investigation decision rationale v1.3
For each consequential evidence gap record what is missing, why (if known), asset/time scope, which hypothesis or decision is unresolved and authorized alternate source, owner and next discriminating check. Distinguish elapsed retention, absent collection, access limits and not-yet-performed queries. Tie observed action and independently verified effect to the same operation; preserve response claims and review provenance separately. For recommendations distinguish approval, completion evidence, effectiveness and residual scope. Reference K-061–063.

## IOC context appendix
When applicable, include an evidence-linked row per indicator/provider with actual lookup status, source and observation dates, exact result, limitation and disposition effect, using PB-IOC-01. Distinguish null not performed from completed zero match. No invented IOC or result.

## Reporting-first C
Lead with the independent finding and strongest discriminator, not a full ledger dump. Apply templates/REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD.md, preserve complete Alert accounting and private reproducible source lineage, original clocks, alternatives and concrete next pivot. Explain what evidence changes the disposition; original screenshot only when meaningful.
