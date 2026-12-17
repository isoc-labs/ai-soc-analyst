"""Private template inputs; fictional aggregate reporting only."""
import argparse, json, io, zipfile, hashlib, os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor as DColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement as DX
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.chart.data import CategoryChartData
from math import isclose
from PIL import Image
from pptx.oxml.xmlchemy import OxmlElement
NAVY='0A182D'; BLUE='1F59E0'; GRAY='526174'; LIGHT='E8EEF6'
FIXTURE_SHA256='e6683bf6947d9c011ff163e0aeef61cb12e74002bf73e7ff0b0779c50d8bbad6'

def load_fixture(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FIXTURE_SHA256:
        raise ValueError('Only the exact validated fictional rollup fixture is supported')
    return json.loads(raw)
# One intended persona per cadence. No simulated actual compromise, cost or SLA target.
MODULES={
'daily':('Daily | SOC Analyst','일간 | SOC 분석가','Review the open queue at shift handover.','다음 근무조에 미종결 목록을 인계합니다.','SOC analyst','SOC 분석가','Next shift','다음 근무조','Reconcile open case IDs, priority, and original evidence.','미종결 Case ID, 우선순위 및 원본 증거를 대조합니다.'),
'weekly':('Weekly | SOC Manager','주간 | SOC 매니저','Check aging and assignment before staffing decisions.','인력 배분 전에 미종결 체류 시간과 담당자를 확인합니다.','SOC manager','SOC 매니저','Next weekly review','다음 주간 검토','Produce age buckets and assigned owners for the open queue.','미종결 목록의 체류 구간 및 담당자를 정리합니다.'),
'monthly':('Monthly | MSSP Customer','월간 | MSSP 고객','Verify the service exceptions and customer action requests.','서비스 예외와 고객 조치 요청의 근거를 확인합니다.','Service manager','서비스 매니저','Next service review','다음 서비스 검토','Reconcile SLA timing and obtain evidence for each customer request.','SLA 시간 기록을 대조하고 고객 조치별 근거를 확보합니다.'),
'quarterly':('Quarterly | CISO','분기 | CISO','Validate control effectiveness before judging risk changes.','위험 변화를 판단하기 전에 통제 효과를 검증합니다.','Security risk owner','보안 위험 책임자','Next risk review','다음 위험 검토','Provide case verdicts, critical asset scope and control test results.','Case 판정, 중요 자산 범위 및 통제 시험 결과를 제출합니다.'),
'halfYear':('Half-year | MSSP Operations','반기 | MSSP 운영','Review workload; this tenant is not a portfolio.','업무량을 검토하되 단일 테넌트를 전체 서비스로 일반화하지 않습니다.','Operations manager','운영 매니저','Next capacity review','다음 용량 검토','Collect authorized tenant workload, timing gaps and staffing evidence.','승인된 테넌트 업무량, 시간 기록 누락 및 인력 자료를 확보합니다.'),
'annualRolling':('Rolling annual | Board','연간(이동 12개월) | 경영진','Require an accountable plan before investment conclusions.','투자 효과를 판단하기 전에 책임 있는 개선 계획을 요청합니다.','CISO','CISO','Next board review','다음 경영진 검토','Submit objectives, verified outcomes, residual risks and resource options.','목표, 검증된 결과, 잔여 위험 및 자원 대안을 제출합니다.')}
def content(k,d,lang):
    # This remains a bounded fictional-fixture renderer, not an actual-data admission gate.
    if lang not in ('KO','EN') or k not in MODULES:
        raise ValueError('Unsupported language or cadence')
    if (d['kind'],d['coverage'],d['review'],d['authorized_tenants'],d['cadence']) != ('FICTIONAL','PARTIAL','AUTHOR_ONLY',['EXAMPLE-B'],k):
        raise ValueError('Unsupported period scope or review state')
    ko=lang=='KO'; m=d['metrics']; s=m['sla']; a=MODULES[k]; pick=lambda i:a[i+int(ko)]
    tr=lambda en,kr:kr if ko else en
    labels=[tr('Opening open','기초 미종결'),tr('New cases','신규 Case'),tr('Reopen transitions','재개 전환'),tr('Close transitions','종결 전환'),tr('Ending open','기말 미종결')]
    values=[m[x] for x in ['opening_open','new_cases','reopen_transitions','close_transitions','ending_open']]
    if any(type(v) is not int or v<0 for v in values) or values[0]+values[1]+values[2]-values[3]!=values[4]:
        raise ValueError('Inconsistent case rollup')
    due,evaluable,met,unknown=(s[x] for x in ('due','evaluable','met','unknown'))
    if any(type(v) is not int or v<0 for v in (due,evaluable,met,unknown)) or not 0<=met<=evaluable<=due or due-evaluable!=unknown:
        raise ValueError('Inconsistent SLA denominators')
    ratio=met/evaluable if evaluable else None
    coverage=evaluable/due if due else None
    for actual,expected in ((s['ratio'],ratio),(s['evaluation_coverage'],coverage)):
        if expected is None:
            if actual is not None:raise ValueError('Undefined ratio must be null')
        elif isinstance(actual,bool) or not isinstance(actual,(int,float)) or not isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-12):
            raise ValueError('Inconsistent SLA ratio')
    if s['target'] is not None or any(m[x] is not None for x in ('baseline_change','business_impact','confirmed_compromise','distinct_closed_cases','mtta','mttd','telemetry_coverage')):
        raise ValueError('Unsupported additional period metrics')
    if not d['start']<d['end'] or not all(x.endswith('T00:00:00Z') for x in (d['start'],d['end'])):
        raise ValueError('Unsupported fixture window')
    start,end=d['start'][:10],d['end'][:10]
    pct=lambda x: tr('Not assessable','평가 불가') if x is None else f'{x:.1%}'
    headline=tr(f'Open queue: {values[0]} to {values[4]}; timing evidence {pct(coverage)}',f'미종결 {values[0]}→{values[4]}건, SLA 평가 범위 {pct(coverage)}')
    summary=tr(f"The fictional rollup records {values[1]} new cases, {values[2]} reopen and {values[3]} close transitions. Opening and ending open stock are {values[0]} and {values[4]}.",f"합성 집계에서 신규 Case {values[1]}건, 재개 전환 {values[2]}건, 종결 전환 {values[3]}건이 기록되었습니다. 기초·기말 미종결은 각각 {values[0]}건, {values[4]}건입니다.")
    sla=tr(f"{met}/{evaluable} evaluable met ({pct(ratio)}); {unknown}/{due} due obligations unknown. Contract target not supplied.",f"평가 가능 {evaluable}건 중 {met}건 충족({pct(ratio)}); 전체 평가 대상 {due}건 중 {unknown}건 미확인. 계약 목표 미제공.")
    sla_rows=list(zip([tr('Due obligations','전체 평가 대상'),tr('Evaluable','평가 가능'),tr('Met','기준 충족'),tr('Not met (derived)','미충족 (산출)'),tr('Unknown','미확인'),tr('Met / evaluable','충족 / 평가 가능'),tr('Evaluation coverage','평가 범위'),tr('Contract target','계약 목표')],[due,evaluable,met,evaluable-met,unknown,pct(ratio),pct(coverage),tr('Not supplied','미제공')]))
    equation=f"{values[0]} + {values[1]} + {values[2]} - {values[3]} = {values[4]}"
    reasoning=tr('Opening + new + reopen - close transitions = ending: ','기초 + 신규 + 재개 - 종결 전환 = 기말: ')+equation+'. '+tr('Close transitions are not distinct closed cases.','종결 전환은 고유 종결 Case 수가 아닙니다.')
    lim=tr('No verified case inventory, original events, compromise, business impact, source uptime or comparable baseline. No detection trend or funnel is supported.','검증된 Case 목록·원본 이벤트·침해·사업 영향·수집원 가동률·비교 기준이 없습니다. 탐지 추세 또는 Funnel의 근거가 없습니다.')
    decision,action,review=pick(2),pick(8),pick(6)
    closure=tr('Document evidence; recommended, not executed.','근거 자료 확인 및 기록. 권고, 미실행.')
    if k=='monthly':
        unmet=evaluable-met
        headline=tr(f'Open cases {values[0]} to {values[4]} | SLA exceptions need review',f'미종결 {values[0]}→{values[4]}건 | SLA 예외 검토 필요') if unmet or unknown else tr(f'Open cases {values[0]} to {values[4]} | Review SLA evidence',f'미종결 {values[0]}→{values[4]}건 | SLA 근거 검토')
        summary=tr(f'{values[1]} new cases; reopen transitions: {values[2]}; close transitions: {values[3]}. Net change in open cases: {values[4]-values[0]}. This is not a measure of threat reduction.',f'신규 Case {values[1]}건, 재개 전환 {values[2]}건, 종결 전환 {values[3]}건. 미종결 순변동 {values[4]-values[0]}건은 위협 감소의 증거가 아닙니다.')
        sla=tr(f'Met {met}/{evaluable} evaluable ({pct(ratio)}); not met {unmet}; unknown {unknown}/{due}. Coverage {pct(coverage)}. Contract target not supplied.',f'충족 {met}/{evaluable}건({pct(ratio)}), 미충족 {unmet}건, 미평가 {unknown}/{due}건. 평가 범위 {pct(coverage)}. 계약 목표 미제공.')
        decision=tr(f'Assign review of {values[4]} open cases and SLA evidence; defer contractual judgment.',f'미종결 {values[4]}건과 SLA 근거 검토를 배정하고 계약 준수 판정은 유보합니다.')
        action=tr(f'Reconcile {values[4]} open case IDs, owners and age; verify timing separately for unmet ({unmet}) and unevaluated ({unknown}) obligations.',f'미종결 {values[4]}건의 ID·담당·체류 시간을 대조합니다. 미충족 {unmet}건과 미평가 {unknown}건의 시간 근거를 개별 검증합니다.')
        closure=tr('Record case assignments, applicable contract terms, timing evidence or the specific gap per obligation. Escalate verified breach or confirmed harm to the responsible owner. No action executed.','Case 담당 배정, 적용 계약 조건, 평가 대상별 시간 근거 또는 미확인 사유를 기록합니다. 계약 위반 또는 실제 피해 확인 시 책임자에게 상향 보고합니다. 조치 미실행.')
        review=tr('Proposed: next service review','제안: 다음 서비스 검토')
    else:
        unmet=evaluable-met
        summary=tr(f'{values[1]} new cases; reopen transitions: {values[2]}; close transitions: {values[3]}. Open cases: {values[0]} to {values[4]}. Activity is not proof of reduced risk.',f'신규 Case {values[1]}건, 재개 전환 {values[2]}건, 종결 전환 {values[3]}건. 미종결 {values[0]}→{values[4]}건은 위험 감소의 증거가 아닙니다.')
        sla=tr(f'Met {met}/{evaluable} evaluable ({pct(ratio)}); not met {unmet}; unknown {unknown}/{due}. Coverage {pct(coverage)}. Contract target not supplied.',f'충족 {met}/{evaluable}건({pct(ratio)}), 미충족 {unmet}건, 미평가 {unknown}/{due}건. 평가 범위 {pct(coverage)}. 계약 목표 미제공.')
        review=tr('Proposed: '+pick(6).lower(),'제안: '+pick(6))
        if k=='daily':
            headline=tr(f'{values[4]} open cases | Verify shift handover',f'미종결 {values[4]}건 | 교대 인계 확인')
            decision=tr('Assign the next shift to reconcile open cases and urgent priorities.','다음 근무조에 미종결 및 긴급 우선순위 확인을 배정합니다.')
            action=tr(f'Check {values[4]} open case IDs, owners, priority and last evidence. Record any outstanding timing exceptions.',f'미종결 {values[4]}건의 ID·담당·우선순위·최신 증거와 시간 기록 예외를 확인합니다.')
            closure=tr('Record each handover owner, next check and missing evidence. Escalate corroborated urgent harm without waiting for the next shift. No action executed.','인계 대상별 담당·다음 확인·근거 공백을 기록합니다. 긴급 피해 확인 시 교대를 기다리지 않고 상향 보고합니다. 조치 미실행.')
        elif k=='weekly':
            headline=tr(f'{values[4]} open cases | Review backlog ownership',f'미종결 {values[4]}건 | 담당 및 체류 검토')
            decision=tr('Review queue age and assignments before changing staffing.','인력 배분 변경 전 미종결 체류 시간과 담당을 검토합니다.')
            action=tr(f'Reconcile {values[4]} open cases by age, priority and owner; check repeated reopenings using case IDs and timing evidence.',f'미종결 {values[4]}건을 체류·우선순위·담당별로 대조하고 Case ID와 시간 근거로 반복 재개 여부를 확인합니다.')
            closure=tr('Provide verified age buckets, ownership and unresolved timing gaps. Escalate evidenced overdue high-risk work; defer staffing conclusions until workload is verified. No action executed.','검증된 체류 구간·담당·시간 근거 공백을 기록합니다. 기한 초과 고위험 업무 확인 시 상향 보고하며 업무량 검증 전 인력 판단을 유보합니다. 조치 미실행.')
        elif k=='quarterly':
            headline=tr('Control effectiveness needs evidence','통제 효과 검증 필요')
            decision=tr('Require asset-scoped control evidence before accepting a risk change.','위험 변화 판단 전에 자산별 통제 효과 근거를 요청합니다.')
            action=tr('Reconcile case verdicts, critical asset scope, coverage and control-test results; review unmet and unevaluated timing obligations.', 'Case 판정·중요 자산·수집 범위·통제 시험 결과와 미충족·미평가 시간 근거를 대조합니다.')
            closure=tr('Record test scope, verified outcome and residual risk. Assign corrective owners for corroborated gaps; escalate confirmed harm. No action executed.','시험 범위·검증 결과·잔여 위험을 기록합니다. 확인된 통제 공백에 개선 담당을 지정하고 실제 피해는 상향 보고합니다. 조치 미실행.')
        elif k=='halfYear':
            headline=tr('Validate workload before capacity changes','운영 용량 조정 전 업무량 검증')
            decision=tr('Request capacity evidence; do not extrapolate one tenant to the portfolio.','운영 용량 근거를 요청하되 단일 테넌트를 전체 서비스로 일반화하지 않습니다.')
            action=tr('Compare authorized tenant workloads, case handling effort, timing gaps and available staffing; reconcile repeated transitions.', '승인된 테넌트별 업무량·처리 공수·시간 공백·가용 인력을 대조하고 반복 전환을 확인합니다.')
            closure=tr('Provide scoped workload, assumptions and resource options; escalate evidenced service risk. Defer capacity approval until evidence is sufficient. No action executed.','범위별 업무량·가정·자원 대안을 기록합니다. 확인된 서비스 위험은 상향 보고하며 근거 확보 전 용량 승인을 유보합니다. 조치 미실행.')
        elif k=='annualRolling':
            headline=tr('Require outcome evidence before investment decisions','투자 결정 전 보안 성과 근거 확보')
            decision=tr('Request a risk and improvement plan before drawing investment conclusions.','투자 판단 전에 위험 및 개선 계획을 요청합니다.')
            action=tr('Reconcile objectives, verified outcomes, residual risks, coverage and cost evidence; compare authorized improvement options.', '목표·검증 성과·잔여 위험·수집 범위·비용 근거를 대조하고 승인된 개선 대안을 비교합니다.')
            closure=tr('Record verified outcomes, assumptions, owners and review criteria. Escalate material confirmed risk; defer ROI claims until cost and outcome evidence exists. No action executed.','검증 성과·가정·담당·검토 기준을 기록합니다. 중대한 확인 위험을 상향 보고하고 비용·성과 근거 확보 전 ROI 판단을 유보합니다. 조치 미실행.')
    return dict(cadence=k,title=tr('Monthly SOC service report','월간 보안 운영 보고서') if k=='monthly' else pick(0),headline=headline,decision=decision,owner=pick(4),due=review,action=action,closure=closure,labels=labels,values=values,summary=summary,sla=sla,sla_rows=sla_rows,reasoning=reasoning,limits=lim,scope=f'EXAMPLE-B | {start} - {end} UTC [start,end)',status=tr('FICTIONAL / PARTIAL / AUTHOR REVIEW ONLY','합성 자료 / 부분 검증 / 자체 검토'),source=f'ROLLUP_VALIDATED_RESULTS.json / {k}',tr=tr)


