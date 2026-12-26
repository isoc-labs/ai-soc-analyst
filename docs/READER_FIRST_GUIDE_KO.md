# 보고서 생성 가이드

Stellar Cyber Case와 기간 보고서를 경영진(A), 관리자(B, 기본), 분석가(C)용으로 한글·영문 Word와 PowerPoint로 만드는 방법입니다.

## 1. 설치

필요한 것은 Python 3.10 이상과 한글 폰트입니다. Docker는 쓰지 않습니다.

```sh
python3 -m venv ~/ai-soc-venv
~/ai-soc-venv/bin/pip install -r requirements-test.txt
fc-list :lang=ko | head -1        # 한글 폰트가 있는지 확인
```

폰트가 없으면 Noto Sans CJK KR, 나눔고딕, 맑은 고딕 중 하나를 설치합니다. 폰트 없이 실행하면 깨진 그림을 만들지 않고 멈춥니다.

설치 확인:

```sh
cd templates/office/reader_first
~/ai-soc-venv/bin/python -m unittest test_build_case test_build_period test_audit_reports test_case_export test_case_list
```

## 2. Claude에서 쓰기

1. `soc-analyst-report.skill`을 Claude의 사용자 지정 Skill로 추가합니다. 조직 설정에 따라 추가가 막혀 있을 수 있습니다.
2. ISOC DP MCP를 연결하고, 허용된 사이트와 테넌트를 말해 줍니다.
3. 이렇게 요청합니다.
   - "허용된 테넌트의 Case 000을 조사해서 관리자용 한글 Word로 만들어 줘."
   - "지난주 주간 보고서를 경영진용 PowerPoint로 만들어 줘."

언어, 독자, 형식을 말하지 않으면 한글, 관리자(B)용으로 만듭니다.

## 3. 직접 실행하기

Case 보고서:

1. 콘솔의 Case 화면에서 Associated Alerts → Export CSV → All Columns로 전체 필드를 내려받습니다. Alert 수십 건의 원본이 파일 하나에 들어 있습니다.
2. 내려받은 파일로 목록을 보고, 다른 Case와 겹치는 원본이 있는지 확인합니다.
3. 예제를 복사해 내용을 씁니다. 각 칸의 뜻은 `CONTENT_FIELDS.md`에 있습니다.
4. 생성합니다. 본문의 IP, 파일 이름, 시각, 큰 숫자가 원본에 없으면 만들지 않고 멈춥니다.

```sh
python case_export.py list ~/private/case_000.csv
python case_export.py shared ~/private/case_*.csv
cp synthetic_export_case.py ~/private/case_000.py      # 저장소 밖에서 작성
python build_case.py ~/private/case_000.py ~/private/out_000
```

`list`는 다른 조직의 계정이 남은 기록, 한 이름에 계정 번호가 여럿인 경우, 플랫폼이 계산한 횟수도 알려 줍니다. Case와 무관한 사람의 이름은 내용 파일의 `mask`에 적으면 보고서에 나오지 않습니다. 원본 이벤트를 콘솔에서 다시 찾는 방법은 `SKILL.md` 2절 4번에 있습니다.

내려받은 시각 열은 이름이 "Timestamp Utc"여도 브라우저의 시간대로 적혀 있습니다. 도구가 UTC로 바꿔 줍니다(기본 9시간, `offset`으로 변경).

기간 보고서(일간·주간·월간·반기·연간 공통):

```sh
cp synthetic_period.py ~/private/weekly.py
python case_list.py ~/private/cases.csv --from 2030-01-07 --to 2030-01-14
python build_period.py ~/private/weekly.py ~/private/out_weekly
```

한 달·분기·반기처럼 1일에 시작해 1일에 끝나는 기간은 바로 앞의 같은 달 수와 비교합니다. 다른 기간과 비교하려면 `--previous`로 시작일을 줍니다. 등급, 점수, Alert 수는 내려받은 날의 값입니다.

출력 폴더는 새 폴더이거나 비어 있어야 합니다. 같은 폴더에 다시 만들려면 `--replace`를 붙입니다. 다른 파일이 섞인 폴더는 바꾸지 않습니다. 회사 PowerPoint 마스터가 있으면 `--ppt-template 파일.pptx`, Word 머리말에 넣을 로고가 있으면 `--logo 파일.png`를 붙입니다. 마스터는 16:9(13.333 x 7.5인치)여야 하고, 그 안의 예시 슬라이드는 자동으로 빠집니다. Stellar Cyber 공식 마스터를 넣으면 어두운 표지, 색, 제목 위치, 로고, 쪽 번호를 마스터 그대로 씁니다.

빌드는 네 가지를 더 검사합니다.

