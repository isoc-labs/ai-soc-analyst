# Evidence discriminators — active supplement to original playbooks
Original analyst/playbooks retained byte-identically. Load this supplement with the indicated playbook. Requested evidence semantics, not asserted Stellar Cyber field names. All pivots read-only.
| Playbook | Observed minimum | Decisive next evidence | Reporting rule |
|---|---|---|---|
| PB-05 data transfer | Flow counters, direction, protocol | source file/object access, transaction completion, destination ownership, authorized transfer scope | Separate bytes, objects, successful delivery and unauthorized disclosure; don't label all traffic as stolen data. |
| PB-07 identity | Sign-in result, stable principal and session | IdP session and downstream resource audit, authorized work and device context | Authentication is not identity assurance; origin of credential unknown absent proof. |
| PB-08 remote movement | Connection or remote-management signature | target authentication, session and process linkage, approved change | Installation and connection do not prove use, execution or exploit; record partial target coverage. |
| PB-09/10 malware/process | File or process artifact | actual process, runtime behavior, file provenance, endpoint effects | Capability not automatically observed effect; legitimate filename not authorization. |
| PB-13 cloud | Actor, operation, resource and result | IAM grant/denial, independent resource state/access, workload principal, session and audit | Per-resource outcomes, partial success, least necessary recommendations; residual token and workload checks. |
For all: identify original event vs derived alert, preserve clocks, record counterevidence and exact source/query coverage. Where data missing, identify owner and decisive next check. Escalation decision must reconcile outcome and uncertainty. Never execute response.

## Targeted deployment, scanner and persistence contrast (K-038–041)
- Deployment: link exact management job/package, target host, approved change and time window to installer/process and service creation. Known parent alone is not approval. For scanner-like authentication failures, verify scanner inventory, owner, source identity, target scope and schedule. Recommend narrowly scoped tuning only after review and regression; no changes in this workflow.
- Credential access: distinguish store/key read, extraction, disclosure and reuse. Identify affected credentials only as supported; report potential exposure separately. Scope protective review to observed entities.
- Persistence: verify task definition/action, binary identity and signature, authorization, run history and observed effect independently. Creation alone establishes no execution or sustained access.
- Unresolved monitoring: give the exact missing discriminator, responsible role, time/target scope of next query, and evidence that would change priority or trigger escalation. Do not force a hidden source label.

## ROOK-derived control and coverage checks (K-046–049)
For firewall, WAF, VPC flow and third-party detection, record action and exact operation scope; evaluate malicious/authorized alternatives and broader outcomes independently. Workflow disposition is a source claim, not analyst verdict. For integration or telemetry gaps, verify enabled collection and actual coverage of the target, source and time window; health OK does not mean events collected. Request alternate permitted evidence where needed; do not assert no threat from uncollected data. Do not inherit numerical confidence as calibration.

## Evidence specificity and prioritization (K-050–055)
- Correlation: trace each source message to original record and field, separate duplicated normalized alerts and independent observations. A generic relation claim needs an exact scoped join or remains unverified.
- Cloud storage: distinguish object request, successful retrieval, quantity, recipient/destination, authorization and disclosure; do not infer compromise from volume or source title.
- Containers: inspect pod/resource identity, admission audit, actual runtime configuration, service account/approval, node-side telemetry and observed effect. Elevated privilege creates potential risk, not proof of escape.
- Log change: validate exact event, actor, authorized maintenance, forwarding and surviving coverage; intent and impact remain separate.
- Case prioritization: preserve tenant/case/alert/evidence identity; derive urgency from scoped observed and potential impact, asset criticality, exposure, coverage and action deadline. Queue-relative rank and vendor category/score do not replace verdict or effect.

## Pinned Traces follow-up (K-057–058)
Identity: distinguish service-ticket request and encryption context from proof of credential acquisition/cracking. NTLM logon does not by itself establish hash reuse. Check exact identity/session/target, approved context, baseline and corroborated credential access or misuse. Endpoint update and helpdesk maintenance: verify approved job, package/process/service identity and time window; a familiar host/destination or a failed-login summary does not prove approval. Monitor only with a bounded evidence question, owner, window and escalation criterion; a benign verified activity may receive scoped recurrence monitoring, and unresolved risk may need urgent escalation.
