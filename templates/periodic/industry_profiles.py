"""Office presentation adapter for the canonical industry_overlay contract."""
import json
from pathlib import Path
from industry_overlay import validate_profiles, overlay

# Display labels are recommendations for responsible functions, not assigned people.
PROFILE_LABELS = {
    'FINANCE': ('금융', 'Financial services'),
    'PUBLIC': ('공공', 'Public services'),
    'HEALTHCARE': ('의료', 'Healthcare'),
    'MANUFACTURING': ('제조', 'Manufacturing'),
    'IT': ('IT', 'IT'),
}
ROLE_LABELS = {
    'PAYMENT_SERVICE_OWNER': ('결제 서비스 책임자', 'Payment service owner'),
    'FRAUD_RISK_OWNER': ('부정거래 위험 책임자', 'Fraud risk owner'),
    'PRIVACY_RISK_OWNER': ('개인정보 위험 책임자', 'Privacy risk owner'),
    'PUBLIC_SERVICE_OWNER': ('공공 서비스 책임자', 'Public service owner'),
    'IDENTITY_OWNER': ('인증·권한 관리 책임자', 'Identity owner'),
    'INFORMATION_OWNER': ('정보 관리 책임자', 'Information owner'),
    'CLINICAL_OPERATIONS_OWNER': ('임상 운영 책임자', 'Clinical operations owner'),
    'CLINICAL_ENGINEERING_OWNER': ('의료기기 관리 책임자', 'Clinical engineering owner'),
    'PRIVACY_OWNER': ('개인정보 보호 책임자', 'Privacy owner'),
    'OT_SAFETY_OWNER': ('OT 안전 책임자', 'OT safety owner'),
    'PLANT_OPERATIONS_OWNER': ('공장 운영 책임자', 'Plant operations owner'),
    'OT_NETWORK_OWNER': ('OT 네트워크 책임자', 'OT network owner'),
    'SRE_OWNER': ('서비스 신뢰성 책임자', 'Site reliability owner'),
    'CLOUD_SECURITY_OWNER': ('클라우드 보안 책임자', 'Cloud security owner'),
    'DEVSECOPS_OWNER': ('DevSecOps 책임자', 'DevSecOps owner'),
}

def load_profiles(path):
    return validate_profiles(json.loads(Path(path).read_text(encoding='utf-8')))

def select_industry(period,profiles,profile_id,lang):
    return overlay(period,profiles,profile_id.upper(),lang,authorized_tenant='EXAMPLE-B')

def display(industry,lang):
    """Fail closed on unsupported state; retain canonical IDs for evidence traceability."""
    if lang not in ('KO','EN') or industry['language'] != lang:
        raise ValueError('Language mismatch')
    if industry['review']!='AUTHOR_ONLY' or industry['compliance_assessment'] is not None or industry['contract_target_override'] is not None:
        raise ValueError('Unsupported industry review state')
    i=0 if lang=='KO' else 1
    profile=PROFILE_LABELS[industry['profile_id']][i]
    for q in industry['questions']:
        if q['status']!='EVIDENCE_NOT_SUPPLIED' or q['observed_value'] is not None or q['action_state']!='RECOMMENDED_NOT_EXECUTED':
            raise ValueError('Unsupported question state')
        if q['role_id'] not in ROLE_LABELS:
            raise ValueError('Unknown canonical role')
    title=('산업별 추가 검토 — ' if i==0 else 'Industry review — ')+profile
    status=('검토 상태: 근거 미제공 · 권고 미실행' if i==0 else 'Review status: evidence not supplied; recommendations not executed')
    return title,status

def role_text(q,lang):
    label=ROLE_LABELS[q['role_id']][0 if lang=='KO' else 1]
    return ('권고 담당: ' if lang=='KO' else 'Suggested owner: ')+label

def audit_text(industry,lang):
    roles=', '.join(q['id']+'='+q['role_id'] for q in industry['questions'])
    return ('추적 ID: ' if lang=='KO' else 'Trace IDs: ')+industry['profile_id']+' | '+roles+' | '+', '.join(industry['source_ids'])+' | EVIDENCE_NOT_SUPPLIED / RECOMMENDED_NOT_EXECUTED'

def append_doc(path,industry,lang):
    from docx import Document
    from docx.shared import Pt
    title,status=display(industry,lang)
    d=Document(path);d.add_page_break()
    ko=lang=='KO'
    d.add_heading(title,0)
    d.add_paragraph(industry['profile_focus'])
    d.add_paragraph(industry['notice'])
    d.add_paragraph(status).runs[0].bold=True
    for q in industry['questions']:
        d.add_heading(q['id']+' | '+q['label'],level=2)
        d.add_paragraph(('필요 근거: ' if ko else 'Evidence: ')+q['required_evidence'])
        d.add_paragraph(('검토 요청: ' if ko else 'Review: ')+q['review_request'])
        d.add_paragraph(role_text(q,lang))
    p=d.add_paragraph(audit_text(industry,lang));p.runs[0].font.size=Pt(9)
    d.save(path)

def append_ppt(path,industry,lang):
    from pptx import Presentation
    from render_periodic import textbox, BLUE, GRAY
    title,status=display(industry,lang)
    p=Presentation(path);sl=p.slides.add_slide(next(l for l in p.slide_layouts if l.name=='SC Blank'))
    ko=lang=='KO'
    textbox(sl,.55,.23,12.2,.65,title,28,True)
    textbox(sl,.57,.98,12,.39,industry['profile_focus'],18,True,BLUE)
    textbox(sl,.57,1.38,12,.36,industry['notice'],14,color=GRAY)
    textbox(sl,.57,1.73,12,.32,status,14,True,BLUE)
    for i,q in enumerate(industry['questions']):
        y=2.15+i*1.26
        textbox(sl,.6,y,12,.32,q['id']+' | '+q['label'],18,True)
        textbox(sl,.6,y+.33,12,.37,('근거: ' if ko else 'Evidence: ')+q['required_evidence'],16)
        textbox(sl,.6,y+.73,12,.48,q['review_request']+' | '+role_text(q,lang),15,color=GRAY)
    textbox(sl,.6,6.06,12,.68,audit_text(industry,lang),10,color=GRAY)
    p.save(path)
