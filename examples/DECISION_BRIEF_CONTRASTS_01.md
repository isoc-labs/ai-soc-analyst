# Decision brief contrasts — development writing examples 01
All examples are original project-authored prose; not approved customer reports, gold cases or actual executed actions. They supplement existing worked examples; no new synthetic source records or vendor narratives. Do not reuse case values or conclusions for another incident. Text below is the first substantive page content (not a rendered page). Same canonical facts and scope in KO/EN. Evidence IDs shown for traceability; actual customer copy can place IDs in notes, but not hide material limitations.

## 1. Actual public lab export comparison: API results are not incident impact
Basis: qualification 08 and comparison 09, exact CloudTrail aggregate checked against private ledger 09 in this execution. Published attack-range export, no supplied Alert/Case inventory, not a customer incident. Existing D-CASE INCONCLUSIVE/UNKNOWN/LOW; A-IAM P2 recommendation, not executed.

**Weak form (authored illustration):** "DeleteGroup: 50 errors, 85 successful events. Impact unknown. Check logs." This hides source scope, overstates API outcome, and provides no useful decision.

### KO — 표준 운영형
**IAM 그룹 삭제 요청 확인 — 비인가 변경 및 실제 피해 미확인**

연구용 CloudTrail 배포본 143행을 검토한 결과, 중복 8행을 제외한 고유 이벤트 135건 중 50건에서 실패 또는 거부가 기록됐고 85건에서는 오류가 기록되지 않았습니다. 오류가 기록되지 않은 요청은 API 성공 응답과 일치하지만 실제 그룹 삭제 상태나 변경 승인 여부를 확인한 것은 아닙니다. 따라서 비인가 삭제 및 서비스 접근 장애 여부는 아직 판정할 수 없습니다. 고객 환경의 Alert 자료가 아니라 과거 실습 로그에 대한 비교 분석입니다. [C-API-G-FAIL, C-API-G-NOERR, C-CASE-GAP]

**요청할 결정 — P2, IAM 담당 및 SOC:** 대상 계정의 변경 감사와 승인 이력을 실제 그룹 상태·후속 접근 기록에 대조하도록 담당자를 지정합니다. 다음 검토 시 대상별 API 결과, 상태, 승인 여부를 확인하거나 증거 미확보 사유를 기록합니다. 비인가 변경 또는 실제 접근 영향이 교차 확인되면 사고 대응 담당자에게 상향 보고합니다. 현재 실행된 대응은 없습니다. [A-IAM, Q-STATE, Q-APPROVAL]

### EN — operational standard
**IAM group deletion requests observed — unauthorized changes and actual impact unverified**

The research CloudTrail export contains 143 rows and 135 unique events after excluding eight duplicate rows. Fifty unique events record failure or rejection; 85 record no error. The latter are consistent with an API success response, but neither actual group state nor authorization has been verified. Unauthorized deletion and access disruption therefore remain undetermined. This is a historical lab-log comparison, not a customer alert inventory. [C-API-G-FAIL, C-API-G-NOERR, C-CASE-GAP]

**Decision requested — P2, IAM owner and SOC:** Assign the team to reconcile account-scoped change audit and approval with actual group state and subsequent access records. At the next review, document each target's API result, state and approval or explain the missing evidence. Escalate to incident response if unauthorized change or actual access impact is corroborated. No response was executed. [A-IAM, Q-STATE, Q-APPROVAL]

Analyst note: compare source errorCode and responseElements at event/request identity. All 135 unique records have null responseElements; use service-specific semantics. Trace both cohort summaries to their member observations and original export lines. Q-STATE and Q-APPROVAL are NOT_PERFORMED with null counts; do not assert absence of unauthorized changes. No approved due time; next review is a suggested checkpoint.

## 2. Fictional positive example: actual local effect requires immediate escalation
Basis: existing SYN-FS-04 (R1/R2/R3, C1–C3, D-CASE and D-AL1 TP/SUCCESS_CONFIRMED/HIGH; A1 P1). Finite authored fictional evidence, not a real environment.

**Weak form (authored illustration):** "Encryption alert detected. Overall impact unknown, monitor until further confirmation." Hides confirmed effect and delays escalation.

### KO — 핵심 요약형
**HOST-A 비인가 파일 암호화 확인 — 긴급 사고 대응 필요**

