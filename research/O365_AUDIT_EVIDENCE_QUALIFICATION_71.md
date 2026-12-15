# Microsoft 365 audit evidence qualification — 71

Purpose: resolve actor attribution, event counting, download versus disclosure, and investigation completeness gaps encountered in PoC report content. Public development source, not tenant evidence or independent heldout gold.

## Source and qualification
- Splunk Attack Data, pinned revision `b9dd4333b240f17a61eebbb5dc0c1ff3c66f2237`, path `datasets/attack_techniques/T1567/o365_sus_file_activity/o365_sus_file_activity.log`. [Pinned LFS pointer](https://raw.githubusercontent.com/splunk/attack_data/b9dd4333b240f17a61eebbb5dc0c1ff3c66f2237/datasets/attack_techniques/T1567/o365_sus_file_activity/o365_sus_file_activity.log). Actual media bytes acquired, 503182 bytes, SHA-256 84cadf859c9cb840d348faa598b81f8a664e0061c5854f727ff10f1540c5b4f2; size and publisher LFS hash matched. Existing same-revision Apache-2.0 LICENSE bytes rehashed and matched qualification 08. Folder data.yml lookup returned 404; generation and collection provenance not independently established. No redistribution of raw records.
- [Splunk detection reference](https://research.splunk.com/cloud/06b23921-bfe2-4576-89dd-616f06e129da/), updated 2026-05-13: download anomaly, OneDrive sync is a known false-positive context. Not the Stellar rule definition, its threshold, or independent incident truth.
- [Microsoft Management Activity API schema](https://learn.microsoft.com/en-us/office/office-365-management-api/office-365-management-activity-api-schema#security-and-compliance-alerts-schema), [audit activities](https://learn.microsoft.com/en-us/purview/audit-log-activities), [sharing audit](https://learn.microsoft.com/en-us/purview/audit-log-sharing), reviewed 2026-12-15. Documentation is semantic reference, not evidence of a tenant event.

## Actual full-file examination
246/246 JSONL rows parsed, all SharePoint, RecordType 6, one OrganizationId, no missing Id. 182 distinct event-ID groups; 121 singletons, 58 groups of two, 3 groups of three. No identical raw or canonical JSON duplicates. 61 repeated-ID groups contain conflicting payloads (64 excess rows over distinct IDs), so do not call the 64 excess rows duplicates or silently choose a representative. Within each repeated group the operation, organization, object and workload agree, but UserId and AppAccessContext differ in all 61 groups, ClientIP, ApplicationDisplayName, UserAgent and ZipFileName in 58, CreationTime in three. Conflict cause unknown.

| Operation | Physical rows | ID groups with consensus operation | Groups with conflicting payloads |
|---|---:|---:|---:|
| FileDownloaded | 116 | 58 | 58 |
| FileSyncDownloadedFull | 66 | 66 | 0 |
| FileAccessed | 64 | 58 | 3 |
| Total | 246 | 182 | 61 |

All 246 rows omit ResultStatus; no TargetUserOrGroupName supplied. ObjectId is present in every row. The FileDownloaded and FileSyncDownloadedFull records distinguish download and sync operations; do not merge those with file access. Do not equate file-size metadata, sync-byte fields, ZIP members, or grouped records to verified bytes disclosed externally. Do not infer user/recipient counts by choosing the first conflicting row. Preserve all physical row positions, group identity, field disagreement, and source provenance in private analysis. Operation-consensus group counts are not confirmed unique real actions or compromised accounts. No independent endpoint, destination, authorization, or recipient evidence acquired.

## Report decision rules
1. In SecurityComplianceAlerts (RecordType 40), UserId/UserKey are service markers; obtain AlertId, Operation, AlertEntityId, EntityType and Data from the actual record. AlertTriggered, AlertEntityGenerated and AlertUpdated are different record roles. Multiple entity events can belong to one alert. A normalized displayed service marker is a clue only until raw RecordType is established. Do not report it as a human attacker, affected user, or containment target.
2. Match tenant/OrganizationId, source Id and original time, then relevant alert/entity references; retrieve underlying workload events separately. Preserve conflict variants. Admit agreed fields only at their supported grain; ambiguous actor, time, client, or authorization remains unknown.
3. Distinguish file access, download/sync, sharing invitation, permissions granted, link use and actual transfer. Invitation creation alone grants no access. A resource access or download can be authorized, and a recipient may differ from the initiating actor. Verify approved business context, device/session, actual destination, objects and sensitivity, and evidence of disclosure separately. Missing ResultStatus is not failure or success; workload-specific operation semantics matter.
4. For a customer report: state observed operation and unresolved actor/impact; prioritize authorized SOC/cloud/data-owner verification; escalate suspected material harm without waiting for complete scope. Do not say a breach succeeded or that no data was lost merely from alert title or unavailable original query.

Applied to existing evidence discriminator playbook; not a new template or collector. The public source has been exposed during development and has conflicting identities, no independent adjudication, and no verified linkage to the PoC. Do not admit as blind heldout. Live PoC original-source query remained unavailable this batch. No new PoC verdict, source match, response, or release approval.