- **실패한 로그인:** 로그인 실패를 보여 주는 Alert마다 그 뒤의 성공을 검색한 기록(`outcomes`)이 있어야 합니다. 성공을 찾았는데 본문에 "모두 실패"라고 쓰면 멈춥니다. 0건이면 같은 저장소에서 결과가 나온 대조 검색도 적어야 합니다.
- **같은 창이 실행한 다른 프로그램:** 정탐이 PowerShell이나 명령 창에서 시작됐다면, 그 창이 실행한 다른 프로그램을 검색한 기록(`siblings`)이 있어야 합니다. Alert에 없는 중요한 실행을 찾으면 시각과 함께 본문에 적어야 합니다.
- **얼마나 번졌나:** 악성코드나 조종 서버 주소가 나온 정탐, 또는 실패 뒤 로그인이 성공한 Case에는 같은 주소에 접속한 다른 장비와 들어간 장비의 다음 행동을 검색한 기록(`spread`)이 있어야 합니다.
- **순서 주장:** "이어서", "몇 분 뒤"처럼 순서를 말하려면 단계를 `chains`에 적어야 합니다. 원본 시각의 순서와 간격, 같은 PC·주소·계정인지를 원본으로 확인합니다.

PC 이름으로 검색할 때는 전체 이름을 따옴표로 씁니다. 하이픈 뒤에 `*`를 쓰면 기록이 있어도 0건이 나옵니다.

완성본 자동 점검(LibreOffice와 `pdftotext` 필요):

```sh
cd ~/private/out_000 && mkdir -p pdf
for e in docx pptx; do soffice --headless --convert-to pdf --outdir pdf/$e *.$e; done
cd - && python audit_reports.py ~/private/out_000 --content ~/private/case_000.py --pdf ~/private/out_000/pdf
```

파일 누락, 한글·영문의 사실 차이, 잘린 글자, 빈 쪽, 겹친 글자를 찾습니다. 내용이 맞는지는 판단하지 않습니다.

## 4. 보내기 전 확인

| 확인 | 방법 |
|---|---|
| 테넌트 | 화면 오른쪽 위 테넌트가 대상 테넌트인지 봅니다. 세션이 다시 열리면 "All Tenants"로 바뀔 수 있습니다 |
| 수치 | 콘솔 Case 목록에서 Export CSV로 받은 파일을 `case_list.py`로 읽습니다. 신규, 등급, 유형, 미해결, 경과 시간과 주의할 점이 나옵니다. 콘솔 합계와 목록 합계를 `checks`에 넣고, 다르면 생성이 멈춥니다 |
| Alert 수 | 목록의 Size 열을 씁니다. Case 이름의 "and 57 others"는 전체 수가 아닙니다. Size는 1,000에서 멈춥니다 |
| 종결 수 | "열린 Case" 목록에는 종결된 Case가 없습니다. 종결 목록도 확인하고, 못 했으면 0이 아니라 미확인으로 적습니다 |
| 원본 | 플랫폼 AI 요약의 문장을 원본 JSON과 대조합니다 |
| 이벤트 저장소 | Alert 목록 각 줄의 링크를 누르면 Threat Hunting에서 "original records"가 열립니다. 기록 번호나 포트로 원본을 찾아 비교하고, "N건 중 몇 건 확인"으로 적습니다 |
| 횟수와 용량 | "25회 실패", "1.77GB" 같은 값은 플랫폼 계산값일 수 있습니다. 저장소의 원본 건수가 맞지 않으면 그대로 쓰지 않습니다 |
| 이름과 시각 | 시연 데이터는 사용자, PC, 주소가 바뀌어 있을 수 있습니다. 원본 시각이 몇 달씩 떨어져 있으면 한 공격으로 잇지 않습니다 |
| Case 번호 | 시연 테넌트는 매일 Case를 다시 만들며 번호가 바뀝니다. 번호를 적은 날짜를 함께 씁니다 |
| 화면 | 완성된 파일을 열어 모든 쪽을 눈으로 봅니다 |
| 판정 | 독립 분석가의 검토 전이면 보고서에 그렇게 적습니다 |

## 5. 자주 생기는 문제

| 증상 | 원인과 해결 |
|---|---|
| `Missing translation at …` | 한글이나 영문 한쪽이 비었습니다. 표시된 위치를 채웁니다 |
| `Number check failed` | 보고서 숫자와 원본 합계가 다릅니다. 원본을 다시 셉니다 |
| `Report and originals disagree` | 본문의 값이 원본에 없습니다. 본문을 고치거나, 직접 계산한 값이면 `derived`에 이유를 적습니다 |
| `Every alert belongs to exactly one group` | 묶음에서 빠지거나 겹친 Alert 번호를 고칩니다 |
| `The two periods are not like for like` | 두 기간의 길이나 기록 시작일이 다릅니다. 같은 날짜 범위로 비교하거나 `compare`의 `note`에 설명을 씁니다 |
| `Capture not found` | 캡처 파일 이름이나 `capture_dir`을 확인합니다 |
| `Diagram box leaves the drawing area` | 도식 상자를 가로 100, 세로 38 안에 둡니다 |
| `No Korean font found` | 1번의 한글 폰트를 설치합니다 |
| API가 `FORBIDDEN` | 테넌트 선택과 `tenantid`를 확인합니다. `org_id`는 다른 값입니다 |

## 6. 하지 않는 일

Case 상태 변경, 담당자 지정, 차단·격리, 외부 발송은 하지 않습니다. 보고서의 조치는 모두 권고입니다. 실제 고객 자료, 캡처, 보고서는 Git에 올리지 않습니다.