동일 프로세스의 파일 쓰기 기록과 무결성 기록을 대조한 결과 지정 업무 파일 3개가 읽을 수 없는 암호화 상태로 변경됐으며, 자산 담당자는 해당 작업에 대한 승인이 없었음을 확인했습니다. 해당 호스트에서 실제 비인가 암호화 영향이 확인됐습니다(TP, 높은 확신도). 다만 다른 호스트 확산, 정보 유출, 백업 복구 가능성 및 전체 서비스 영향은 조사하지 못했습니다. [C1–C3]

**지금 필요한 결정 — P1, ENDPOINT_IR:** 긴급 대응 검토와 증거 보존을 승인하고 대상 호스트의 격리 필요성 및 서비스 의존성을 평가합니다. 이미 확인된 비인가 암호화가 즉시 상향 보고 조건에 해당하므로 전체 피해 조사가 끝날 때까지 기다리지 않습니다. 격리는 승인·업무 영향 검토 후 권한 있는 대응자가 수행할 권고입니다. 완료 확인은 영향 파일·호스트 범위, 보존 증거, 승인된 격리 상태 및 복구 시험 결과입니다. 대응 실행 여부는 미확인입니다(이 예시에서는 미실행). [A1]

### EN — executive brief
**Unauthorized file encryption confirmed on HOST-A — urgent incident response required**

The process and integrity records show that the same process changed three designated business files into an unreadable encrypted state. The asset owner confirmed the work was not authorized. Unauthorized encryption is confirmed on this host (TP, high confidence). Wider spread, data disclosure, backup recovery feasibility and overall service impact have not been assessed. [C1–C3]

**Decision now — P1, ENDPOINT_IR:** Authorize urgent IR review and evidence preservation, including an assessment of isolation and service dependencies for this host. The confirmed unauthorized encryption already meets the escalation criterion; do not wait for full scoping. Isolation is a recommendation for an authorized responder following approval and business-impact review. Closure requires affected file/host inventory, evidence retention, approved containment state and recovery-test results. No response is executed in this fictional exercise. [A1]

Analyst note: O1–O3 support the scoped effect and lack of approval; Q-GAP is not performed. There is no basis to assert ransomware family, whole-host encryption, confirmed disclosure or recovery. Disruption risk assessment is a proposed approval prerequisite, not an observation.

## 3. Fictional blocked request: scoped control result, not global closure
Basis: existing SYN-FS-07 (R1/R2/R3, C1–C3; TP/BLOCKED_OBSERVED/HIGH, A1 P2).

**Weak form (authored illustration):** "WAF blocked attack; no further action needed." Overgeneralizes from one verified request.

### KO — 표준 운영형
**비인가 요청 1건 차단 확인 — 연관 세션 추가 조사 필요**

요청의 권한 범위와 WAF 차단 기록을 대조하고 게이트웨이 추적을 확인한 결과, 해당 요청은 허용 범위를 벗어났으며 백엔드에 전달되지 않았습니다. 이 요청의 비인가 시도와 차단 결과는 확인됐지만 다른 요청의 결과나 전체 서비스의 침해 여부는 아직 확인되지 않았습니다. [C1–C3]

**요청할 결정 — P2, WEB_SECURITY:** 앱 담당자와 관련 요청·세션의 실제 결과 및 접근 정책을 확인하도록 조사 담당자를 지정합니다. 다음 검토에서는 관련 요청의 범위와 애플리케이션 측 처리 결과를 기록합니다. 연관된 비인가 요청의 성공 또는 실제 서비스 영향이 확인되면 상향 보고합니다. 현재 차단만으로 사고 전체를 종결하거나 추가 차단을 실행하지 않습니다. [A1]

### EN — operational standard
**One unauthorized request blocked — review associated sessions**

The granted access scope, WAF denial and gateway trace establish that this specific unauthorized request did not reach the backend. Its attempted access and block are confirmed; other request outcomes and compromise of the overall service remain unknown. [C1–C3]

**Decision requested — P2, WEB_SECURITY:** Assign the application and web-security owners to verify related requests, sessions and access policy. At the next review, document the scope and application-side outcomes. Escalate if a related unauthorized request succeeded or service impact is verified. Do not close the entire incident or execute additional blocking based only on this result. [A1]

Analyst note: O1–O3 confirm the exact scoped operation, not global containment. Related request/session history Q-GAP remains unperformed; if unavailable, record why and seek authorized application audit as appropriate. No invented fixed SLA or performed search.
