"""Render an analyst-authored presentation bundle. This is not an investigation agent."""
import argparse, hashlib, json, re
from pathlib import Path
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor as C

NAVY='142C43'; TEAL='087E83'; GRAY='627384'; FONT='NanumGothic'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(b, root):
    def nonblank(value): return isinstance(value, str) and bool(value.strip())
    for key in ('case_id','scope','status','score','verdict','outcome','alerts','alert_total','evidence','languages','response_state','review_state'):
        if key not in b: raise ValueError('Missing '+key)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', b['case_id']): raise ValueError('Invalid case ID')
    if set(b['languages'])!={'KO','EN'}: raise ValueError('Exactly KO and EN required')
    ids=[a['id'] for a in b['alerts']]
    if not all(map(nonblank,ids)) or len(set(ids))!=len(ids) or type(b['alert_total']) is not int or len(ids)!=b['alert_total']: raise ValueError('Alert accounting')
    if b['response_state']!='RECOMMENDED_NOT_EXECUTED': raise ValueError('Read-only project')
    evidence={}
    for e in b['evidence']:
        rel=Path(e['file'])
        if rel.is_absolute(): raise ValueError('Evidence path must be relative')
        p=(root/rel).resolve()
        if root.resolve() not in p.parents or p.suffix.lower()!='.png' or digest(p)!=e['sha256']: raise ValueError('Evidence path/hash')
        with Image.open(p) as img:
            if img.format!='PNG': raise ValueError('Expected PNG evidence')
            img.verify()
        if not nonblank(e['id']) or e['id'] in evidence: raise ValueError('Invalid or duplicate evidence ID')
        if not all(nonblank(e.get(k)) for k in ('caption','source','verification')): raise ValueError('Missing evidence metadata')
        if e['verification']=='MCP_HASH_MATCH':
            if e.get('mcp_sha256')!=e['sha256']: raise ValueError('Missing or inconsistent MCP digest')
        elif e['verification']!='LOCAL_HASH_ONLY': raise ValueError('Unknown verification state')
        evidence[e['id']]=p
    for lang in ('KO','EN'):
        v=b['languages'][lang]
        if set(v['alert_text'])!=set(ids): raise ValueError('Language alert accounting')
        if not v['actions']: raise ValueError('Missing action register')
        for a in v['actions']:
            if not all(nonblank(a.get(k)) for k in ('priority','owner','target','check','closure','escalate')): raise ValueError('Incomplete action')
        for eid in v.get('featured_evidence',[]):
            if eid not in evidence: raise ValueError('Unknown image reference')
    if [a['priority'] for a in b['languages']['KO']['actions']]!=[a['priority'] for a in b['languages']['EN']['actions']]: raise ValueError('Language action count or priority mismatch')
    return evidence

def run(p,s,size=11,bold=False,color=NAVY):
    r=p.add_run(str(s));r.font.name=FONT;r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),FONT);r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)

def para(d,s,size=11,bold=False,color=NAVY):
    p=d.add_paragraph();p.paragraph_format.space_after=Pt(5);run(p,s,size,bold,color)

def heading(d,s): para(d,s,15,True,TEAL)
def grid(d,headers,rows):
    t=d.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for i,x in enumerate(headers): run(t.rows[0].cells[i].paragraphs[0],x,9,True)
    for row in rows:
        for c,x in zip(t.add_row().cells,row):run(c.paragraphs[0],x,9)

def picture(d,b,evidence,eid):
    e=next(x for x in b['evidence'] if x['id']==eid)
    d.add_picture(str(evidence[eid]),width=Inches(6.4));para(d,eid+' | '+e['caption']+' | '+e['verification'],8,False,GRAY)

def make_doc(b,v,lang,aud,evidence,out):
    d=Document();s=d.sections[0];s.page_width=Inches(8.27);s.page_height=Inches(11.69);s.left_margin=s.right_margin=Inches(.7);s.top_margin=s.bottom_margin=Inches(.7)
    run(s.header.paragraphs[0],'AI-SOC ANALYST / '+b['case_id']+' / '+b['status'],8,True,TEAL)
    run(s.footer.paragraphs[0],b['status']+' | '+b['response_state']+' | '+b['review_state'],8,False,GRAY)
    labels=v['labels'];para(d,labels[aud],10,True,TEAL);para(d,v['title'],23,True);para(d,v['subtitle'],13,True,TEAL)
    grid(d,['Scope','Score','Coverage','Verdict / Outcome'],[[b['scope'],b['score'],str(len(b['alerts']))+'/'+str(b['alert_total']),b['verdict']+' / '+b['outcome']]])
    for k in ('assessment','observed','unknown','decision'):
        heading(d,labels[k]);para(d,v[k])
    heading(d,labels['actions']);grid(d,labels['action_headers'],[[a['priority']+' / '+a['owner'],a['target']+'\n'+a['check'],a['closure']+'\n'+a['escalate']] for a in v['actions']])
    d.add_page_break();heading(d,labels['alerts']);grid(d,['ID','Score','Platform','Verdict / Outcome'],[[a['id'],a['score'],a['source_verdict'],a['verdict']+' / '+a['outcome']] for a in b['alerts']])
    heading(d,labels['coverage']);para(d,v['coverage'])
    if aud=='analyst':
        for a in b['alerts']:
            heading(d,a['id']+' | '+v['alert_text'][a['id']]['title']);para(d,v['alert_text'][a['id']]['analysis'])
        for section in v['analyst_sections']:
            heading(d,section['title']);para(d,section['body'])
        for e in b['evidence']:
            d.add_page_break();picture(d,b,evidence,e['id']);para(d,e['source'],8);para(d,e['sha256'],8);para(d,e.get('captured_at') or 'Capture time unavailable',8)
    else:
        for eid in v.get('featured_evidence',[]):picture(d,b,evidence,eid)
    d.save(out/(b['case_id']+'_'+aud+'_'+lang+'.docx'))

def make_deck(b,v,lang,out):
    p=Presentation();p.slide_width=I(13.333);p.slide_height=I(7.5)
    def text(s,x,y,w,h,t,size,color=NAVY):
        f=s.shapes.add_textbox(I(x),I(y),I(w),I(h)).text_frame;f.word_wrap=True;r=f.paragraphs[0].add_run();r.text=t;r.font.name=FONT;r.font.size=P(size);r.font.color.rgb=C.from_string(color)
    def slide(title,body):
        s=p.slides.add_slide(p.slide_layouts[6]);text(s,.55,.2,12.2,.4,'AI-SOC ANALYST / '+b['case_id']+' / '+b['status'],12,TEAL);text(s,.55,.8,12.2,1.0,title,29);text(s,.65,1.9,12.0,4.85,body,21);text(s,.55,7.02,12.2,.35,b['response_state']+' | '+b['review_state'],10,GRAY)
    slide(v['title'],v['subtitle']+'\n\n'+b['verdict']+' / '+b['outcome']+'\n\n'+v['assessment'])
    for section in v['executive_sections']:slide(section['title'],section['body'])
    p.save(out/(b['case_id']+'_executive_'+lang+'.pptx'))

def main():
    p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();b=json.loads(a.bundle.read_text(encoding='utf-8'));ev=validate(b,a.bundle.parent);a.output.mkdir(parents=True,exist_ok=True)
    for lang,v in b['languages'].items():
        for aud in ('customer','analyst'):make_doc(b,v,lang,aud,ev,a.output)
        make_deck(b,v,lang,a.output)
    m={f.name:digest(f) for f in sorted(a.output.iterdir()) if f.suffix in ('.docx','.pptx')};(a.output/'output_sha256.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':main()