def intake_content(d,lang):
    """Only called by the private intake CLI after structural reconciliation."""
    k=d['cadence'];ko=lang=='KO';tr=lambda en,kr:kr if ko else en
    if lang not in ('KO','EN') or k not in MODULES or d.get('kind') not in ('ACTUAL','DEMO') or d['intake_status']!='STRUCTURAL_ONLY' or d['case_inventory_verified'] is not False or d['coverage']!='PARTIAL':
        raise ValueError('Unsupported intake projection')
    if k=="annualRolling" and d.get("window_basis")!="ROLLING_12_COMPLETE_MONTHS":
        raise ValueError("Rolling annual basis missing")
    m=d['metrics'];a=MODULES[k];pick=lambda i:a[i+int(ko)]
    values=[m[x] for x in ('opening_open','new_cases','reopen_transitions','close_transitions','ending_open')]
    if any(type(v) is not int or v<0 for v in values) or values[0]+values[1]+values[2]-values[3]!=values[4] or m['sla'] is not None:
        raise ValueError('Unsupported intake metrics')
    unavailable=tr('Not supplied / not assessed','미제공 / 평가하지 않음')
    labels=[tr('Opening open','기초 미종결'),tr('New cases','신규 Case'),tr('Reopen transitions','재개 전환'),tr('Close transitions','종결 전환'),tr('Ending open','기말 미종결')]
    rows=[(tr(en,kr),unavailable) for en,kr in [('Due obligations','전체 평가 대상'),('Evaluable','평가 가능'),('Met','기준 충족'),('Not met','미충족'),('Unknown obligations count','미평가 대상 건수'),('Met / evaluable','충족 / 평가 가능'),('Evaluation coverage','평가 범위'),('Contract target','계약 목표')]]
    scope=f"{d['authorized_tenants'][0]} | {d['start']} – {d['end']} | {d['timezone']} [start,end)"
    if k=="annualRolling":scope+=tr(" | 12 complete local months"," | 완결된 현지 12개월")
    demo=d['kind']=='DEMO'
    return dict(cadence=k,title=pick(0),headline=tr(f'Provided lifecycle inventory: {values[4]} open cases',f'제공된 상태 이력: 기말 미종결 {values[4]}건'),
      summary=tr(f'Supplied records reconcile: {values[0]} opening, {values[1]} new, {values[2]} reopened, {values[3]} close transitions, {values[4]} ending. Source completeness and actual risk are unverified.',f'제공 기록 대조: 기초 {values[0]}건, 신규 {values[1]}건, 재개 {values[2]}건, 종결 전환 {values[3]}건, 기말 {values[4]}건. 실제 원천의 완전성과 위험은 미검증.'),
      sla=tr('SLA evidence not supplied. All counts, rates and contractual compliance are unassessed.','SLA 근거 미제공. 전체 대상·충족·미충족·미평가 건수 및 비율, 계약 준수 여부를 평가하지 않음.'),
      decision=tr('Assign a review of source completeness and missing SLA evidence before operational conclusions.','운영 결론 전에 원천 완전성과 미확보 SLA 근거 검토를 배정합니다.'),
      owner=pick(4),due=tr('Proposed: '+pick(6).lower(),'제안: '+pick(6)),
      action=tr('Reconcile supplied case IDs with authorized source inventory and actual lifecycle clocks; obtain SLA contract and timing records.','제공 Case ID를 승인된 원천 목록 및 실제 상태 전환 시각과 대조하고 SLA 계약·시간 기록을 확보합니다.'),
      closure=tr('Record source completeness, scope, timing and SLA gaps. Escalate corroborated harm; no response executed.','원천 완전성·범위·시각·SLA 공백을 기록합니다. 교차 확인된 피해는 상향 보고하며 대응 미실행.'),
      labels=labels,values=values,sla_rows=rows,reasoning=tr('Supplied lifecycle counts: ','제공된 상태 전환 집계: ')+f'{values[0]} + {values[1]} + {values[2]} - {values[3]} = {values[4]}',
      limits=tr('Structural reconciliation only; authorization, source completeness, original event semantics, compromise, business impact and SLA independently unverified.','구조 대조만 완료. 권한·원천 완전성·원본 이벤트 의미·침해·사업 영향·SLA는 독립 검증되지 않음.'),
      scope=scope,status=tr('DEMO / PARTIAL / INTERNAL REVIEW' if demo else 'ACTUAL-SOURCE CLAIM / PARTIAL / INTERNAL REVIEW','가상 자료 / 부분 검증 / 내부 검토' if demo else '실제 원천 주장 / 부분 검증 / 내부 검토'),
      source=tr('Private intake SHA-256: ','비공개 입력 SHA-256: ')+d['source_digest'],tr=tr,
      footer=tr('Demo intake | Internal review only' if demo else 'Private intake | Internal review only','가상 입력 | 내부 검토용' if demo else '비공개 입력 | 내부 검토용'),
      intake=True,source_digest=d['source_digest'])


