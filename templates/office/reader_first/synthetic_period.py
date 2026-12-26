"""Fictional weekly report. Copy this file, keep the copy private, and compute every number from the source list."""
def L(ko, en): return {"KO": ko, "EN": en}
NEW, PREV, CLOSED, OPEN0 = [("D-6", "C"), ("D-4", "M"), ("D-1", "M")], [("D-13", "H"), ("D-9", "M")], 1, 5
C = dict(period="weekly", file="SYNW01", kicker=L("주간 보안 보고 · 가상 예제", "Weekly security report · fictional example"), footer=L("가상 예제  ·  주간", "Fictional example  ·  Weekly"),
 scope=L("가상 데이터 · 전주와 비교", "Fictional data · compared with the week before"),
 headline=L("신규 3건 중 1건은 이번 주에 판정해야 합니다", "One of three new cases needs a verdict this week"),
 strip=[(L("신규", "New"), L(f"{len(NEW)}건", f"{len(NEW)}"), L(f"전주 {len(PREV)}건", f"{len(PREV)} last week"), "navy"), (L("긴급", "Critical"), L("1건", "1"), L("담당자 지정됨", "Has an owner"), "red"),
        (L("종결", "Closed"), L(f"{CLOSED}건", f"{CLOSED}"), L("기록 확인", "On record"), "navy"), (L("미해결", "Open"), L(f"{OPEN0 + len(NEW) - CLOSED}건", f"{OPEN0 + len(NEW) - CLOSED}"), L(f"주초 {OPEN0}건", f"{OPEN0} at week start"), "amber")],
 summary=L("신규 3건, 종결 1건으로 미해결은 7건입니다.", "Three new and one closed leaves seven open."), exec_summary=L("긴급 1건을 이번 주에 판정합니다.", "One critical case gets a verdict this week."),
 qa=[(L("달라진 점", "What changed"), L("신규가 1건 늘었습니다.", "One more new case than last week."))], act_heading=L("다음 주 계획", "Plan for next week"),
 actions=[(L("월요일", "Monday"), L("분석가", "Analyst"), L("긴급 Case를 판정합니다.", "Reach a verdict on the critical case."), L("판정과 근거가 기록됨", "Verdict and evidence are on file"), L("침해로 확인되면 즉시 대응", "Respond at once if it is a breach"))],
 decisions=[(L("추가 인력 승인", "Approve extra staff"), L("판정 기한을 지키는 데 필요합니다.", "Needed to meet the deadline."))], risk=[L("긴급 Case의 영향은 아직 모릅니다.", "The impact of the critical case is not known yet.")],
 sections=[dict(aud="ABC", title=L("신규 추이", "New cases"), text=L("두 주를 비교했습니다.", "Two weeks compared."), chart=dict(kind="stack", cats=[L("전주", "Last week"), L("이번 주", "This week")], note=L("가상 건수입니다.", "Fictional counts."),
            series=[(L(k, e), s, [sum(x[1] == s for x in w) for w in (PREV, NEW)]) for k, e, s in (("긴급", "Critical", "C"), ("높음", "High", "H"), ("보통", "Medium", "M"))])),
           dict(aud="C", title=L("신규 목록", "New case list"), text=L("원본 목록입니다.", "Source list."), tw=[2, 2], table=[(L("날짜", "Day"), L("등급", "Severity"))] + [tuple(x) for x in NEW])],
 unmeasured=[(L("SLA 준수율", "SLA compliance"), L("목표가 없음", "No target given"), L("등급별 목표 시간", "Targets by severity"))], coverage=[(L("자료", "Source"), L("가상 목록", "Fictional list"))],
 next_update=L("다음 주 월요일", "Next Monday"), dec_title=L("결정이 필요한 사항", "Decision needed"), un_title=L("보고할 수 없는 지표", "Measures not available"), scope_title=L("범위와 한계", "Scope and limits"),
 checks=[("open = start + new - closed", OPEN0 + len(NEW) - CLOSED, 7)])
