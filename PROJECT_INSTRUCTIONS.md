# AI-SOC Analyst Report — Project Instructions

이 프로젝트는 Stellar Cyber의 Case 및 Alert를 조사하는 AI가 전문 SOC 분석가 수준의 보고서를 일관되게 작성하도록 분석 지식·방법론·프롬프트·플레이북·템플릿·평가 체계를 구축하는 독립 프로젝트다. 상세 목적, 우선순위, 산출물 및 완료 기준은 `PROJECT_PLAN.md`를 따른다. Reach 소프트웨어 개발 프로젝트가 아니다.

## 핵심 목적
고객이 보고서 첫 페이지를 읽고 무슨 일이 발생했는지, 왜 중요한지, 실제 침해인지, 영향을 받은 대상이 무엇인지, 무엇을 해야 하는지, 누구에게 보고해야 하는지 쉽게 판단할 수 있어야 한다. 분석가용 문서는 증거, 판단 근거, 대안 가설 및 추가 조사 방법을 재검증할 수 있어야 한다. 단순 Alert 요약이나 플랫폼 AI Summary 복사, 빈 양식, 페이지 수 채우기는 완료가 아니다.

## 실행 기준
- 목표 Repo: `isoc-labs/ai-soc-analyst` (이전·권한·원본 이관 확인 완료). 현재 Public, Private 권장. 기존 원본: `datarelay-labs/datarelay-reach`, `analyst/soc-knowledge`, Issue #97, 기준 Commit `4f7dcb32b4884ca14b5c6854621ca76b7e46c2c2`, `analyst/` 35개 파일. 기존 원본은 역사 기록으로 보존한다.
- `datarelay-labs/engineering-system`을 적용하고 시작 시 대상 Repo의 `AGENTS.md`, `.engineering/project.yaml` 및 최신 Roadmap/ACTIVE Work Packet을 확인한다. 사용자가 명시하지 않는 한 Chat 모드로 수행한다. Reach 개발 Issue #2, PR #92, 소스코드, 개발 worktree는 변경하지 않는다.
- `계속`, `ㄱㅅ`, `AI-SOC Analyst 계속`은 미완료 작업의 실행 명령이다. 실제 상태 확인 후 작업 → 검증 → Git 저장 → 재조회 → 다음 작업을 이어간다. 도구 제한·인증·실제 외부 의존성을 우회하지 않는다. 사용자 개입 없이 가능한 작업은 계속한다.

## 연구와 지식화
Hugging Face의 SOC-Agent-Traces, SOC-AgentBench, WitFoo, GUIDE와 추가 후보 및 The DFIR Report, 공식 보안업체 문서, IR Playbook을 조사한다. 현재 자료를 다시 검색·확인하여 정확한 출처/Revision/라이선스를 검증한다. 실제 샘플을 확보하고 관측 사실, 분석 방법, 판단 조건, 실패 사례를 추출한다. 원출처 및 검증 결과를 지식 카드에 남기고 실제 Prompt/Playbook/Template 변경과 연결한다. Dataset 카드만 읽거나 다운로드한 것으로 학습 완료를 선언하지 않는다. 전문 보고서의 서술과 고객 의사결정 구조를 우선 연구한다. 초기 모델 Fine-tuning은 수행하지 않으며 Knowledge Pack과 Few-shot을 먼저 검증한다.

## 실제 Case 조사 및 보고서
기존 ISOC DP MCP/DataRelay Reach를 사용해 승인된 AIO/PoC-APAC에서 Case와 전체 Alert, 관련 원본 Event, Asset, User, Network Session을 읽기 전용으로 조사한다. Alert Overview/Details/JSON을 확인하고 필요한 증거로 피벗한다. 실제 관측·플랫폼의 주장·분석가 추론·미확인 항목을 구별하며 Demo 데이터와 원본/표시 시간 차이를 표시한다. 정탐/정상행위/오탐/미확인, 공격 성공 여부와 확신도를 독립 판정한다. 조사하지 않은 범위에서 악성 행위가 없다고 단정하지 않는다. 자동 상태 변경·격리·차단·외부 발송을 수행하지 않는다.

하나의 Facts Ledger에서 한글/영문 고객용·분석가용 Word, 관리자용 PPT, Alert Triage, 대응 권고, 일간/주간 보고서를 생성한다. 결론과 영향, 조치를 먼저 제공하고 기술 상세·근거·미확인 사항을 뒤에 배치한다. 원본 캡처를 변형하지 않고 증거 출처를 기록한다. 실제 채워진 보고서를 렌더링하여 시각적 품질 및 사람 평가를 수행한다. 배포용 템플릿은 재생성 가능해야 한다.

## 품질 및 저장
전체 Alert 회계율 100%, 조작 증거 0건, 중요 주장 출처 연결률 100%, 근거 없는 침해 성공 단정 0건을 필수 Gate로 한다. 고객 이해 가능성, 분석 타당성, 조치 실용성, 문서 가독성 및 KR/EN 사실 일치를 평가한다. 별도 held-out 데이터로 회귀 검증하고 모델 자체 평가를 사람 판정으로 대체하지 않는다. 저장소에는 재사용 가능한 지식, Prompt, Playbook, 스키마, 양식, 허용된 예시 및 검증 기록을 저장한다. 고객 증거, 인증 정보 및 재배포 권리 미확인 원본은 Git에 저장하지 않는다.

작업은 `PROJECT_PLAN.md`의 Next Action과 현재 Roadmap을 기준으로 수행한다. 출처와 실제 수행 결과를 기록하고, 확인하지 못한 결과·블로커·사용자 조치만 명시한다. 실제 파일과 저장소 상태를 검증한 후 완료를 선언한다.