def queue_snapshot_content(d,lang):
    """A scoped queue observation, never a period lifecycle report."""
    from period_intake import QUEUE_SEVERITIES, QUEUE_REVIEW_FAMILIES
    cadence=d.get('cadence')
    if lang not in ('KO','EN') or cadence not in ('daily','weekly','monthly') or (d.get('kind'),d.get('coverage'),d.get('intake_status'))!=('POC_QUEUE_RECEIPT','PARTIAL','STRUCTURAL_ONLY'):
        raise ValueError('Unsupported queue snapshot')
    tr=lambda en,kr:kr if lang=='KO' else en
    m=d['metrics'];counts=m['severity'];n=m['observed_open_queue']
    if set(m)!= {'observed_open_queue','severity','blank_verdict_count','review_groups'} or set(counts)!=set(QUEUE_SEVERITIES) or any(type(v) is not int or v<0 for v in [n,*counts.values()]) or sum(counts.values())!=n:
        raise ValueError('Invalid snapshot counts')
    blank=m['blank_verdict_count'];groups=m['review_groups']
    if type(blank) is not int or not 0<=blank<=n or not isinstance(groups,dict) or set(groups)!=set(QUEUE_REVIEW_FAMILIES):
        raise ValueError('Invalid queue review inventory')
    if any(not isinstance(g,dict) or set(g)!=set(QUEUE_SEVERITIES) or any(type(v) is not int or v<0 for v in g.values()) for g in groups.values()) or any(sum(g[k] for g in groups.values())!=counts[k] for k in QUEUE_SEVERITIES):
        raise ValueError('Unreconciled review partition')
    labels={
      'credential':(tr('Credential-access cue','자격증명 접근 단서'),tr('Endpoint / identity: extraction and reuse','엔드포인트·계정: 추출 및 재사용')),
      'endpoint':(tr('Endpoint behavior cue','엔드포인트 행위 단서'),tr('Endpoint: process result, file change, approval','엔드포인트: 실행 결과·파일 변경·승인')),
      'dns':(tr('DNS tunneling cue','DNS 터널링 단서'),tr('Network: DNS/session records and actual transfer','네트워크: DNS·세션 원본 및 전송')),
      'exploit':(tr('Exploit cue','취약점 악용 단서'),tr('System / network: verify target effect','시스템·네트워크: 대상 시스템 효과')),
      'transfer':(tr('Data-transfer cue','데이터 전송 단서'),tr('Cloud / data: recipient, file and authorization','클라우드·데이터: 수신자·파일·승인')),
      'unmapped':(tr('Other or mixed title','기타 또는 복합 제목'),tr('SOC: inspect full Case and associated Alerts','SOC: 전체 Case 및 연관 Alert 확인')),
    }
    ordered=sorted(QUEUE_REVIEW_FAMILIES,key=lambda k:(-(groups[k]['Critical']+groups[k]['High']),-sum(groups[k].values()),QUEUE_REVIEW_FAMILIES.index(k)))
    review_rows=[(labels[g][0],sum(groups[g].values()),groups[g]['Critical']+groups[g]['High'],labels[g][1]) for g in ordered if sum(groups[g].values())]
    urgent=counts['Critical']+counts['High']
    result=dict(cadence=cadence,queue_snapshot=True,intake=True,source_digest=d['source_digest'],tr=tr,
      scope=f"{d['authorized_tenants'][0]} | {d['start'][:10]} – {d['end'][:10]} | Asia/Seoul",
      status=tr('PoC filtered queue / PARTIAL / INTERNAL REVIEW','PoC 기간 필터 조회 / 부분 검증 / 내부 검토'),
      headline=tr(f'Observed open queue: {n} cases',f'조회된 미종결 Case: {n}건'),
      summary=tr(f'Visible IDs reconcile; {blank}/{n} Verdict cells blank. This is not an analyst verdict count. Period membership and collection time remain unverified.',f'고유 ID 일치, Verdict 공란 {blank}/{n}건. 분석가 판정 건수는 아닙니다. 기간 소속·조회 시각은 미확인입니다.'),
      sla=tr('Alert population, lifecycle, SLA, confirmed incidents and impact: not assessed.','Alert 모집단, 상태 이력, SLA, 확정 사고 및 영향: 미평가.'),
      decision=tr(f'Screen all {n} visible IDs; prioritize {urgent} Critical/High labels and suspected material harm.',f'조회 ID {n}건 전수 검토. Critical·High {urgent}건 및 중대한 피해 의심 건 우선.'),
      owner=tr('SOC manager (proposed)','SOC 매니저 (제안)'),
      due=({'daily':tr('Next SOC shift (proposed)','다음 SOC 교대 (제안)'),'weekly':tr('Next weekly SOC review (proposed)','다음 주간 SOC 검토 (제안)'),'monthly':tr('Next service review (proposed)','차기 서비스 검토 (제안)')})[cadence],
      action=({'daily':tr('Check all visible IDs, including lower severity; assign next-shift owners and verify creation-time scope and actual effects.','낮은 심각도를 포함한 전체 ID 검토. 다음 교대 담당 배정, 생성 시각 범위 및 실제 효과 확인.'),
               'weekly':tr('Check all visible IDs, including lower severity; verify age, ownership, status history and effects before staffing changes.','낮은 심각도를 포함한 전체 ID 검토. 인력 조정 전 체류 기간·담당·상태 이력·효과 확인.'),
               'monthly':tr('Check all visible IDs, including lower severity; reconcile queue range, creation/closure clocks, activity history and effects.','낮은 심각도를 포함한 전체 ID 검토. 큐 기간·생성/종결 시각·활동 이력·효과 대조.')})[cadence],
      closure=tr('Record verified membership, effects and gaps; escalate suspected material harm without waiting for confirmation. No response executed.','기간 소속·효과·공백을 기록하고 중대한 피해 의심 시 확증을 기다리지 않고 상향 보고합니다. 대응 미실행.'),
      labels=[tr('Critical','Critical'),tr('High','High'),tr('Medium','Medium'),tr('Low','Low')],values=[counts[k] for k in QUEUE_SEVERITIES],sla_rows=[],review_rows=review_rows,
      reasoning=tr('Severity labels partition the observed queue only; not independent verdicts.','심각도 표시는 조회 목록의 분류이며 독립 판정이 아닙니다.'),
      limits=(tr('Not new or month-end cases. Filter field, boundary semantics, retention, lifecycle, collection completeness and source authority are unverified.','신규 또는 월말 Case 수가 아닙니다. 필터 필드·경계 의미·보존 범위·상태 이력·수집 완전성·원천 권한 미검증.') if cadence=='monthly' else tr('Not new or period-end cases. Filter field, boundary semantics, retention, lifecycle, collection completeness and source authority are unverified.','신규 또는 기간 말 Case 수가 아닙니다. 필터 필드·경계 의미·보존 범위·상태 이력·수집 완전성·원천 권한 미검증.')),
      source=tr('Private queue receipt SHA-256: ','비공개 목록 영수증 SHA-256: ')+d['source_digest'],
      footer=tr('Scoped PoC queue | Internal review only','PoC 목록 스냅샷 | 내부 검토용'))
    if 'recheck' in d:
        import re
        r=d['recheck'];k=r.get('displayed_total')
        if set(r)!= {'source_digest','displayed_total','status'} or type(k) is not int or k<0 or not isinstance(r['source_digest'],str) or not re.fullmatch(r'[a-f0-9]{64}',r['source_digest']) or r['source_digest']==d['source_digest'] or r['status']!=('DISPLAY_COUNT_CHANGED' if k!=n else 'DISPLAY_COUNT_EQUAL_IDENTITY_UNVERIFIED'):
            raise ValueError('Invalid queue recheck')
        result['recheck']=True
        result['headline']=tr(f'Retained {n} cases | recheck {k}',f'보존 관측 {n}건 | 재조회 {k}건')
        result['summary']=tr(f'Retained IDs: {n}; blank Verdict: {blank}. Recheck: {k} displayed. Identity and period completeness unverified.',f'보존 ID {n}건, Verdict 공란 {blank}건. 재조회 표시 {k}건. ID·기간 완전성 미검증.')
        result['status']=tr('PoC retained queue / PARTIAL / INTERNAL REVIEW','PoC 보존 조회 / 부분 검증 / 내부 검토')
        if n!=k:
            result['decision']=tr('Resolve source discrepancy; retain prior IDs for review. Do not infer a trend.','원천 조회 불일치 확인, 기존 ID 검토 유지. 추세 판단 금지.')
            result['action']=tr('Reconcile queue and Created At ranges, browser zone, retention and complete IDs; review prior priority cases.','큐 및 Created At 범위·브라우저 시간대·보존 범위·전체 ID 대조, 기존 우선 Case 검토.')
            result['sla']=tr('Source discrepancy; not a change in incidents or closures. Lifecycle, SLA and effects unverified.','원천 조회 불일치이며 사고·종결 건수 변화 아님. 상태 이력·SLA·효과 미확인.')
            result['closure']=tr('Record the reconciled scope or unresolved gap; escalate credible suspected harm. No response executed.','대조한 범위 또는 미해결 공백 기록, 신빙성 있는 피해 의심 시 상향 보고. 대응 미실행.')
        result['reasoning']=tr('Severity and routing describe retained IDs only; the recheck count is not a trend.','심각도·업무 배정은 보존 ID 기준이며 재조회 건수는 추세가 아닙니다.')
        result['source']=tr('Retained / recheck SHA-256: ','보존 / 재조회 SHA-256: ')+d['source_digest']+' / '+r['source_digest']
    return result

