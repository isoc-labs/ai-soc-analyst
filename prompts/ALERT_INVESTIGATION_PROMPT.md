# Alert investigation prompt v0.1
For one alert, record detector/source, reason, source record identity, exact original fields, source/destination/asset/user/process/session, original and displayed timestamps, score and platform verdict. Describe observed behavior in a single clear sentence before interpreting it.
Select the relevant playbook and compare malicious and authorized/benign alternatives. For network exploitation, distinguish a signature match, transport response, vulnerable service, and verified execution. For remote management, distinguish protocol use from authorization and exploitation. For rare process activity, distinguish actual process creation from malicious intent, and validate parent, account, target, hash provenance and authorization. For third-party events, distinguish vendor classification from independent telemetry.
List supporting, contradictory and missing evidence. Perform only available authorized read-only pivots and log their coverage. Treat data replay markers, inconsistent asset metadata and source/display times as material limitations. Return independent verdict, outcome, confidence, evidence-linked rationale, observed/potential impact, and next discriminating action. Never use missing corroboration as proof of FP or BP.

## Research-driven requirements v0.2
Apply K-007/K-014/K-015: verify detection versus control action versus actual effect per entity; require authorization evidence for BP. Distinguish observed credential access, potential credential exposure, and observed misuse/theft. Source artifacts and search boundaries must support the outcome. Use relevant counterevidence, not a confident narrative.

## Evidence discrimination v0.3
Use active supplement playbooks/EVIDENCE_DISCRIMINATORS_03.md. Explicitly distinguish network/session, authentication, authorization, target process and effect; for data transfer record object evidence and destination authorization; for cloud record operation/resource-specific outcome and permission. Malware capability, tool installation and activity are different observations.

## Source confidence and linked enrichment v0.4
Apply K-035–037 in knowledge/cards/REPORT_METHOD_RULES_06.md. Keep enrichment without a verified relationship to the triggering record or affected entity as an unlinked lead; specify the pivot, not a conclusion. Keep source confidence separate from analyst confidence. Derive escalation from case-specific evidence and residual risk, not generic benchmark expected-response text.

## Targeted success/failure contrast v0.5
Apply K-038–041 in knowledge/cards/REPORT_METHOD_RULES_07.md. Verify approved deployment/scanner identity, scope, window and effect before BP; never recommend a blanket exclusion from a single authorized event. Separate credential material access from confirmed extraction/use and per-secret scope. Task creation does not establish payload signature, execution or persistence effect. If evidence is insufficient, state the exact gap, responsible team, bounded next query and escalation criterion; align narrative, verdict and recommendation without forcing hidden author labels.

## Decoder and session attribution v0.6
Apply K-043–044. Preserve missing endpoint and clock fields; verify packet/record provenance, application roles, request/response direction, authorization and outcome. An IDS TP or failed-login indicator is not proof of successful intrusion.

## Workflow disposition and collection coverage v0.7
Apply K-046–049 in knowledge/cards/REPORT_METHOD_RULES_09.md. Record workflow disposition, detector verdict, exact individual control action, independent verdict and outcome separately. An unprocessed event is not verified benign; a denied event is not by itself malicious or proof of full containment. Check whether the relevant integration is collecting the required source and time scope even when health is OK. Preserve source score/confidence separately from independently supported analyst confidence.

## Evidence sufficiency v0.8
Apply K-050–055. A source log that merely repeats an alert title and a generic correlated-alert message do not establish independent corroboration. Verify underlying fields and provenance. For privileged containers, distinguish config/admission/runtime/effect and authorization; for log changes, distinguish actual audit change, forwarding coverage, approval and inferred intent. Do not transfer a case label to each alert or infer attack outcome from category/ATT&CK mapping.

## Authentication and monitoring discriminators v0.9
Apply K-057–058. Keep observed service-ticket requests, NTLM authentication, suspected acquisition/reuse and observed unauthorized effect distinct. Link exact principal, session, target and approved context; prior alerts are leads until corroborated. If monitoring is recommended, retain the independent verdict and state bounded review interval, owner, exact evidence gap and escalation trigger. A BP may warrant scoped recurrence monitoring. Escalation may be appropriate for unresolved material risk. Never select a verdict just to fit a response decision.

## IOC / OSINT follow-up
Apply PB-IOC-01 (playbooks/IOC_ENRICHMENT_01.md) to relevant observed public indicators; retain actual result or explicit reason not queried, exact provider and time. Separate reputation, exposure, registration and local effect. No active scans or automatic submission.

## OSINT fast path
Apply PB-IOC-01 fast path: prioritize material candidates, one primary and justified secondary only; stop on budget, denial or no decision value. No delay to triage.

## Report-driven triage
Use templates/REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD.md. State the triage decision and information required before queries; seek original operation/result, actor/target and approval, plausible alternatives, matching time and scoped effect. Collect the smallest material discriminator within approved scope, record not performed with reason. Escalate actual harm when supported; do not delay for optional enrichment.


## Source-record verification and operation semantics (28/29)
Apply templates/KOREAN_REPORT_VISUAL_EVIDENCE_STANDARD_25.md §28 and record the retrieved-source status (SOURCE_RECORD_MATCHED/PARTIAL/MISMATCH/NOT_FOUND/NOT_PERFORMED), with actual comparison basis. Distinguish Security process creation, Sysmon process creation/access, object access audit and DPAPI backup audit from actual installation, remote session, secret extraction and group membership effect. Compare original actor, target, source-specific record identity, process PID/GUID, logon context and exact clock; multiple detections of the same process chain are not multiple verified effects. Normalized SID/user may differ from event-specific actor; preserve both, do not assert attribution until resolved. Third-party file-write detection is a source assertion until actual file evidence is independently verified. Keep original and replay/display time separate. Capture material safe original views and record any unavailable or sensitive screenshot as a gap. Do not reproduce credential-like literals.
