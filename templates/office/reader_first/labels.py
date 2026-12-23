"""Fixed wording shared by every case report. A content file may override single entries in its own `labels`."""
def L(ko, en): return {"KO": ko, "EN": en}
LABELS = dict(
  summary=L("요약","Summary"), confirmed=L("기록으로 확인된 사실","Confirmed by the records"), unknown=L("아직 확인되지 않은 것","Not yet known"),
  first=L("지금 해야 할 일","What to do now"), when=L("기한(권고)","Deadline (proposed)"), who=L("담당","Owner"), what=L("조치","Action"), done=L("완료를 판단하는 증거","Evidence that it is done"), esc=L("확대 대응 조건","When to escalate"),
  flow=L("공격 흐름","How the activity unfolded"), order=L("이 보고서의 Alert 번호는 콘솔 시각이 빠른 순서입니다.","Alert numbers in this report follow console time, earliest first."), evid=L("핵심 근거","Key evidence"), limit=L("한계","Limit"),
  actions=L("조치 계획과 완료 기준","Action plan and completion criteria"), actnote=L("모두 권고 사항이며 아직 실행되지 않았습니다. 실제 담당자와 기한은 고객이 확정합니다.","All items are recommendations; none has been carried out. The customer confirms actual owners and deadlines."),
  alerts=L("Alert별 판정","Verdict for each alert"), num=L("번호","No."), time=L("시각","Time"), alert=L("Alert","Alert"), score=L("점수","Score"), plat=L("플랫폼","Platform"), ours=L("분석가","Analyst"), why=L("판단 근거","Reason"),
  TP=L("정탐","TP"), BP=L("정상 행위","BP"), FP=L("오탐","FP"), INC=L("보류","Incon."), NONE=L("없음","None"),
  scope=L("이 보고서의 범위와 한계","Scope and limits of this report"), hyp=L("다른 가능성 검토","Alternative explanations"), h=L("가설","Hypothesis"), pro=L("뒷받침","For"), con=L("반대·공백","Against / gap"), res=L("평가","Rating"),
  conf=L("서로 맞지 않는 기록","Records that do not agree"), item=L("항목","Item"), obs=L("관측","Observed"), treat=L("처리","How we treated it"),
  ledger=L("원본 기록 대장","Original record register"), fields=L("원본 핵심 필드","Key original fields"), otime=L("원본 시각(UTC)","Original time (UTC)"),
  cov=L("조사 범위","Coverage"), cap=L("그림","Figure"), dec=L("결정이 필요한 사항","Decisions needed"), next=L("다음 보고","Next update"), risk=L("업무에 미치는 의미","What this means for the business"), context=L("Case 화면","Case screens"))
PERIOD_LABELS = dict(
  unmeasured=L("아직 측정할 수 없는 지표","Measures we cannot report yet"), metric=L("지표","Measure"), why_not=L("측정하지 못한 이유","Why it is missing"), needed=L("필요한 자료","What is needed"),
  actnote=L("권고 사항입니다. 실제 담당자와 기한은 고객이 확정합니다.","These are recommendations. The customer confirms actual owners and deadlines."))
