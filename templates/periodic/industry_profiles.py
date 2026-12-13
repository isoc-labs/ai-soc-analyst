"""Industry overlays add investigation questions, never modify the verified facts."""
import copy
import json
import re
from pathlib import Path

IDS={'finance','public','healthcare','manufacturing','it'}
LOCALIZED={'name','focus','question','evidence','owner_label','action','completion','escalation'}
PROFILE_KEYS=LOCALIZED|{'id','owner','source'}

def req(ok,msg):
    if not ok:raise ValueError(msg)

def load_profiles(path):
    d=json.loads(Path(path).read_text(encoding='utf-8'))
    req(set(d)=={'version','status','purpose','profiles'} and d['version']=='1.0' and d['status']=='AUTHOR_DRAFT','Unsupported profile pack')
    req(isinstance(d['purpose'],str) and bool(d['purpose'].strip()),'Missing pack purpose')
    rows=d['profiles']
    req(isinstance(rows,list) and len(rows)==5 and {p['id'] for p in rows}==IDS,'Profile inventory')
    for p in rows:
        req(set(p)==PROFILE_KEYS,'Profile cannot override ledger facts')
        req(isinstance(p['owner'],str) and bool(re.fullmatch(r'[A-Z][A-Z_]{2,63}',p['owner'])),'Canonical owner required')
        req(isinstance(p['source'],str) and p['source'].startswith('https://'),'Missing source')
        for key in LOCALIZED:
            v=p[key]
            req(isinstance(v,dict) and set(v)=={'EN','KO'} and all(isinstance(x,str) and 0<len(x.strip())<=300 for x in v.values()),'Invalid bilingual profile field')
    return {p['id']:p for p in rows}

def overlay(period, profile, lang):
    req(lang in {'EN','KO'} and profile['id'] in IDS,'Unsupported selection')
    req(period['kind']=='FICTIONAL' and period['coverage']=='PARTIAL' and period['review']=='AUTHOR_ONLY','Only fictional partial reference supported')
    facts=copy.deepcopy(period)
    return {'facts':facts,'industry':{'id':profile['id'],'owner_id':profile['owner'],'source':profile['source'],
            **{key:profile[key][lang] for key in LOCALIZED},
            'assessment_status':'NOT_ASSESSED','response_state':'RECOMMENDED_NOT_EXECUTED',
            'legal_requirement':None,'deadline':None,'completion_evidence':None,
            'notice':('산업별 검토 질문이며 실제 영향·법적 신고 의무·완료 결과는 미확인입니다.' if lang=='KO' else 'Industry review questions only. Actual impact, legal reporting obligations and completion remain unverified.')}}

def append_doc(path,industry,lang):
    from docx import Document
    d=Document(path);d.add_page_break()
    ko=lang=='KO'
    d.add_heading(('산업별 추가 검토 — ' if ko else 'Industry review — ')+industry['name'],0)
    d.add_paragraph(industry['notice'])
    for key,en,kr in [('focus','Focus','중점'),('question','Decision question','확인 질문'),('evidence','Evidence required','필요 근거'),('action','Recommended review','권고 검토'),('completion','Completion criteria','완료 기준'),('escalation','Escalation trigger','상향 보고 조건')]:
        d.add_heading(kr if ko else en,level=2);d.add_paragraph(industry[key])
    d.add_paragraph(industry['owner_label']+' ['+industry['owner_id']+']')
    d.add_paragraph(('설계 참고: ' if ko else 'Design reference: ')+industry['source'])
    d.save(path)

def append_ppt(path,industry,lang):
    from pptx import Presentation
    from render_periodic import textbox, NAVY, BLUE, GRAY
    p=Presentation(path);sl=p.slides.add_slide(next(l for l in p.slide_layouts if l.name=='SC Blank'))
    ko=lang=='KO'
    textbox(sl,.55,.23,12.2,.65,('산업별 추가 검토 — ' if ko else 'Industry review — ')+industry['name'],28,True)
    textbox(sl,.57,.98,12,.62,industry['notice'],14,True,BLUE)
    textbox(sl,.6,1.75,12,.62,industry['question'],22,True)
    textbox(sl,.6,2.52,12,.86,industry['evidence'],18)
    textbox(sl,.6,3.48,12,.92,industry['action'],18)
    textbox(sl,.6,4.46,12,.64,industry['owner_label']+' ['+industry['owner_id']+']',16,True,BLUE)
    textbox(sl,.6,5.18,12,.82,industry['completion'],16)
    textbox(sl,.6,6.07,12,.82,industry['escalation'],14,color=GRAY)
    p.save(path)
