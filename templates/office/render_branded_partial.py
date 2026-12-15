"""Private-ledger Office rendering. Source template and logo are supplied at runtime."""
import argparse, hashlib, io, json, re, subprocess, zipfile
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement

NAVY='0A182D'; BLUE='1F59E0'; GRAY='536170'; ORANGE='F05B2A'
LABELS={
 'KO':dict(customer='고객용 조사 보고서',analyst='분석가용 상세 보고서',executive='관리자용 조사 요약',assessment='판정 및 영향',observed='주요 확인 내용',actions='권고 조치 및 완료 조건',limits='조사 범위와 미확인 사항',alerts='Alert별 판정',trace='증거 연결 및 원본 필드',source='조회 출처',unknown='침해 여부 미확인',note='부분 조사 · 대응 미실행 · 사람 검토 전',action='권고',priority='우선순위',target='대상',owner='담당',completion='완료 조건',escalation='상향 조건',decision='판정',platform='플랫폼 판정',score='점수',state='상태',ref='근거',review='자료 유형 및 조사 상태'),
 'EN':dict(customer='Customer investigation report',analyst='Analyst investigation report',executive='Executive investigation brief',assessment='Assessment and impact',observed='Key findings',actions='Recommended actions and closure criteria',limits='Scope and unresolved questions',alerts='Alert dispositions',trace='Evidence lineage and source fields',source='Source view',unknown='Compromise unconfirmed',note='Partial review · No response executed · Human review pending',action='Action',priority='Priority',target='Target',owner='Owner',completion='Closure',escalation='Escalate when',decision='Disposition',platform='Platform verdict',score='Score',state='State',ref='Basis',review='Data type and review status')}

def validate(path,validator):
    cmd=['node','--input-type=module','-e','import {pathToFileURL} from "node:url"; import fs from "node:fs"; const {validateLedger}=await import(pathToFileURL(process.argv[1])); console.log(JSON.stringify(validateLedger(JSON.parse(fs.readFileSync(process.argv[2],"utf8")))));',str(validator.resolve()),str(path.resolve())]
    return json.loads(subprocess.check_output(cmd,text=True))

def font(lang): return 'NanumGothic' if lang=='KO' else 'Arial'
def run(p,t,lang,size=10,bold=False,color=NAVY):
    r=p.add_run(str(t));r.font.name=font(lang);r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),font(lang));r.font.size=Pt(size);r.bold=bold;r.font.color.rgb=RGBColor.from_string(color);return r

def para(d,t,lang,size=10,bold=False,color=NAVY,after=5):
    p=d.add_paragraph();p.paragraph_format.space_after=Pt(after);p.paragraph_format.line_spacing=1.12;run(p,t,lang,size,bold,color);return p

def head(d,t,lang):
    p=para(d,t,lang,14,True,BLUE,5);p.paragraph_format.keep_with_next=True;return p

def table(d,headers,rows,lang):
    t=d.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for i,h in enumerate(headers):run(t.rows[0].cells[i].paragraphs[0],h,lang,9,True)
    for row in rows:
        for cell,val in zip(t.add_row().cells,row):run(cell.paragraphs[0],val,lang,9)

def idx(rows): return {x['id']:x for x in rows}
def meta(l):
    s=l['scope'];d=next(x for x in l['decisions'] if x['scope_type']=='CASE');return f"{s['case_id']} | {s['data_kind']} / {s['status']} | {d['verdict']} / {d['outcome']} / {d['confidence']}"
def rows(l,v):
    dd=idx(l['decisions']);return [[d['scope_id'],str(d.get('score','—')),d.get('platform_verdict','—'),d['verdict']+' / '+d['outcome']] for d in (dd[i] for i in v['decision_ids']) if d['scope_type']=='ALERT']
def claim_lines(l,v,ids):
    cc=idx(l['claims']);return [f"{i} · {cc[i]['status']}  {v['claim_text'][i]}" for i in ids]
def action_lines(l,v,a,lab):
    target=idx(l['entities'])[a['target_id']].get('label',a['target_id']); display=v.get('action_display',{}).get(a['id'],{});return [f"{a['id']} · {a['priority']} | {display.get('owner',a['role_id'])} | {target}",v['action_text'][a['id']],f"{lab['completion']}: {display.get('completion',a['completion'])}",f"{lab['escalation']}: {display.get('escalation',a['escalation'])} | {lab['ref']}: {', '.join(a['reason_claim_ids'])}"]
