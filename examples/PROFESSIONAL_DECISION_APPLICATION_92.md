# Professional decision application — §92
Development writing and reasoning walkthrough, not independent incident adjudication, a replacement report, a live investigation or held-out answer. Reuses existing A/B/C and canonical ledger; no new template, raw corpus or evidence. Source articles are reference-only; no source text, pictures or restricted records republished.

## 1. Transfer professional practice into a report decision
Reviewed 2026-12-16 KST, actual public article sections:
- [Cloudflare Thanksgiving 2023 security incident](https://blog.cloudflare.com/thanksgiving-2023-security-incident/), published 2024-02-01 (2023 incident): opening, remediation and account of repository access. The company describes internal compromise and no customer/service impact; repository downloads to an internal server were reported while onward exfiltration was not established. It nevertheless adopted a precautionary risk assumption. Report the difference between documented activity, unresolved disclosure and risk-based response. Its account of third-party review is attributed, not our independent evidence.
- [Mandiant BRICKSTORM investigation](https://cloud.google.com/blog/topics/threat-intelligence/brickstorm-espionage-campaign), page date 2025-09-24 (earlier project register lists 09-25): initial-access section describes retention limits and evidence gaps. State what missing coverage prevents concluding and select a relevant authorized alternative source. Do not turn a suspected initial vector into a known cause.
- [Microsoft incident response overview](https://learn.microsoft.com/en-us/security/operations/incident-response-overview), response practices: prioritize consequential investigation, avoid evidence destruction and consider business disruption, approval and role coordination.

These are direct applications of existing K-061–063 and report-first guidance, not three new incidents in an accuracy denominator.

### Source-attributed writing contrast
Weak authored example: “Source code was stolen, but customers are safe; incident closed.”
Better B lead (author-created paraphrase): “Cloudflare reported unauthorized internal access and repository downloads. It could not establish onward exfiltration, but treated possible disclosure as a remediation priority. Its published assessment distinguished internal effects from customer/service impact. This study has not reviewed the original telemetry or independently established closure.”

Decision lesson: act on substantiated or serious potential harm without changing a potential outcome into confirmed loss. Keep authorization, actual effect, business scope, response execution/effectiveness and reviewer provenance separate. In a current Stellar Case, obtain exact actor/object/session and independent destination or delivery evidence; identify service/data owner and incident lead, verify scope and approval, escalate material suspected harm without claiming response already occurred.

## 2. Apply to the actual retained GWS report (B, existing §90 candidate)
Reopened exact private review archive and ledger (hash receipt matched). Read actual Korean B DOCX text and both ledger views. The existing lead separates unknown compromise and forwarding projections correctly, but the generic title does not name the material behavior, and actionable completion and escalation are deferred to later sections. Proposed authored first-page manuscript below; not a rendered Office revision. Source: evaluation/GWS_COMPARATIVE_REPORT_90.md, pinned public development export. Historical log study, not a customer incident. All eight claims and two actions remain in the canonical ledger and technical report. Use these short leads to improve decision value, never as substitute facts.

**B — KO**

### 외부 메일 전달 설정·파일 공유 변경 관측 — 비인가 유출 여부 미확인
과거 공개 로그에서 외부 전달 설정 3개 그룹과 파일 공개 범위 변경 후 별도 다운로드가 확인됩니다. 두 감사 로그에 나타난 전달 설정 기록 6개는 실제 메일 전달 6건을 뜻하지 않습니다. 로그인과 OAuth 기록도 하나의 공격 과정으로 확정할 수 없습니다. 실제 유출 및 업무 승인 여부는 미확인입니다. Alert 목록은 제공되지 않았으며 고객 환경 피해를 판정한 결과가 아닙니다. [C-SCOPE, C-FORWARD, C-DRIVE, C-RELATION, C-GAP]

**요청할 결정(P2, 권고·미실행):** SOC의 계정·권한 담당은 행위자와 세션, 클라이언트 권한 및 승인 목적을 대조하고, 클라우드 데이터 담당은 실제 메일 전달·파일 접근·수신자·업무 승인을 확인합니다. 완료 시 세션·권한 상태와 실제 전달·접근·승인·영향 또는 미확인 항목을 기록합니다. 실제 운영에서 중대한 피해나 유출이 의심되면 상향 보고합니다. [A-IDENTITY, A-DATA]

**B — EN**

### External forwarding configuration and file-sharing changes observed — unauthorized disclosure unverified
Historical public logs show three external forwarding configuration groups and a file-sharing scope change followed by a separate download. Six forwarding records across two audit applications do not establish six message deliveries. The login and OAuth records do not establish a single attack chain. Actual disclosure and business authorization remain unknown. No Alert inventory was supplied; this is not a determination of customer impact. [C-SCOPE, C-FORWARD, C-DRIVE, C-RELATION, C-GAP]

**Decision requested (P2, recommended, not executed):** Assign SOC identity owners to reconcile actor/session, client grants and approved purpose, and cloud data owners to verify actual delivery, object access, recipient and approval. Record session/grant state, actual delivery/access, authorization and impact or explicit gaps. Escalate suspected material harm or disclosure in actual operations. [A-IDENTITY, A-DATA]

## 3. Analyst reasoning handoff (C; same facts)
| Reader question | Actual selected source evidence | Discriminator / decision limit |
|---|---|---|
| Was access unauthorized? | O-01–04: distinct login pairs and challenge/verification; O-14–15: different OAuth clients | Link authenticated session, grants, expected access and approval; passed authentication does not establish approval |
| Was mail disclosed? | O-05–10: three matched configuration groups, two application projections | Actual message delivery/recipient and authorization; configuration does not establish delivery |
| Was data stolen? | O-11–13: same document/actor, two ACL elements in one activity, separate later download | Actual access/recipient, approved sharing, sensitivity and transfer effect; missing size cannot support bytes lost |
| Is this one incident? | C-RELATION and distinct source identities; O-SCOPE shows source-only coverage | Exact session/operation linkage absent; preserve alternatives and unknown Alert total |

A executive compression: “Public historical logs show data-access and configuration risks, not verified customer loss. Assign identity and data owners to verify authorization and actual effect; escalate suspected material harm in live operations.” In a real customer incident, substitute verified current business scope, not these lab facts.

No changes to the frozen GWS ledger, original report files, source observations, canonical case decision (INCONCLUSIVE/UNKNOWN/LOW), action roles/priorities or response state. Do not carry these conclusions into a new Case. Comparison is an author editorial review, not an independent reader result. Full render of the proposed manuscript and human acceptance remain pending.