def verified_dashboard_png(path, d):
    """Bind optional original bytes to the validated private receipt, not its claims."""
    if d.get('kind') != 'POC_DASHBOARD_RECEIPT':
        raise ValueError('Dashboard receipt required for capture')
    with Path(path).open('rb') as f:
        raw=f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024 or hashlib.sha256(raw).hexdigest()!=d['capture']['sha256']:
        raise ValueError('Dashboard PNG size or digest mismatch')
    with Image.open(io.BytesIO(raw)) as im:
        w,h=im.size
        if im.format!='PNG' or getattr(im,'n_frames',1)!=1 or w*h>40_000_000:
            raise ValueError('Single original PNG within pixel limit required')
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:im.load()
    return raw,(w,h)

def capture_note(c,style):
    tr=c['tr']
    if c.get('capture_image'):
        if style=='A':
            return tr('Original PNG digest verified; image omitted from this executive view.','원본 PNG 해시 일치 확인; 경영진 요약에는 이미지 미수록.')
        return tr('Original PNG digest matches receipt; actual filter scope remains unverified.','원본 PNG와 전사 기록의 해시 일치 확인; 실제 검색 적용 범위는 미확인.')
    return tr('Capture digest from retained receipt; image bytes not supplied to this render.','보존 기록의 캡처 해시만 사용; 이번 생성에는 이미지 원본 미제공.')

