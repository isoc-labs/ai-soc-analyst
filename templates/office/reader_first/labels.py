"""Fixed wording shared by every case report. A content file may override single entries in its own `labels`."""
import re
def L(ko, en): return {"KO": ko, "EN": en}
def tidy(c):
    """Labels on every page read as plain text: commas instead of a row of middle dots."""
    return {**c, **{k: {l: re.sub(r"\s+\u00b7\s+", ", ", v) for l, v in c[k].items()} for k in ("footer", "kicker", "scope") if isinstance(c.get(k), dict)}}
def finding_table_widths(finding, four_column_default):
    """A finding table owns exactly the columns in its content.
    Preserve the established four-column template; sensible proportional
    defaults for other shapes prevent unused blank cells and narrow text.
    """
    import math
    rows = finding["table"]
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Finding table must have nonempty, equal-length rows")
    count = len(rows[0])
    weights = finding.get("tw", {2:[3,1], 3:[2,1,3], 4:four_column_default}.get(count, [1]*count))
    if (not isinstance(weights, (list, tuple)) or len(weights)!=count
            or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in weights)):
        raise ValueError("Finding table widths must match columns and be finite positive numbers")
    return list(weights)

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
  order_console=L("Alert 번호는 콘솔 목록의 순서(점수가 높은 순)이며, 콘솔의 'Alert N of M'과 같습니다.","Alert numbers follow the console list, highest score first, and match 'Alert N of M' in the console."),
  group=L("묶음","Group"), conf_=L("확신도","Confidence"), H=L("높음","High"), M=L("중간","Medium"), L=L("낮음","Low"), nums=L("Alert 번호","Alerts"), byalert=L("Alert별 목록","Every alert"),
  attack=L("관찰된 공격 기법 (MITRE ATT&CK)","Techniques seen (MITRE ATT&CK)"), tid=L("기법","Technique"), state=L("관찰 결과","What was seen"), searched=L("조회한 자료와 결과","What we searched and found"), src=L("자료","Source"), found=L("결과","Result"),
  more=L("각 조치의 완료 기준과 확대 대응 조건은 뒤의 '조치 계획'에 있습니다.","The action plan below gives the completion criteria and escalation condition for each action."),
  unreviewed=L("작성자의 분석이며, 독립 분석가의 검토는 아직 거치지 않았습니다.","This is the author's analysis. An independent analyst has not reviewed it yet."),
  wordlist=L("Alert별 목록과 원본 기록은 분석가용 Word 보고서에 있습니다.","The analyst Word report lists every alert and its original record."),
  cov=L("조사 범위","Coverage"), cap=L("그림","Figure"), dec=L("결정이 필요한 사항","Decisions needed"), next=L("다음 보고","Next update"), risk=L("업무에 미치는 의미","What this means for the business"), context=L("Case 화면","Case screens"))
PERIOD_LABELS = dict(compare=L("기간 비교의 한계","Limits of the comparison"),
  unmeasured=L("아직 측정할 수 없는 지표","Measures we cannot report yet"), metric=L("지표","Measure"), why_not=L("측정하지 못한 이유","Why it is missing"), needed=L("필요한 자료","What is needed"),
  actnote=L("권고 사항입니다. 실제 담당자와 기한은 고객이 확정합니다.","These are recommendations. The customer confirms actual owners and deadlines."))

APP = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>AI-SOC Analyst</Application></Properties>'
def properties(doc, title):
    """File properties name the report only. A corporate master brings its last editor, slide titles and editing data along; none of it belongs in a report."""
    import datetime
    p = doc.core_properties; p.title = title; p.author = p.last_modified_by = "AI-SOC Analyst"; p.revision = 1; p.created = p.modified = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
    p.comments = p.keywords = p.subject = p.category = ""
    for r in doc.part.package.iter_rels():
        if r.reltype.endswith("/extended-properties"): r.target_part._blob = APP
    for x in [x for x in doc.part._element.iter() if x.get("uri", "").startswith("GoogleSlides")]: x.getparent().remove(x)
    for k, r in list(doc.part.rels.items()):
        if "customschemas.google.com" in r.reltype: doc.part.rels.pop(k)