def make_doc(l,lang,aud,logo,out):
    v=l['views'][lang][aud];lab=LABELS[lang];s=l['scope'];d=Document();sec=d.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.left_margin=sec.right_margin=Inches(.72);sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.72)
    p=sec.header.paragraphs[0];p.add_run().add_picture(io.BytesIO(logo),width=Inches(1.75));run(p,'     '+s['case_id']+'  /  '+s['data_kind'],lang,9,False,GRAY)
    run(sec.footer.paragraphs[0],lab['note']+'  |  '+s['case_id'],lang,8,False,GRAY)
    para(d,lab[aud],lang,12,True,BLUE);para(d,lab['unknown'],lang,24,True,after=4);para(d,meta(l),lang,10,True,GRAY);para(d,f"{s['site']} / {s['tenant']} | {len(s['accessible_alert_ids'])+len(s['unavailable_alert_ids'])}/{s['expected_total']} alerts accounted | score {s.get('score','—')}",lang,10,False,GRAY,12)
    head(d,lab['assessment'],lang)
    ids=v['claim_ids']; summary=ids[:1]+ids[-2:] if len(ids)>2 else ids
    for i in dict.fromkeys(summary):para(d,v['claim_text'][i]+f" [{i}]",lang,11,after=8)
    head(d,'지금 필요한 결정' if lang=='KO' else 'Decision requested',lang)
    para(d,v.get('decision_request',lab['note']),lang,11,True,after=10)
    head(d,'우선 조치' if lang=='KO' else 'Immediate next steps',lang)
    for aid in v['action_ids']:
        a=idx(l['actions'])[aid];lines=action_lines(l,v,a,lab);para(d,lines[0],lang,10,True,BLUE,3);para(d,lines[1],lang,10,after=7)
    d.add_page_break();head(d,lab['alerts'],lang);table(d,['ID',lab['score'],lab['platform'],lab['decision']],rows(l,v),lang)
    head(d,lab['observed'],lang)
    for i in ids:
        if i in summary:continue
        para(d,v.get('claim_titles',{}).get(i,i)+f" [{i}]",lang,11,True,BLUE,3);para(d,v['claim_text'][i],lang,10,after=8)
    head(d,lab['actions'],lang)
    for aid in v['action_ids']:
        a=idx(l['actions'])[aid];lines=action_lines(l,v,a,lab);para(d,lines[0],lang,10,True,BLUE,3);para(d,lines[2]+'\n'+lines[3],lang,9,False,GRAY,5)
    if aud=='analyst':
        d.add_page_break();head(d,lab['trace'],lang)
        for c in l['claims']:
            para(d,f"{c['id']} → {', '.join(c['observation_ids']) or '—'} | contrary: {', '.join(c['contrary_ids']) or '—'}",lang,9,True)
        for o in l['observations']:
            para(d,f"{o['id']} | {o['source_type']} | {o['record_id']}\n{o['field']}: {o['value']}\nOriginal: {o['original_time'] or 'not recorded'} | Display: {o['display_time'] or 'not recorded'}",lang,9,after=6)
        head(d,lab['limits'],lang)
        for q in l['coverage']:para(d,f"{q['id']} | {q['status']} | {q['source']}\n{q['filters']} | {q['zone']} | count: {q['result_count']}\n{q['limitations']}",lang,10,after=9)
        para(d,'Ledger scope snapshot: '+s['snapshot'],lang,9,False,GRAY)
        para(d,'No source screenshot retained in this run. Embedded values are not independently verified original events.',lang,10)
    d.save(out/f"{s['case_id']}_{aud}_{lang}.docx")

