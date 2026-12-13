"""Private template inputs; fictional aggregate reporting only."""
import argparse, json, io, zipfile, hashlib
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor as DColor
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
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
    ko=lang=='KO'; m=d['metrics']; s=m['sla']; a=MODULES[k]; pick=lambda i:a[i+int(ko)]
    tr=lambda en,kr:kr if ko else en
    labels=[tr('Opening open','기초 미종결'),tr('New cases','신규 Case'),tr('Reopen transitions','재개 전환'),tr('Close transitions','종결 전환'),tr('Ending open','기말 미종결')]
    values=[m[x] for x in ['opening_open','new_cases','reopen_transitions','close_transitions','ending_open']]
    start,end=d['start'][:10],d['end'][:10]
    summary=tr(f"Open stock moved from {values[0]} to {values[-1]}. {values[1]} new cases and {values[3]} close transitions were recorded in the fictional fixture.",f"합성 자료에서 미종결은 {values[0]}건에서 {values[-1]}건으로 변화했습니다. 신규 Case {values[1]}건, 종결 전환 {values[3]}건입니다.")
    sla=tr(f"{s['met']}/{s['evaluable']} evaluable met ({s['ratio']:.2%}); {s['unknown']}/{s['due']} due obligations unknown. Contract target not supplied.",f"평가 가능 {s['evaluable']}건 중 {s['met']}건 충족({s['ratio']:.2%}); 전체 평가 대상 {s['due']}건 중 {s['unknown']}건 미확인. 계약 목표 미제공.")
    lim=tr('No verified case inventory, original events, compromise, business impact, source uptime or comparable baseline. Close transitions are not distinct closed cases.','검증된 Case 목록·원본 이벤트·침해·사업 영향·수집원 가동률·비교 기준이 없습니다. 종결 전환은 고유 종결 Case 수가 아닙니다.')
    return dict(title=pick(0),decision=pick(2),owner=pick(4),due=pick(6),action=pick(8),labels=labels,values=values,summary=summary,sla=sla,limits=lim,scope=f'EXAMPLE-B | {start} - {end} UTC [start,end)',status=tr('FICTIONAL / PARTIAL / AUTHOR REVIEW ONLY','합성 자료 / 부분 검증 / 자체 검토'),source=f'ROLLUP_VALIDATED_RESULTS.json / {k}',tr=tr)
def make_doc(c,lang,logo,path):
    d=Document();sec=d.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.7);sec.left_margin=sec.right_margin=Inches(.8)
    st=d.styles['Normal'];st.font.name='Arial';st.font.size=Pt(12);st.font.color.rgb=DColor.from_string(NAVY);st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'NanumGothic');st.paragraph_format.space_after=Pt(9);st.paragraph_format.line_spacing=1.15
    d.add_picture(io.BytesIO(logo),width=Inches(1.9))
    p=d.add_paragraph(c['status']);p.runs[0].font.size=Pt(9);p.runs[0].font.color.rgb=DColor.from_string(BLUE)
    p=d.add_paragraph();r=p.add_run(c['title']);r.bold=True;r.font.size=Pt(22)
    d.add_paragraph(c['scope']);d.add_paragraph(c['summary']);d.add_paragraph(c['decision']).runs[0].bold=True
    tr=c['tr']
    d.add_paragraph(tr('Owner / review: ','담당 / 검토: ')+c['owner']+' / '+c['due'])
    d.add_heading(tr('Case activity','Case 활동'),level=2)
    t=d.add_table(rows=0,cols=2);t.style='Light Shading Accent 1'
    for l,v in zip(c['labels'],c['values']):
        cells=t.add_row().cells;cells[0].text=l;cells[1].text=str(v)
        for cell in cells:
            cell.paragraphs[0].paragraph_format.space_before=Pt(4);cell.paragraphs[0].paragraph_format.space_after=Pt(4)
    d.add_heading('SLA',level=2);d.add_paragraph(c['sla'])
    d.add_heading(tr('Recommended next action','다음 권고 조치'),level=2);d.add_paragraph(c['action']);d.add_paragraph(tr('Completion: documented evidence; not executed.','완료 기준: 근거 자료 확인 및 기록. 미실행.'))
    d.add_heading(tr('Limits and source','한계 및 출처'),level=2);d.add_paragraph(c['limits']);p=d.add_paragraph(c['source']);p.runs[0].font.size=Pt(9)
    sec.footer.paragraphs[0].text=tr('Internal template exercise | not customer evidence','내부 양식 검증용 | 고객 증거 아님');d.save(path)
