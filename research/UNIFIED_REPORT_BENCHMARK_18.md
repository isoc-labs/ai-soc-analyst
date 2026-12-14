# 통합 보안 보고 체계 비교 조사 — 18
2026-12-14 KST. 사용자 피드백: 이전 보고서는 전문 보고서 수준에 미달하며 내용 파악이 어렵다. 기존 31개 사고/캠페인/보고서(DFIR 20개 포함), 7개 지침/복합 자료, 별도 정기보고 연구 등록부를 폐기하거나 반복 계수하지 않는다. 이번에는 기존 등록부 및 공개된 서로 다른 독자·목적별 대표 문서의 실제 내용과 형식을 재검토했다. 아래 14개 문서는 신규 14개 독립 데이터가 아니라 재검토 및 추가 자료의 합계이다. 비공개 고객 납품본까지 전수 확보한 것은 아니다. 참고용으로 정보 구조와 독자 과제를 추출했으며 경쟁사 원문, 이미지, 표본 공격 데이터는 재배포하지 않는다.

| 범주 | 문서 및 공식 출처 | 직접 확인 범위 | 적용할 구조 |
|---|---|---|---|
| MDR 사고 고객 제출 | [Rapid7 MDR Incident Report](https://www.rapid7.com/globalassets/docs/managedservices/mdr-incident-report.pdf), 14p | 목차 및 p4/7/9 실제 PDF 화면, 요약·사고 경과·권고·연관 탐지 | 서술형 사고 개요, 대응과 개선 분리, 경보·자산·IOC 부록 |
| 침해 여부 평가 | [Rapid7 Compromise Assessment](https://www.rapid7.com/globalassets/docs/managedservices/rapid7-mdr---example-compromise-assessment-report.html) | 평가 범위, 데이터 종류, 결론과 고객 검토 요청 | 침해 확인/미확인과 위험한 운영 관행 구별, 범위가 있어야 부재 판단 |
| 사고 설명·시각화 | [Microsoft DART Cyberattack Series 8](https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/bade/documents/products-and-services/en-us/security/cyberattacks-series-report-q3-final.pdf), 6p | p1/3/5 실제 PDF 화면, 기술 분석·대응 결과·예방 권고 | 결론 먼저, 사건 흐름과 조사 흐름 분리, 행위 맥락과 보호 개선 |
| 실제 IR 공개 사례 | [Microsoft third-party trust investigation](https://www.microsoft.com/en-us/security/blog/2026/05/12/undermining-the-trust-boundary-investigating-a-stealthy-intrusion-through-third-party-compromise/) | 초기 접근 불확실성, 신뢰 경계, 타임라인 | 정상 관리 도구/실제 악용을 구분, 확인된 관계만 표시 |
| 기술·위협 분석 | [Palo Alto Unit 42](https://unit42.paloaltonetworks.com/muddled-libra-ops-playbook/) | 실제 IR에서 발견한 VM 관련 executive summary, 관측·귀속 확신도 | 관측 활동과 공격자 귀속 분리, 확신 근거 |
| DFIR | [The DFIR Report RDP case](https://thedfirreport.com/2025/06/30/hide-your-rdp-password-spray-leads-to-ransomhub-deployment/) | 핵심 발견, 사고 개요, 분석 항목, 타임라인·IOC 목차 | 구체적인 접근·행위·결과와 기술 증거, 필요한 경우 전술별 구분 |
| 기업 공개 사고 보고 | [Cloudflare Thanksgiving incident](https://blog.cloudflare.com/thanksgiving-2023-security-incident/) | 대응 효과, 독립 검토 주장, 결론 및 IOC | 실제 고객 영향과 내부 침해 범위 별도, 대응 완료/검증 구분 |
| CSIRT 상황보고 | [ACSC Cyber Incident Response Plan](https://www.cyber.gov.au/sites/default/files/2023-03/ACSC%20Cyber%20Incident%20Response%20Plan%20Guidance_A4.pdf) | Appendix D p37 실제 PDF 화면 | 상태/범위/업무 영향/지원 필요/조치/다음 업데이트 |
| 경영진/CISO | [NCSC communicating clearly](https://www.ncsc.gov.uk/guidance/board-level-cyber-discussions-communicating-clearly) | 경영 의사결정, 핵심 위험·업무 맥락·책임, 간결한 전달 | 첫 페이지 판단·의사결정 요청, 기술 자료 후순위 |
| SOC 월간 | [Sophos MDR monthly reports](https://docs.sophos.com/central/customer/help/en-us/ManageYourProducts/MDR/MDRReports/monthly/index.html) | 실제 보고 화면 설명, 탐지 분류, 기간 비교, 대응/소통 | 탐지·Case·사고·대응의 다른 단위 구별, 기간/분모 있는 추세 |
| 경영진 위협 동향 | [Mandiant M-Trends 2026 Executive](https://cloud.google.com/security/resources/m-trends-executive-edition?hl=ko) | 서문, 조사 모집단·기간, 핵심 지표 | 분석된 집단/기간이 있는 지표와 사업 의사결정 연결 |
| 보안 조직 연간 | [University of Toronto Annual Report 2024–25](https://security.utoronto.ca/about/cyberstrategy/annual-report-2025/) | 전략 목표별 실제 활동/성과 및 다음 중점 | 장기 보고는 목표·성과·잔여 위험·개선 투자로 구성 |
| 국내 대응 기관 | [KISA 침해사고 원인분석 및 재발방지](https://www.kisa.or.kr/1020301) | 공식 지원 절차 설명, 실제 납품 양식은 아님 | 침투경로·원인 제거·재발방지를 조사 결과와 연결 |
| 계정 침해 조사 지침 | [Microsoft identity IR SOP](https://learn.microsoft.com/en-us/defender-xdr/sop-documentation-template) | 공개로 표시된 triage, 승인/업무 의존성, 영향 및 조치 부분; 일부 접근 제한 안내 | 계정 사용·인증·승인·서비스 의존성 별도 판단 |

기존 Rapid7 Elite 월간 HTML 및 ACSC practitioner HTML은 직접 열기 실패; 전자는 이전 조사 기록/검색 색인만 참고, 후자는 직접 열린 PDF 상황보고 양식으로 대체. KISA PDF 직접 열기 실패, 공개 업무 설명만 채택. 공개 양식 및 보고서 대표 범주의 비교이지 모든 경쟁사 비공개 자료에 대한 전수 검증 또는 상대적 품질 순위가 아니다. 본 연구의 목적은 더 많은 문헌 수가 아니라 기존 표준의 구현 실패 수정이다.

## 통합 결과
1. CISO/경영진: 상태·현재 위험·사업 영향·책임 및 결정 요청, 차기 업데이트. 도구/원장 목록을 앞에 두지 않는다.
2. 고객 보안 담당: 의미 있는 사건 설명, 검증된 영향, 주요 발견과 화면 증거, 조치 및 완료 조건.
3. SOC 분석가: 시간축/식별자/실제 결과, 대안 가설, 원본 근거, Alert 전수 및 조회 범위, IOC. 긴 식별자와 해시는 사적 원장/기술 부록.
4. 단일 사실 → 편집된 보고서 모델 → 독자별 표현(A/B/C). 새 스타일/템플릿/소프트웨어 제품 추가 아님.
5. 상황 진행 중 보고와 종결 후 보고를 구분; 실제 확인하지 않은 원인, 공격 성공, 피해 또는 조치 효과를 창작하지 않음. 주기 보고는 실제 기간·분모·운영 성과·잔여 위험·개선 요청 중심.
6. 사용자 승인된 실제 샘플을 기준으로 기존 생성기에 반영하고 재현성 확인. 같은 사용자에게 아직 미승인인 보고서 수를 늘려 제시하지 않는다.