def make_deck(l,lang,template,out):
    v=l['views'][lang]['executive'];lab=LABELS[lang];s=l['scope'];p=Presentation(template)
    # Remove all source sample slides, preserve actual master and layouts.
    for sid in list(p.slides._sldIdLst):p.part.drop_rel(sid.rId);p.slides._sldIdLst.remove(sid)
    layout=next(x for x in p.slide_layouts if x.name=='SC Blank')
    def txt(sl,x,y,w,h,t,size=20,bold=False,color=NAVY):
        f=sl.shapes.add_textbox(I(x),I(y),I(w),I(h)).text_frame;f.word_wrap=True;f.margin_left=I(.02);f.margin_right=I(.02);f.margin_top=I(.01);f.margin_bottom=I(.01);r=f.paragraphs[0].add_run();r.text=t;r.font.name=font(lang);r.font.size=P(size);r.font.bold=bold;r.font.color.rgb=C.from_string(color)
        ep=r._r.get_or_add_rPr();ea=OxmlElement('a:ea');ea.set('typeface',font(lang));ep.append(ea)
    def new(title,sub):
        sl=p.slides.add_slide(layout);txt(sl,.75,.35,11.9,.62,title,29,True);txt(sl,.75,1.02,11.8,.4,sub,12,False,GRAY);return sl
    def content(sl,lines,start=1.65,size=19):
        # Allocate vertical space proportionally to text length, within content bounds.
        units=[max(1,(len(x)+72)//73) for x in lines];height=5.0/sum(units);y=start
        for x,u in zip(lines,units):h=height*u;txt(sl,.8,y,11.7,h-.08,x,size);y+=h
    sl=new(lab['unknown'],meta(l));txt(sl,.8,1.6,2.6,.85,str(s.get('score','—')),46,True,BLUE);txt(sl,.82,2.5,2.6,.5,'Case score',15,False,GRAY);txt(sl,3.5,1.6,8.7,1.7,v['claim_text'][v['claim_ids'][0]],23,True);txt(sl,.8,3.55,11.6,1.5,v['claim_text'][v['claim_ids'][-1]],20);txt(sl,.8,5.2,11.6,1.35,v.get('decision_request',lab['note']),19,True,BLUE)
    ids=v['claim_ids'][1:-1]
    for j in range(0,len(ids),2):
        chunk=ids[j:j+2]; title=v.get('claim_titles',{}).get(chunk[0],lab['observed']);sl=new(title,meta(l));y=1.55
        for i in chunk:
            txt(sl,.8,y,11.7,.45,v.get('claim_titles',{}).get(i,i)+f" [{i}]",18,True,BLUE);txt(sl,.8,y+.48,11.7,1.75,v['claim_text'][i],21);y+=2.35
    sl=new(lab['alerts'],meta(l));rs=rows(l,v);t=sl.shapes.add_table(len(rs)+1,4,I(.8),I(1.65),I(11.6),I(3.8)).table
    for j,w in enumerate([1.3,1.2,3.9,5.2]):t.columns[j].width=I(w)
    for r,vals in enumerate([['ID',lab['score'],lab['platform'],lab['decision']]]+rs):
        for j,val in enumerate(vals):
            c=t.cell(r,j);c.fill.solid();c.fill.fore_color.rgb=C.from_string(BLUE if r==0 else ('F1F1F4' if r%2 else 'FFFFFF'));f=c.text_frame;f.word_wrap=True;p0=f.paragraphs[0];rr=p0.add_run();rr.text=val;rr.font.name=font(lang);rr.font.size=P(18);rr.font.bold=r==0;rr.font.color.rgb=C.from_string('FFFFFF' if r==0 else NAVY)
    txt(sl,.8,5.8,11.6,.8,lab['note'],15,False,GRAY)
    for j in range(0,len(v['action_ids']),2):
        aids=v['action_ids'][j:j+2];sl=new((('우선 대응' if lang=='KO' else 'Priority response') if j==0 else ('후속 확인' if lang=='KO' else 'Follow-up verification')),meta(l));y=1.55
        for aid in aids:
            lines=action_lines(l,v,idx(l['actions'])[aid],lab);txt(sl,.8,y,11.7,.48,lines[0],18,True,BLUE);txt(sl,.8,y+.5,11.7,.9,lines[1],19);txt(sl,.8,y+1.44,11.7,1.04,'\n'.join(lines[2:]),15,False,GRAY);y+=2.55
    p.save(out/f"{s['case_id']}_executive_{lang}.pptx")

def main():
    a=argparse.ArgumentParser();a.add_argument('ledger',type=Path);a.add_argument('--validator',type=Path,required=True);a.add_argument('--template',type=Path,required=True);a.add_argument('--logos',type=Path,required=True);a.add_argument('--output',type=Path,required=True);q=a.parse_args();print(validate(q.ledger,q.validator));l=json.loads(q.ledger.read_text());case=next(d for d in l['decisions'] if d['scope_type']=='CASE');
    if l['scope'].get('inventory_basis') in ('PUBLISHED_EXPORT','LAB_EVENT_EXPORT','PARTIAL_INVENTORY'):raise ValueError('Use evidence-aware renderer for bounded inventory accounting')
    if case['outcome']!='UNKNOWN' or l['scope']['status']!='PARTIAL':raise ValueError('This pilot renderer supports PARTIAL / UNKNOWN only')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',l['scope']['case_id']):raise ValueError('Unsafe case ID')
    if l['evidence']:raise ValueError('This pilot has no screenshot renderer; do not omit provided evidence')
    if not 1<=l['scope']['expected_total']<=5:raise ValueError('Pilot supports 1–5 alerts only')
    if any(len(v['claim_ids'])<2 for views in l['views'].values() for v in views.values()):raise ValueError('Pilot requires at least two claims per view')
    q.output.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(q.logos) as z:logo=z.read('SC_Horizontal_full-color-black.png')
    for lang in ('KO','EN'):
        for aud in ('customer','analyst'):make_doc(l,lang,aud,logo,q.output)
        make_deck(l,lang,q.template,q.output)
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(q.output.iterdir())};(q.output/'output_sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
if __name__=='__main__':main()
