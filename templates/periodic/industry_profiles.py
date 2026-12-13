"""Office presentation adapter for the canonical industry_overlay contract."""
import json
from pathlib import Path
from industry_overlay import validate_profiles, overlay

def load_profiles(path):
    return validate_profiles(json.loads(Path(path).read_text(encoding='utf-8')))

def select_industry(period,profiles,profile_id,lang):
    return overlay(period,profiles,profile_id.upper(),lang,authorized_tenant='EXAMPLE-B')

def append_doc(path,industry,lang):
    from docx import Document
    d=Document(path);d.add_page_break()
    ko=lang=='KO'
    d.add_heading(('산업별 추가 검토 — ' if ko else 'Industry review — ')+industry['profile_id'],0)
    d.add_paragraph(industry['profile_focus'])
    d.add_paragraph(industry['notice'])
    for q in industry['questions']:
        d.add_heading(q['id']+' | '+q['label'],level=2)
        d.add_paragraph(('필요 근거: ' if ko else 'Evidence: ')+q['required_evidence'])
        d.add_paragraph(('검토 요청: ' if ko else 'Review: ')+q['review_request'])
        d.add_paragraph(q['role_id']+' | EVIDENCE_NOT_SUPPLIED / RECOMMENDED_NOT_EXECUTED')
    d.add_paragraph(('설계 참고 ID: ' if ko else 'Design reference IDs: ')+', '.join(industry['source_ids']))
    d.save(path)

def append_ppt(path,industry,lang):
    from pptx import Presentation
    from render_periodic import textbox, BLUE, GRAY
    p=Presentation(path);sl=p.slides.add_slide(next(l for l in p.slide_layouts if l.name=='SC Blank'))
    ko=lang=='KO'
    textbox(sl,.55,.23,12.2,.65,('산업별 추가 검토 — ' if ko else 'Industry review — ')+industry['profile_id'],28,True)
    textbox(sl,.57,.98,12,.44,industry['profile_focus'],16,True,BLUE)
    textbox(sl,.57,1.42,12,.47,industry['notice'],13,color=GRAY)
    for i,q in enumerate(industry['questions']):
        y=2.02+i*1.38
        textbox(sl,.6,y,12,.35,q['id']+' | '+q['label'],17,True)
        textbox(sl,.6,y+.36,12,.48,('근거: ' if ko else 'Evidence: ')+q['required_evidence'],14)
        textbox(sl,.6,y+.86,12,.47,q['review_request']+' | '+q['role_id'],13,color=GRAY)
    textbox(sl,.6,6.2,12,.45,'EVIDENCE_NOT_SUPPLIED / RECOMMENDED_NOT_EXECUTED | '+', '.join(industry['source_ids']),12,color=BLUE)
    p.save(path)