def textbox(sl,x,y,w,h,text,size=18,bold=False,color=NAVY):
    sh=sl.shapes.add_textbox(I(x),I(y),I(w),I(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=I(0);tf.margin_top=tf.margin_bottom=I(0)
    for i,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();r=p.add_run();r.text=line;r.font.name='Arial';r.font.size=P(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color);ea=OxmlElement('a:ea');ea.set('typeface','NanumGothic');r._r.get_or_add_rPr().append(ea)
    return sh
def make_ppt(c,template,path):
    p=Presentation(template)
    for s in list(p.slides._sldIdLst):p.part.drop_rel(s.rId);p.slides._sldIdLst.remove(s)
    layout=next(l for l in p.slide_layouts if l.name=='SC Blank');tr=c['tr']
    def page(title):
        sl=p.slides.add_slide(layout);textbox(sl,.55,.23,12.2,.65,title,28,True);textbox(sl,.57,.98,12,.35,c['scope'],13,color=GRAY);textbox(sl,.57,1.34,12,.32,c['status'],12,True,BLUE);return sl
    sl=page(c['title']);textbox(sl,.58,1.79,12.1,.85,c['summary'],22,True);textbox(sl,.6,2.67,12,.68,c['decision']+' | '+c['owner'],17,True,BLUE)
    for i,(label,value) in enumerate(zip(c['labels'],c['values'])):
        x=.65+i*2.45;textbox(sl,x,3.47,2.3,.5,label,15,color=GRAY);textbox(sl,x,3.97,2.3,.7,str(value),32,True,BLUE)
    textbox(sl,.65,4.8,12,1.1,c['sla'],18);textbox(sl,.65,6.05,12,.55,tr('Close transitions ≠ unique closed cases.','종결 전환 수 ≠ 고유 종결 Case 수.'),14,color=GRAY)
    sl=page(tr('Decision and evidence required','의사결정 및 필요 근거'));textbox(sl,.6,1.88,12.1,.92,c['decision'],23,True);textbox(sl,.6,3.0,12,1,c['action'],20);textbox(sl,.6,4.08,12,.65,c['owner']+' / '+c['due'],18,True,BLUE);textbox(sl,.6,4.89,12,1.1,c['limits'],16,color=GRAY);textbox(sl,.6,6.23,12,.4,c['source'],12,color=GRAY);p.save(path)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('template',type=Path);p.add_argument('logos',type=Path);p.add_argument('out',type=Path);p.add_argument('--profile',choices=['finance','public','healthcare','manufacturing','it']);a=p.parse_args();data=load_fixture(a.source)
    if a.profile:
        from industry_profiles import load_profiles, select_industry, append_doc, append_ppt
        profiles=load_profiles(Path(__file__).with_name('industry_profiles.json'))
    a.out.mkdir(exist_ok=False)
    with zipfile.ZipFile(a.logos) as z:logo=z.read('SC_Horizontal_full-color-black.png')
    for k,d in data.items():
        assert d['kind']=='FICTIONAL' and d['coverage']=='PARTIAL' and d['authorized_tenants']==['EXAMPLE-B'] and d['cadence']==k
        for lang in ('KO','EN'):
            c=content(k,d,lang);stem=a.out/f'{k}_{lang}';make_doc(c,lang,logo,stem.with_suffix('.docx'));make_ppt(c,a.template,stem.with_suffix('.pptx'))
            if a.profile:
                industry=select_industry(d,profiles,a.profile,lang);append_doc(stem.with_suffix('.docx'),industry,lang);append_ppt(stem.with_suffix('.pptx'),industry,lang)
    files=list(a.out.glob('*.docx'))+list(a.out.glob('*.pptx'));assert len(files)==24
    manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    for f in files:
        with zipfile.ZipFile(f) as z:assert z.testzip() is None
    (a.out/'SHA256.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
