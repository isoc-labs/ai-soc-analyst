# Report method knowledge cards v1.2 — DRAFT
Source: research/GUIDE_V2_PREFIX_REVIEW_02.md, actual versioned bounded CSV prefix plus verified rank CSV. No independent adjudication.
| ID | Rule | Required discriminator |
|---|---|---|
| K-059 | Verify identifier grain and uniqueness empirically before using a field as an evidence key. | GUIDE prefix Id repeats at incident grain; IncidentId alone collides across organizations. Use verified tenant/incident/alert/record identity, preserve actual row references, do not manufacture unique evidence IDs or count repeated incident labels as independent evidence. |
| K-060 | Unknown expected alert count is an unknown denominator, not zero missing or complete coverage. | Partial export/range/pagination has an observed lower bound. Record retrieved count and unresolved expected total, obtain complete inventory before claiming 100% accounting; never substitute observed count for expected total. Blank source verdict/action fields are unprovided, not verified absence. |
