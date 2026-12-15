# Google Workspace source evidence qualification — §89
Development-only, not independently adjudicated held-out data. Acquired and parsed the actual public source on 2026-12-16 KST, not merely the README. Source: [Invictus IR gws_dataset](https://github.com/invictus-ir/gws_dataset/tree/17ba0495f1e61db8b66c5b6ba484d22514a080f7), revision 17ba0495f1e61db8b66c5b6ba484d22514a080f7. LICENSE at that revision is MIT, copyright 2022 Invictus Incident Response. README describes ALFA-collected audit data containing attacks; no row-level adjudication, business authorization, complete incident inventory or scenario split supplied by the reviewed source. Do not redistribute raw identities, IPs, URLs, object titles, application grants or payloads in project Git. No external enrichment or active interaction with listed systems. Development-only even if separate lineage from previously inspected Splunk, GUIDE and synthetic traces; no claim of proven absence of cross-corpus overlap.

| Original file | Physical activity rows | Event elements | SHA-256 |
|---|---:|---:|---|
| admin.json | 206 | 210 | 712f034748e410423cce8b3f4a9d70796b1cca0279c44e5410cb91df1ac8c789 |
| calendar.json | 8 | 16 | 3db9faa428c13055fea892d871f3a0c0bb0c5d202ece7758f9d973cec632c621 |
| drive.json | 30 | 61 | 4c9ed7083616f375d9bdc656002b164fc92bb44dc5a2ab1887e75cb75f3c42e1 |
| groups_enterprise.json | 4 | 7 | dd9780d28a6404ac0c824b584f9edb9534109590cac83c9497aa124d58181ae3 |
| login.json | 71 | 71 | fa4235eb77ae68b59077998c44a1c427c0636c5045a1828451ebad61ae9a7c3c |
| token.json | 9668 | 9668 | 7cb025014fa3bf4794c1f6c2294396117e64bc5a982ba23c83a34a9f79a1f9c2 |
| user_accounts.json | 6 | 6 | bd1225e63d3f15671c47e14bfb44c96854b2c1aff822ae313021782d129a91d8 |
| Total | 9993 | 10039 | — |

One customer identifier group. Source event time range 2022-02-17 through 2022-08-15 UTC, not current customer activity. 21 physical activities have multiple event elements. 9981 scoped identity groups using the four supplied identity fields, not 9981 independent incidents. Twelve repeated identity groups each have distinct payloads: same actor and paired login_success plus login_verification (11) or login_challenge (1). Preserve both elements and their record locations, not first/last wins; do not call different complementary elements contradictory by default. Six cross-application same customer/time/qualifier groups have matching actor and event arrays across login and user_accounts: external forwarding (3), password edits (2), second-factor enrollment (1). Possible overlapping audit projections, not six more independent corroborations. Neither grouping proves complete global deduplication.

## Actual contrasts that change report conclusions
- 46 login_success elements, 45 is_suspicious=false and one true; five failure elements, eleven login_verification elements marked passed and second-factor true, one login_challenge passed. Success is an observed authentication event, not proof of approved human activity or compromise. Challenge success neither proves authorization nor excludes session theft. Check identity context, credential/session linkage, expected access and approved changes before verdict.
- External email forwarding appears in both applications for the three matched groups. This is configuration evidence; actual forwarded content, recipients beyond the configured destination, delivery, business approval and harm require separate message trace and authorization evidence.
- One Drive download matches two earlier same-actor same-document ACL event elements, both in one earlier activity identity (change_document_visibility and change_document_access_scope, private to people_with_link, external visibility change). Download is a separate activity, with IP present but no recognized size field. This establishes observed access-scope change and download in the published records, not proof of external recipient, transferred bytes, unauthorized disclosure or malicious intent. Alternative approved collaboration must remain open until evidence resolves it.
- Token data has 9650 authorize and 18 revoke elements. Counts are grant/revocation observations, not unique applications, sessions, compromised accounts or attacks. Permission grant is not API execution; scope, client identity, actor, current grant state, approved purpose and actual workload access are distinct checks.
- Admin investigation queries (137 elements) and Alert Center views (40 elements) are administrative observation activity, not attack counts. Record role-assignment/API-access observations as changes, separate from authorization by business owner and observed use.

## Method and qualification
Use `python3 research/tools/audit_gws_source.py /private/pinned/source` and `cd research/tools && python3 -m unittest -v test_audit_gws_source`. Actual 7-file parse, exact aggregate assertions and repeated run byte equality passed. Aggregate SHA256 e0a5a90e2f282bedfeb2d276d6ded6b23bb06494fbc2b6fc7f483681eb492272. One synthetic regression method passed, including multiple event elements, matching cross-app identity, related download, and mismatched source app rejection. The parser emits aggregates only, no source identity values. It is a bounded published-export inspection, not a live collector or deduplication/adjudication engine. Source raw data retained privately; no real case labels or alert inventory available. No report-render, blind evaluation, independent reviewer, accuracy score or release claim.

Current official event/field semantics checked 2026-12-16:
- https://developers.google.com/workspace/admin/reports/reference/rest/v1/activities/list
- https://developers.google.com/workspace/admin/reports/v1/appendix/activity/login
- https://developers.google.com/workspace/admin/reports/v1/appendix/activity/user-accounts
- https://developers.google.com/workspace/admin/reports/v1/appendix/activity/drive
- https://developers.google.com/workspace/admin/reports/v1/appendix/activity/token
Current documentation may differ from 2022 exports; preserve observed fields rather than backfill new schema.

Next: create actual same-source comparative Facts Ledger and B/C report using selected original groups, with A decision brief, explicit source-only scope and unknown authorization/disclosure. Use neutral labels for identities with privately retained exact joins. For independent evaluation keep analyst-visible source facts separate from task answers and independently adjudicate; this already inspected corpus remains development-only.