def dashboard_snapshot_content(d,lang):
    """Displayed populations only; do not infer actual filter application."""
    if lang not in ('KO','EN') or (d.get('kind'),d.get('cadence'),d.get('coverage'),d.get('intake_status'),d.get('filter_application'))!=('POC_DASHBOARD_RECEIPT','daily','PARTIAL','STRUCTURAL_ONLY','UNVERIFIED'):
        raise ValueError('Unsupported dashboard snapshot')
    tr=lambda en,kr:kr if lang=='KO' else en
    m=d['metrics'];cases=m['cases'];alerts=m['alerts']
    n,critical,closed=cases['total'],cases['critical'],cases['closed'];a,ac=alerts['total'],alerts['critical']
    stages=' / '.join(f"{x['name']} {x['critical']}/{x['total']}" for x in m['stages'])
    impact=next(x for x in m['stages'] if x['name']=='Exfiltration & Impact')
    et,ec=impact['total'],impact['critical']
    stage_cue=tr(f'Exfiltration & Impact label: {et} ({ec} Critical); effect unverified.',
                 f'Exfiltration & Impact 표시 {et}건(Critical {ec}건); 실제 결과 미확인.')
    if et:
        priority_check=tr('Verify transfer/impact with original records; reconcile fixed-day Case/Alert IDs and owners.',
                          '원본 전송·영향 기록으로 결과를 확인하고 고정 일간 Case/Alert ID·담당자를 대조합니다.')
    else:
        priority_check=tr('Reconcile fixed-day Case/Alert IDs and owners; verify original effects.',
                          '고정 일간 Case/Alert ID·담당자를 대조하고 원본 결과를 확인합니다.')
    return dict(cadence='daily',dashboard_snapshot=True,intake=True,source_digest=d['source_digest'],tr=tr,
      scope=f"{d['authorized_tenants'][0]} | UI {d['ui_date']} | Asia/Seoul",
      status=tr('Filtered Dashboard / PARTIAL / INTERNAL REVIEW','검색 조건 표시 Dashboard / 부분 검증 / 내부 검토'),
      headline=tr(f'Displayed Critical cases: {critical} of {n}',f'화면 표시 Critical Case: {n}건 중 {critical}건'),
      summary=tr(f'Displayed alerts {a} ({ac} Critical); filter scope unverified. ',f'표시 Alert {a}건(Critical {ac}건); 필터 범위 미확인. ')+stage_cue,
      sla=tr('New/closed/reopened cases, incident impact, SLA and trends: not assessed.','신규·종결·재개 Case, 사고 영향, SLA 및 추세: 미평가.'),
      decision=tr(f'Screen all displayed cases; prioritize {critical} Critical labels and suspected material harm.',f'표시 Case 전수 검토. Critical {critical}건 및 중대한 피해 의심 건 우선.'),
      owner=tr('SOC manager (proposed)','SOC 매니저 (제안)'),due=tr('Next shift (proposed)','차기 교대 (제안)'),
      action=priority_check,
      closure=tr('Log applied scope, clock, IDs and gaps; escalate suspected material harm promptly. No response executed.','적용 범위·시각·ID·공백을 기록하고 중대한 피해 의심 시 즉시 상향 보고합니다. 대응 미실행.'),
      labels=[tr('Cases: displayed total','Case: 표시 합계'),tr('Cases: Critical','Case: Critical'),tr('Cases: displayed closed','Case: 종결 표시'),tr('Alerts: displayed total','Alert: 표시 합계'),tr('Alerts: Critical','Alert: Critical')],
      values=[n,critical,closed,a,ac],sla_rows=[],review_rows=[],
      reasoning=tr('Counts overlap within each population. Stage labels do not prove attack success; closed is not closure throughput.','각 모집단 내부 부분집합은 중복됩니다. 단계 표시는 공격 성공 근거가 아니며 종결 표시는 종결 실적이 아닙니다.'),
      limits=tr('Not tenant-wide daily totals. Visible filter applicability, exact population and period membership unknown. Zero risky users/assets is not safety evidence.','Tenant 전체 일간 합계가 아닙니다. 검색식 적용·모집단·기간 소속 미확인. 위험 사용자·자산 0 표시는 안전 근거 아님.'),
      source=tr('Private transcription SHA-256: ','비공개 전사 SHA-256: ')+d['source_digest'],
      footer=tr('Scoped Dashboard snapshot | Internal review only','Dashboard 스냅샷 | 내부 검토용'),
      dashboard_method=[tr('Capture: ','캡처: ')+d['capture']['observed_at']+tr('; original hash in retained receipt.','; 보존 기록에 원본 해시 기재.'),
                        tr('Visible query (not verified applied): ','표시 검색식 (실제 적용 미검증): ')+d['visible_query'],
                        tr('Stage display (Critical/total): ','단계 표시 (Critical/합계): ')+stages,
                        'PNG SHA-256: '+d['capture']['sha256']])

def is_snapshot(c):
    return bool(c.get('queue_snapshot') or c.get('dashboard_snapshot'))

STYLE_LABELS={'A':('Executive brief','핵심 요약형'),'B':('Operational standard','표준 운영형'),'C':('Evidence detail','상세 분석형')}
def style_label(style,lang):
    if style not in STYLE_LABELS:raise ValueError('Unsupported report style')
    return style+' | '+STYLE_LABELS[style][lang=='KO']

def methodology(c):
    # This aggregate source supplies no record-level evidence; never manufacture an appendix.
    tr=c['tr']
    if c.get('dashboard_snapshot'):return c['dashboard_method']
    if c.get('queue_snapshot'):
        return [tr('Population: distinct visible open case IDs, one tenant; not the period incident population.','모집단: 단일 테넌트에서 조회된 고유 미종결 Case ID이며 기간 전체 사고 모집단이 아닙니다.'),
                tr('Time: requested local window only. Verify queue range, Created At predicate, browser zone, boundary and acquisition time; not verified here.','시각: 요청 현지 기간만 확인. 큐 범위·Created At 조건·브라우저 시간대·경계·조회 시각 검증 필요. 현재 미검증.'),
                tr('Severity: reported platform labels; verify original events and effect evidence before incident judgments.','심각도: 플랫폼 표시이며 사고 판단 전 원본 이벤트와 효과 증거를 확인합니다.'),
                c['source']]
    return [
        tr('Case stock: counts reconcile across lifecycle transitions; closing transitions may repeat a case. Unique closed cases require case IDs and a complete transition inventory.','Case 잔량은 상태 전환으로 대조합니다. 한 Case가 여러 차례 종결될 수 있어 고유 종결 건수에는 ID 및 전체 전환 기록이 필요합니다.'),
        tr('SLA: met / evaluable and evaluable / due are separate measures. Verify the contract, start/stop/pause clocks and missing timing records before declaring compliance.','SLA 충족/평가 가능과 평가 가능/전체 대상은 별도 지표입니다. 계약·시작/종료/일시정지 시각 및 누락 기록을 확인해야 준수를 판단할 수 있습니다.'),
        tr('Independent evidence needed: case and alert inventory, original event records, confirmed outcomes and effects, collection uptime and comparable baseline. None supplied by this aggregate.','독립 증거 필요: Case·Alert 목록, 원본 이벤트, 확인된 공격 결과·영향, 수집 가동률, 비교 기준. 현재 집계에는 미제공입니다.'),
        (tr('Input: private intake SHA-256 ','입력: 비공개 집계 SHA-256 ')+c['source_digest']) if c.get('intake') else tr('Input: pinned fictional aggregate SHA-256 ','입력: 고정 합성 집계 SHA-256 ')+FIXTURE_SHA256]

def report_title(c,style):
    """Cadence and reader are independent; a proposed action owner is not the reader."""
    tr=c['tr']; style_label(style,'EN')
    cadence={
        'daily':tr('Daily','일간'),
        'weekly':tr('Weekly','주간'),
        'monthly':tr('Monthly','월간'),
        'quarterly':tr('Quarterly','분기'),
        'halfYear':tr('Half-year','반기'),
        'annualRolling':tr('Rolling annual (12 months)','연간 (이동 12개월)'),
    }[c['cadence']]
    role={
        'A':tr('Executive security brief','경영진 보안 보고'),
        'B':tr('SOC operations report','보안 운영 보고'),
        'C':tr('Analyst evidence report','분석가 증거 보고'),
    }[style]
    return (tr('Daily Dashboard snapshot','일간 Dashboard 스냅샷') if c.get('dashboard_snapshot') else (cadence+tr(' queue snapshot',' 목록 스냅샷')) if c.get('queue_snapshot') else cadence)+' | '+role

def reader_focus(c,style):
    """Presentation-only role projection; do not alter validated facts."""
    tr=c['tr']; style_label(style,'EN')
    if c.get('dashboard_snapshot'):
        return {'A':(tr('Leadership decision','경영진 의사결정'),tr('Authorize SOC review and escalation of credible suspected harm; defer daily risk conclusions.','SOC 조사 및 신빙성 있는 피해 의심 시 상향 보고를 승인하고 일간 위험 판단을 유보합니다.')),
                'B':(tr('Operational priority','운영 우선순위'),tr('Assign priority review and verify the displayed scope.','우선 검토 담당을 지정하고 표시 범위를 검증합니다.')),
                'C':(tr('Investigation and proof limits','조사 및 입증 범위'),tr('Verify applied filter, clock, Case/Alert IDs and original effects.','실제 필터·시각·Case/Alert ID·원본 결과를 검증합니다.'))}[style]
    if c.get('queue_snapshot'):
        if c.get('recheck'):
            return {'A':(tr('Leadership decision','경영진 의사결정'),tr('Authorize source reconciliation; defer period risk and performance conclusions.','원천 대조를 승인하고 기간 위험·성과 판단을 유보합니다.')),
                    'B':(tr('Operational priority','운영 우선순위'),tr('Assign source reconciliation and retained priority-case review.','원천 대조 및 보존 우선 Case 검토 담당을 지정합니다.')),
                    'C':(tr('Investigation and proof limits','조사 및 입증 범위'),tr('Verify exact query, clock, retention and both source receipts.','정확한 검색·시각·보존 범위 및 두 원천 기록을 검증합니다.'))}[style]
        return {
            'A':(tr('Leadership decision','경영진 의사결정'),(tr('Authorize queue evidence review and escalation; defer monthly risk and service-performance judgments.','목록 증거 검토 및 상향 보고를 승인하고 월간 위험·서비스 성과 판단을 유보합니다.') if c['cadence']=='monthly' else tr('Authorize queue review and escalation; defer period risk and service-performance judgments.','목록 검토 및 상향 보고를 승인하고 해당 기간 위험·서비스 성과 판단을 유보합니다.'))),
            'B':(tr('Operational priority','운영 우선순위'),tr('Assign queue review and verify membership and actual effects.','목록 검토 담당을 배정하고 기간 소속과 실제 효과를 확인합니다.')),
            'C':(tr('Investigation and proof limits','조사 및 입증 범위'),tr('Verify stable IDs, filter clock, original events and retention.','고유 ID, 필터 시각, 원본 이벤트 및 보존 범위를 검증합니다.')),
        }[style]
    return {
        'A': (tr('Leadership decision','경영진 의사결정'),tr('Decide what must be reviewed; defer risk or investment conclusions until outcomes are verified.','검토할 사항을 결정하고 성과 검증 전 위험·투자 판단을 유보합니다.')),
        'B': (tr('Operational priority','운영 우선순위'),tr('Confirm responsibility, review checkpoint and closure evidence; distinguish unmet from unevaluated obligations.','담당·검토 시점·완료 근거를 확인하고 미충족과 미평가를 구분합니다.')),
        'C': (tr('Investigation and proof limits','조사 및 입증 범위'),tr('Reconcile stable Case/Alert IDs and source clocks; distinguish lifecycle transitions from verified effects.','Case/Alert 안정 ID와 원본 시각을 대조하고 상태 전환과 검증된 효과를 구분합니다.')),
    }[style]

def make_doc(c,lang,logo,path,style='B'):
    label=style_label(style,lang)
    d=Document();sec=d.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=Inches(.8);sec.bottom_margin=Inches(.72);sec.left_margin=sec.right_margin=Inches(.85)
    st=d.styles['Normal'];st.font.name='Arial';st.font.size=Pt(12);st.font.color.rgb=DColor.from_string(NAVY);st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'NanumGothic');st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.12
    tr=c['tr']; queue=bool(c.get('queue_snapshot'))
    def para(text,size=12,bold=False,color=NAVY,after=6,keep_next=False):
        p=d.add_paragraph();p.paragraph_format.space_after=Pt(max(3,after-2) if queue and style in 'BC' else after);p.paragraph_format.keep_with_next=keep_next;r=p.add_run(text);r.font.size=Pt(size);r.bold=bold;r.font.color.rgb=DColor.from_string(color);return p
    def heading(text):
        p=para(text,16,True,BLUE,5);p.paragraph_format.keep_with_next=True
    def table(headers,rows,widths,keep_next=False):
        t=d.add_table(rows=1,cols=len(headers));t.autofit=False
        for col,w in zip(t.columns,widths):col.width=Inches(w)
        for i,row in enumerate([headers]+list(rows)):
            cells=t.rows[0].cells if i==0 else t.add_row().cells
            for cell,value,width in zip(cells,row,widths):
                cell.width=Inches(width);p=cell.paragraphs[0];p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(3);p.paragraph_format.keep_with_next=keep_next
                r=p.add_run(str(value));r.font.size=Pt(11);r.bold=i==0;r.font.color.rgb=DColor.from_string('FFFFFF' if i==0 else NAVY)
                sh=DX('w:shd');sh.set(qn('w:fill'),NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
            t.rows[i]._tr.get_or_add_trPr().append(DX('w:cantSplit'))
            if i==0:
                t.rows[0]._tr.get_or_add_trPr().append(DX('w:tblHeader'))
                for cell in cells:cell.paragraphs[0].paragraph_format.keep_with_next=True
    hdr=sec.header.paragraphs[0];hdr.add_run().add_picture(io.BytesIO(logo),width=Inches(1.65));hdr.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    footer=sec.footer.paragraphs[0];r=footer.add_run(c.get('footer',tr('Fictional exercise | Not customer evidence','합성 검증용 | 고객 증거 아님'))+'    |    ');r.font.size=Pt(9);r.font.color.rgb=DColor.from_string(GRAY)
    field=DX('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    para(report_title(c,style),23,True,after=4);
    if style!='B':para(label,10,True,BLUE,4)
    para(c['scope'],10,False,GRAY,4);para(c['status'],10,True,BLUE,14)
    focus, question=reader_focus(c,style)
    heading(focus);para(c['headline'],15,True)
    if style=='C':
        para(question,11);para(c['reasoning'],11)
        para(c['limits'],11)
        if queue:
            heading(tr('Decision requested','필요한 결정'));para(c['decision'],12,True,keep_next=True)
            para(tr('Proposed owner / review: ','제안 담당 / 검토: ')+c['owner']+' / '+c['due'],10,True,GRAY)
    else:
        if style=='A' and is_snapshot(c):
            para(question,12,True)
        else:
            para(c['decision'],12,True);para(question,11)
        para(tr('Proposed owner / review: ','제안 담당 / 검토: ')+c['owner']+' / '+c['due'],10,True,GRAY)
    para(c['summary']);para(c['sla'])
    if style=='B':
        heading(tr('Follow-up and closure evidence','후속 조치 및 완료 근거'))
        para(c['action']);para(c['closure'])
    if is_snapshot(c):
        table([tr('Displayed metric','화면 지표') if c.get('dashboard_snapshot') else (tr('Retained severity','보존 심각도') if c.get('recheck') else tr('Platform severity','플랫폼 심각도')),tr('Observed count','조회 건수')],zip(c['labels'],c['values']),[4.5,2.07])
        if not (queue and style=='C'):para(c['reasoning'],11)
        if style!='A' and c['review_rows']:
            heading(tr('Proposed review routing','조사 업무 배정안'))
            para(tr('One group per leading title, not confirmed threats. C/H = Critical or High platform labels. Proposed roles and checks.','대표 제목별 1개 그룹, 확정 위협 아님. C/H = 플랫폼 Critical 또는 High. 담당·검증은 제안.'),10,keep_next=True)
            table([tr('Title cue','제목 단서'),tr('Cases','건수'),tr('C/H','C/H'),tr('Proposed review / proof','제안 담당 / 확인 근거')],c['review_rows'],[2.02,.72,.65,3.18],keep_next=True)
    elif style=='A':
        para(c['reasoning'],11)
        para(' | '.join(f'{k}: {v}' for k,v in c['sla_rows']),10)
    else:
        table([tr('Case activity','Case 활동'),tr('Count','건수')],zip(c['labels'],c['values']),[4.5,2.07])
        heading(tr('SLA assessment','SLA 평가'))
        table([tr('SLA measure','SLA 항목'),tr('Result','결과')],c['sla_rows'],[4.15,2.42],keep_next=style=='B')
        if style=='B':para(c['reasoning'],11,keep_next=True)
    if not is_snapshot(c):
        para(tr('Rates are not contractual compliance judgments.','두 비율은 계약상 준수 여부를 판정하지 않습니다.'),10,False,GRAY,keep_next=style=='B')
    if style=='C':
        heading(tr('Metric lineage and verification plan','지표 산출 및 검증 계획'))
        for item in methodology(c):para(item,11)
        if not queue:
            heading(tr('Decision requested','필요한 결정'));para(c['decision'],12,True,keep_next=True)
            para(tr('Proposed owner / review: ','제안 담당 / 검토: ')+c['owner']+' / '+c['due'],10,True,GRAY)
    if style!='B':
        heading(tr('Follow-up and closure evidence','후속 조치 및 완료 근거'))
        if style=='A' and is_snapshot(c):
            para(c['decision'],11,True)
        para(c['action']);para(c['closure'])
    heading(tr('Limits and source','한계 및 출처'))
    if style!='C':para(c['limits'],11,keep_next=style=='B')
    para(c['source'],9,False,GRAY)
    if c.get('dashboard_snapshot'):
        para(capture_note(c,style),10,False,GRAY)
        if style!='A' and c.get('capture_image'):
            raw,(w,h)=c['capture_image']
            d.add_page_break()
            heading(tr('Original Dashboard capture','Dashboard 원본 캡처'))
            d.add_picture(io.BytesIO(raw),width=Inches(min(6.57,6.7*w/h)))
            para(c['dashboard_method'][0],10)
            para(c['dashboard_method'][3],9,False,GRAY)
            para(capture_note(c,style),10)
    d.save(path)
def textbox(sl,x,y,w,h,text,size=18,bold=False,color=NAVY):
    sh=sl.shapes.add_textbox(I(x),I(y),I(w),I(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=I(0);tf.margin_top=tf.margin_bottom=I(0)
    for i,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();r=p.add_run();r.text=line;r.font.name='Arial';r.font.size=P(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color);ea=OxmlElement('a:ea');ea.set('typeface','NanumGothic');r._r.get_or_add_rPr().append(ea)
    return sh
def make_ppt(c,template,path,style='B'):
    label=style_label(style,'KO' if c['tr']('EN','KO')=='KO' else 'EN')
    p=Presentation(template)
    for s in list(p.slides._sldIdLst):p.part.drop_rel(s.rId);p.slides._sldIdLst.remove(s)
    layout=next(l for l in p.slide_layouts if l.name=='SC Blank');tr=c['tr']
    def page(title):
        sl=p.slides.add_slide(layout);textbox(sl,.65,.42,12,.65,title,28,True);textbox(sl,.67,1.14,12,.35,c['scope']+' | '+c['status'],12,color=GRAY);
        if style!='B':textbox(sl,10.1,.12,2.55,.22,label,9,True,BLUE)
        return sl
    def table(sl,x,y,w,h,headers,rows,widths,size=15):
        rows=list(rows);t=sl.shapes.add_table(len(rows)+1,len(headers),I(x),I(y),I(w),I(h)).table
        for col,width in zip(t.columns,widths):col.width=I(width)
        for i,row in enumerate([headers]+rows):
            for j,v in enumerate(row):
                cell=t.cell(i,j);cell.fill.solid();cell.fill.fore_color.rgb=RGBColor.from_string(NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'))
                cell.margin_left=I(.12);cell.margin_right=I(.08);cell.margin_top=cell.margin_bottom=I(.04);cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                par=cell.text_frame.paragraphs[0];r=par.add_run();r.text=str(v);r.font.name='Arial';r.font.size=P(size);r.font.bold=i==0;r.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else NAVY)
                ea=OxmlElement('a:ea');ea.set('typeface','NanumGothic');r._r.get_or_add_rPr().append(ea)
    focus,question=reader_focus(c,style)
    sl=page(c['headline']);textbox(sl,.67,1.55,12,.26,report_title(c,style)+' | '+focus,12,True,BLUE)
    textbox(sl,.67,1.89,12,.66,question if style=='C' or (style=='A' and is_snapshot(c)) else c['decision'],16,True)
    textbox(sl,.67,2.57,12,.49,c['summary'],14)
    table(sl,.67,3.08,5.8,2.4,[tr('Displayed metric','화면 지표') if c.get('dashboard_snapshot') else (tr('Retained severity','보존 심각도') if c.get('recheck') else tr('Platform severity','플랫폼 심각도')) if c.get('queue_snapshot') else tr('Case activity','Case 활동'),tr('Count','건수')],zip(c['labels'],c['values']),[4.3,1.5],15)
    textbox(sl,6.85,3.12,5.65,.35,tr('Not assessed','미평가') if is_snapshot(c) else tr('SLA assessment','SLA 평가'),16,True,BLUE)
    if style=='B':
        textbox(sl,6.85,3.53,5.65,.95,c['sla'],14)
        textbox(sl,6.85,4.52,5.65,.28,tr('Priority action (proposed)','우선 조치 (권고)'),13,True,BLUE)
        textbox(sl,6.85,4.82,5.65,.78,c['action'],13)
    else:
        textbox(sl,6.85,3.58,5.65,1.4,c['sla'],18)
        textbox(sl,6.85,5.0,5.65,.46,tr('No comparable baseline or confirmed compromise count.','비교 기준 및 확정 침해 건수 미확인.'),12,color=GRAY)
    textbox(sl,.67,5.72,12,.3,tr('Decision requested / proposed owner','필요한 결정 / 제안 담당') if style=='C' else tr('Proposed owner / review','제안 담당 / 검토'),14,True,BLUE)
    textbox(sl,.67,6.05,12,.65,c['decision']+' | '+c['owner'] if style=='C' else c['owner']+' | '+c['due'],16,True)
    if style=='A':
        sl=page(tr('Decision follow-up and metric basis','후속 결정 및 지표 근거'))
        textbox(sl,.67,1.57,12,.48,c['decision'] if is_snapshot(c) else question,13,True,BLUE)
        textbox(sl,.67,2.06,12,.30,c['reasoning'],12)
        if is_snapshot(c):
            textbox(sl,.67,2.40,5.55,3.25,c['sla'],18)
        else:
            table(sl,.67,2.40,5.55,3.65,[tr('SLA measure','SLA 항목'),tr('Result','결과')],c['sla_rows'],[3.5,2.05],14)
        textbox(sl,6.48,2.40,6.05,.55,c['owner']+' | '+c['due'],14,True,BLUE)
        textbox(sl,6.48,3.02,6.05,1.1,c['action'],15)
        textbox(sl,6.48,4.25,6.05,1.55,c['closure'],14)
        textbox(sl,.67,6.00 if c.get('queue_snapshot') else 6.13,12,.49 if c.get('queue_snapshot') else .59,c['limits'],12,color=GRAY)
        if c.get('queue_snapshot'):
            textbox(sl,.67,6.53,12,.48,c['source'],12,color=GRAY)
        else:textbox(sl,.67,6.76,12,.20,c['source'],9,color=GRAY)
        if c.get('dashboard_snapshot'):
            textbox(sl,.67,5.67,5.55,.42,capture_note(c,style),11,color=GRAY)
        p.save(path);return
    if c.get('queue_snapshot') and c['review_rows']:
        sl=page(tr('Proposed review routing','조사 업무 배정안'))
        textbox(sl,.67,1.60,12,.65,tr('One group per visible leading title; not confirmed threats. C/H = platform Critical or High. Roles and checks proposed.','조회 대표 제목별 1개 그룹, 확정 위협 아님. C/H = 플랫폼 Critical 또는 High. 담당·검증은 제안.'),15)
        table(sl,.67,2.30,12,3.80,[tr('Title cue','제목 단서'),tr('Cases','건수'),tr('C/H','C/H'),tr('Proposed review / proof','제안 담당 / 확인 근거')],c['review_rows'],[3.3,1.0,1.0,6.7],14)
        textbox(sl,.67,6.28,12,.55,tr('Inspect all associated Alerts; never infer additional Alerts from the title suffix.','연관 Alert 전체를 조사하며 제목의 추가 건수 표기에서 Alert 수를 추론하지 않습니다.'),12,color=GRAY)
    if not is_snapshot(c):
        sl=page(tr('Service activity and SLA assessment','운영 활동 및 SLA 평가'))
        textbox(sl,.67,1.68,6.1,.4,tr('Case stock and transitions (count)','Case 잔량 및 전환 (건)'),18,True)
        cd=CategoryChartData();cd.categories=c['labels'];cd.add_series(tr('Count','건수'),c['values'])
        ch=sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,I(.65),I(2.15),I(6.05),I(3.45),cd).chart
        ch.has_legend=False;ch.has_title=False;ch.value_axis.minimum_scale=0
        ch.category_axis.reverse_order=True;ch.category_axis.tick_labels.font.size=P(12);ch.value_axis.tick_labels.font.size=P(11)
        ch.series[0].format.fill.solid();ch.series[0].format.fill.fore_color.rgb=RGBColor.from_string(BLUE);ch.series[0].format.line.fill.background()
        ch.plots[0].has_data_labels=True;ch.plots[0].data_labels.position=XL_LABEL_POSITION.OUTSIDE_END;ch.plots[0].data_labels.font.size=P(12)
        table(sl,7.02,1.78,5.65,3.8,[tr('SLA measure','SLA 항목'),tr('Result','결과')],c['sla_rows'],[3.55,2.10],15)
        textbox(sl,.67,5.88,12,.75,c['reasoning'],16)
    if style=='C':
        sl=page(tr('Metric lineage and verification plan','지표 산출 및 검증 계획'))
        for y,item in zip((1.80,3.05,4.30,5.55),methodology(c)):textbox(sl,.67,y,12,1.1,item,16 if y<5.55 else 12)
    sl=page(tr('Required follow-up and closure evidence','필요 후속 조치 및 완료 근거'))
    textbox(sl,.67,1.60,12,.48,question if style=='B' else tr('Recommended follow-up; no verified response effect.','권고 후속 조치; 검증된 대응 효과 없음.'),13,True,BLUE)
    textbox(sl,.67,2.12,12,.35,tr('Proposed role / review: ','제안 담당 / 검토: ')+c['owner']+' / '+c['due'],15,True,BLUE)
    if style=='B':
        textbox(sl,.67,2.53,12,.77,tr('Priority action is stated on slide 1; verify its completion using the criteria below.','우선 조치는 첫 슬라이드에 기재했습니다. 아래 조건으로 완료 여부를 확인합니다.'),15,False,GRAY)
    else:
        textbox(sl,.67,2.53,12,.77,c['action'],17,True)
    textbox(sl,.67,3.42,12,.35,tr('Closure criteria','완료 조건'),15,True,BLUE)
    textbox(sl,.67,3.9,12,.95,c['closure'],16)
    textbox(sl,.67,5.0,12,.35,tr('Limits','한계'),15,True,BLUE)
    textbox(sl,.67,5.45,12,.92 if c.get('dashboard_snapshot') else 1.0,c['limits'],16);textbox(sl,.67,6.48 if c.get('queue_snapshot') else 6.57,12,.48 if c.get('queue_snapshot') else .25,c['source'],12 if c.get('queue_snapshot') else 10,color=GRAY)
    if c.get('dashboard_snapshot'):
        if c.get('capture_image'):
            raw,(w,h)=c['capture_image']
            sl=page(tr('Original Dashboard capture','Dashboard 원본 캡처'))
            scale=min(11.8/w,4.2/h)
            sl.shapes.add_picture(io.BytesIO(raw),I((13.333-w*scale)/2),I(1.55),width=I(w*scale),height=I(h*scale))
            textbox(sl,.67,5.82,12,.38,c['dashboard_method'][0],11,color=GRAY)
            textbox(sl,.67,6.21,12,.30,capture_note(c,style),11,color=GRAY)
            textbox(sl,.67,6.56,12,.28,c['dashboard_method'][3],10,color=GRAY)
        else:
            textbox(sl,.67,6.38,12,.18,capture_note(c,style),9,color=GRAY)
    p.save(path)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('template',type=Path);p.add_argument('logos',type=Path);p.add_argument('out',type=Path);p.add_argument('--profile',choices=['finance','public','healthcare','manufacturing','it']);p.add_argument('--style',choices=['A','B','C'],default='B');p.add_argument('--intake-sha256');p.add_argument('--queue-snapshot-sha256');p.add_argument('--queue-recheck',type=Path);p.add_argument('--queue-recheck-sha256');p.add_argument('--dashboard-snapshot-sha256');p.add_argument('--dashboard-capture',type=Path);p.add_argument('--tenant');p.add_argument('--evidence-root',type=Path);a=p.parse_args()
    snapshot=bool(a.queue_snapshot_sha256 or a.dashboard_snapshot_sha256)
    dashboard=bool(a.dashboard_snapshot_sha256)
    if bool(a.queue_recheck)!=bool(a.queue_recheck_sha256) or (a.queue_recheck and (not a.queue_snapshot_sha256 or dashboard)):p.error('Queue recheck requires both path and digest with queue snapshot mode')
    if a.dashboard_capture and not dashboard:p.error('Original Dashboard capture requires Dashboard snapshot mode')
    if dashboard and a.queue_snapshot_sha256:p.error('Select only one snapshot type')
    intake=bool(a.intake_sha256 or a.tenant or a.evidence_root)
    if snapshot:
        if not a.tenant or a.intake_sha256 or a.evidence_root or a.profile:
            p.error('Queue snapshot requires digest and tenant; no lifecycle inputs or industry profile')
        os.umask(0o077)
        from period_intake import load_open_queue_snapshot, load_dashboard_snapshot, attach_queue_recheck
        d=load_dashboard_snapshot(a.source,a.dashboard_snapshot_sha256,a.tenant) if dashboard else load_open_queue_snapshot(a.source,a.queue_snapshot_sha256,a.tenant)
        if a.queue_recheck:d=attach_queue_recheck(d,load_open_queue_snapshot(a.queue_recheck,a.queue_recheck_sha256,a.tenant))
        data={d['cadence']:d}
    elif intake:
        if not all((a.intake_sha256,a.tenant,a.evidence_root)) or a.profile: p.error('Private intake requires digest, tenant, evidence root and no industry profile')
        os.umask(0o077)
        from period_intake import load_intake
        d=load_intake(a.source,a.intake_sha256,a.tenant,a.evidence_root);data={d['cadence']:d}
    else:data=load_fixture(a.source)
    capture=verified_dashboard_png(a.dashboard_capture,d) if a.dashboard_capture else None
    if a.profile:
        from industry_profiles import load_profiles, select_industry, append_doc, append_ppt
        profiles=load_profiles(Path(__file__).with_name('industry_profiles.json'))
    a.out.mkdir(exist_ok=False)
    with zipfile.ZipFile(a.logos) as z:logo=z.read('SC_Horizontal_full-color-black.png')
    for k,d in data.items():
        if not intake and not snapshot:assert d['kind']=='FICTIONAL' and d['coverage']=='PARTIAL' and d['authorized_tenants']==['EXAMPLE-B'] and d['cadence']==k
        for lang in ('KO','EN'):
            c=dashboard_snapshot_content(d,lang) if dashboard else queue_snapshot_content(d,lang) if snapshot else intake_content(d,lang) if intake else content(k,d,lang)
            if capture:c['capture_image']=capture
            stem=a.out/f'{k}_{lang}';make_doc(c,lang,logo,stem.with_suffix('.docx'),style=a.style);make_ppt(c,a.template,stem.with_suffix('.pptx'),style=a.style)
            if a.profile:
                industry=select_industry(d,profiles,a.profile,lang);append_doc(stem.with_suffix('.docx'),industry,lang);append_ppt(stem.with_suffix('.pptx'),industry,lang)
    files=list(a.out.glob('*.docx'))+list(a.out.glob('*.pptx'));assert len(files)==(4 if intake or snapshot else 24)
    manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    for f in files:
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None
            if capture and a.style!='A':
                prefix='word/media/' if f.suffix=='.docx' else 'ppt/media/'
                if not any(z.read(n)==capture[0] for n in z.namelist() if n.startswith(prefix)):
                    raise ValueError('Original capture bytes missing from output')
    (a.out/'SHA256.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
