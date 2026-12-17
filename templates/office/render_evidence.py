"""Evidence-aware report renderer; private inputs only, no investigation or adjudication."""
import argparse, hashlib, io, json, re, unicodedata, zipfile
from pathlib import Path
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement as DX
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor as C
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from render_branded_partial import LABELS, BLUE, NAVY, GRAY, validate, font, run, para, head, table, idx, meta, rows, action_lines


from scope_contract import validate_scope_contract, scoped_title, scoped_rows, scoped_action_lines


def report_action_lines(l,v,a,lang):
    return scoped_action_lines(l,v,a,lang,LABELS[lang],action_lines)


def report_rows(l,v,style="B"):
    if l['scope'].get('event_profile')=='O365_FILE_ACTIVITY':
        totals=next(o['value']['operations'] for o in l['observations'] if o['field']=='O365_GROUP_SUMMARY')
        return [[op,str(x['id_groups']),str(x['conflicting_groups']),str(x['rows'])] for op,x in totals.items() if x['rows']]
    if l['scope'].get('inventory_basis')=='LAB_EVENT_EXPORT':
        ob=idx(l['observations'])
        return [[d['scope_id'],str(ob[d['api_result_summary_id']]['value']['unique_events']),ob[d['api_result_summary_id']]['value']['api_result'],d['verdict']+' / '+d['outcome']+' / '+d['confidence']] for d in l['decisions'] if d['scope_type']=='ENTITY_ACTION']
    if style!="B" and l.get("scope_contract")!="1.0":
        dd=idx(l["decisions"])
        return [[d["scope_id"],str(d.get("score","—")),d.get("platform_verdict","—"),d["verdict"]+" / "+d["outcome"]+" / "+d["confidence"]] for d in (dd[i] for i in v["decision_ids"]) if d["scope_type"]=="ALERT"]
    return scoped_rows(l,v,rows)


def decision_table_labels(l,lang,lab):
    if l['scope'].get('event_profile')=='O365_FILE_ACTIVITY':
        return ('원본 행위 집계' if lang=='KO' else 'Source operation groups',
                ['Operation','ID 그룹' if lang=='KO' else 'ID groups','충돌 그룹' if lang=='KO' else 'Conflicts','원본 행' if lang=='KO' else 'Rows'])
    if l['scope'].get('inventory_basis')=='LAB_EVENT_EXPORT':
        return ('API 결과 집단' if lang=='KO' else 'API result cohorts', ['ID','이벤트' if lang=='KO' else 'Events','API 결과' if lang=='KO' else 'API result',lab['decision']])
    return lab['alerts'],['ID',lab['score'],lab['platform'],lab['decision']]


def prepare(l, root):
    """Resolve all evidence and presentation references before creating output."""
    validate_scope_contract(l)
    s=l['scope']; cc=idx(l['claims']); dd=idx(l['decisions']); ev={}
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',s['case_id']): raise ValueError('Unsafe or oversized case ID')
    root=root.resolve()
    for e in l['evidence']:
        p=Path(e['file'])
        if p.is_absolute(): raise ValueError('Absolute evidence path')
        p=(root/p).resolve()
        if root not in p.parents or p.suffix.lower()!='.png': raise ValueError('Evidence containment/type')
        data=p.read_bytes()
        if hashlib.sha256(data).hexdigest()!=e['local_sha256']: raise ValueError('Evidence digest mismatch')
        with Image.open(io.BytesIO(data)) as im:
            if im.format!='PNG': raise ValueError('Evidence is not PNG')
            size=im.size; im.verify()
        with Image.open(io.BytesIO(data)) as im: im.load()
        if not all(isinstance(e.get(k),str) and e[k].strip() for k in ('caption','source','captured_at')): raise ValueError('Evidence caption/provenance')
        ev[e['id']]=(e,data,size)
    ob=idx(l['observations'])
    for d in l['decisions']:
        if d['outcome'] in ('SUCCESS_CONFIRMED','BLOCKED_OBSERVED'):
            effect=d.get('effect_claim_id')
            if effect not in d['claim_ids'] or cc[effect]['status']!='OBSERVED' or cc[effect]['entity_id']!=d['entity_id'] or not any(ob[o]['source_type']=='ORIGINAL' for o in cc[effect]['observation_ids']):
                raise ValueError('Confirmed effect requires explicit scoped original observation; semantic review still required')
    for aud in ('customer','analyst','executive'):
        for lang in ('KO','EN'):
            v=l['views'][lang][aud]
            for key,allowed in [('summary_claim_ids',v['claim_ids']),('priority_action_ids',v['action_ids']),('evidence_ids',list(ev))]:
                a=v[key]
                if not isinstance(a,list) or len(a)!=len(set(a)) or not set(a)<=set(allowed): raise ValueError('Invalid '+key)
            if not v['summary_claim_ids'] or not v['priority_action_ids']: raise ValueError('Empty decision page')
            if not any(dd[i]['scope_type']=='CASE' for i in v['decision_ids']): raise ValueError('Missing case decision')
            if {dd[i]['scope_id'] for i in v['decision_ids'] if dd[i]['scope_type']=='ALERT'}!=set(s['accessible_alert_ids']+s['unavailable_alert_ids']): raise ValueError('Audience alert accounting')
            if not isinstance(v.get('decision_request'),str) or not v['decision_request'].strip(): raise ValueError('Missing decision request')
            if aud=='analyst' and set(v['evidence_ids'])!=set(ev): raise ValueError('Analyst evidence omission')
            linked={o['evidence_id'] for c in (cc[i] for i in v['claim_ids']) for o in l['observations'] if o['id'] in c['observation_ids']+c['contrary_ids']}
            if not set(v['evidence_ids'])<=linked: raise ValueError('Unlinked view evidence')
            if len(v['summary_claim_ids'])>3 or len(v['priority_action_ids'])>3: raise ValueError('Decision page selection exceeds 3 each')
            if sum(len(v['claim_text'][i]) for i in v['summary_claim_ids'])>540 or sum(len(v['action_text'][i]) for i in v['priority_action_ids'])>360: raise ValueError('Decision page text too long; select concise evidence-based text')
            if len(v.get('decision_request',''))>200: raise ValueError('Decision request too long')
        for k in ('summary_claim_ids','priority_action_ids','evidence_ids'):
            if l['views']['KO'][aud][k]!=l['views']['EN'][aud][k]: raise ValueError('Presentation parity '+k)
    # A finding-led title is optional and must be linked to claims on every first page.
    headline=l.get('presentation_headline')
    if headline is not None:
        if not isinstance(headline,dict) or set(headline)!={'KO','EN','claim_ids'}:raise ValueError('Headline fields')
        ids=headline['claim_ids']
        if not isinstance(ids,list) or not ids or len(set(ids))!=len(ids):raise ValueError('Headline references')
        for lang in ('KO','EN'):
            if not isinstance(headline[lang],str) or not headline[lang].strip() or line_cost(headline[lang],58)>2:raise ValueError('Headline length')
            for aud in ('customer','analyst','executive'):
                if not set(ids)<=set(l['views'][lang][aud]['summary_claim_ids']):raise ValueError('Headline unsupported by selected summary')
    # Fixed first-page fields must fit; reject rather than silently omit or clip.
    if any(line_cost(reader_meta(l,lang),100)>3 for lang in ('KO','EN')): raise ValueError('Case header too long')
    if line_cost(scope_context(l),120)>2: raise ValueError('Case scope context too long')
    for lang in ('KO','EN'):
        for aud in ('customer','analyst','executive'):
            v=l['views'][lang][aud]
            if line_cost('\n'.join(v['claim_text'][i]+f' [{i}]' for i in v['summary_claim_ids']),80)>10 or line_cost(v['decision_request'],80)>4: raise ValueError('First page line budget exceeded')
            for i in v['priority_action_ids']:
                a=idx(l['actions'])[i]; lines=report_action_lines(l,v,a,lang)
                if line_cost(lines[0],70)>4: raise ValueError('Priority action header too long')
            if aud=='executive' and line_cost(first_owner_line(l,v,lang),120)>2: raise ValueError('First priority owner too long')
    return ev


def title(l,lang):
    d=next(d for d in l['decisions'] if d['scope_type']=='CASE')
    fallback={'KO':{'UNKNOWN':'침해 결과 미확인','ATTEMPT_OBSERVED':'공격 시도 관측','BLOCKED_OBSERVED':'차단 관측','SUCCESS_CONFIRMED':'공격 성공 확인','NOT_APPLICABLE':'공격 결과 해당 없음'},'EN':{'UNKNOWN':'Compromise outcome unconfirmed','ATTEMPT_OBSERVED':'Attempt observed','BLOCKED_OBSERVED':'Blocking observed','SUCCESS_CONFIRMED':'Successful attack confirmed','NOT_APPLICABLE':'Attack outcome not applicable'}}[lang][d['outcome']]
    mandatory=scoped_title(l,lang,fallback)
    if mandatory!=fallback:return mandatory
    return l.get('presentation_headline',{}).get(lang,fallback)


def evidence_text(e):
    return f"{e['id']} | {e['caption']} | {e['verification']}\n{e['source']} | {e['captured_at']}\nSHA-256: {e['local_sha256']}"


def reader_meta(l,lang):
    """Localize presentation only; source fields and canonical decision codes stay unchanged."""
    if lang!='KO':return meta(l)
    s=l['scope']; d=next(x for x in l['decisions'] if x['scope_type']=='CASE')
    kind={'LIVE':'실운영','DEMO':'데모','REPLAY':'재생','UNKNOWN':'미확인','SYNTHETIC':'합성'}[s['data_kind']]
    scope={'PARTIAL':'부분 조사','COMPLETE':'조사 완료'}[s['status']]
    verdict={'TP':'정탐','BP':'정상 행위','FP':'오탐','INCONCLUSIVE':'판정 미확정'}[d['verdict']]
    effect={'NOT_APPLICABLE':'결과 해당 없음','ATTEMPT_OBSERVED':'시도 관측','BLOCKED_OBSERVED':'차단 관측','SUCCESS_CONFIRMED':'성공 확인','UNKNOWN':'결과 미확인'}[d['outcome']]
    confidence={'HIGH':'높음','MEDIUM':'중간','LOW':'낮음','UNKNOWN':'미확인'}[d['confidence']]
    return f"{s['case_id']} | 자료: {kind} · {scope} | {verdict} · {effect} · 확신도 {confidence}"


def scope_context(l):
    s=l['scope'];return f"{s['site']} / {s['tenant']} | {s['snapshot']}"


def first_owner_line(l,v,lang):
    aa=idx(l['actions'])
    roles=list(dict.fromkeys(aa[i]['role_id'] for i in v['priority_action_ids']))
    label='우선 권고 담당: ' if lang=='KO' else 'Priority action owners: '
    line=label+', '.join(roles)
    if line_cost(line,120)>2:
        return label+(f'{len(roles)}개 역할 (조치 상세 참조)' if lang=='KO' else f'{len(roles)} role(s) (see action details)')
    return line


def scope_line(l,lang):
    """Accounted includes explicitly inaccessible alerts; it does not mean investigated."""
    s=l['scope']; accessible=len(s['accessible_alert_ids']); unavailable=len(s['unavailable_alert_ids'])
    expected=s.get('expected_total')
    if s.get('event_profile')=='O365_FILE_ACTIVITY':
        i=s['event_inventory']
        if lang=='KO':return f"개발 자료 {i['source_rows']}행 / ID 그룹 {i['id_groups']}개 / 충돌 {i['conflicting_groups']}개 | Alert 자료 없음"
        return f"Dev export {i['source_rows']} rows / {i['id_groups']} ID groups / {i['conflicting_groups']} conflicts | No alert inventory"
    if s.get('inventory_basis')=='LAB_EVENT_EXPORT':
        i=s['event_inventory']
        if lang=='KO':return f"실험 로그 {i['source_rows']}행 / 고유 이벤트 {i['unique_events']}건 / 중복 {i['duplicate_rows']}행 | Alert 자료 없음"
        return f"Lab export {i['source_rows']} rows / {i['unique_events']} unique events / {i['duplicate_rows']} duplicates | No alert inventory"
    if s.get('inventory_basis')=='PUBLISHED_EXPORT':
        if not accessible+unavailable:
            return ('공개 로그 자료 / Alert 목록 미제공 | 실제 전체 수 미확인' if lang=='KO' else
                    'Published event export / no Alert inventory supplied | actual total unknown')
        if lang=='KO':return f'배포본 Alert {accessible+unavailable}/{expected} (접근 {accessible}, 불가 {unavailable}) | 실제 전체 미확인 | 대응 미실행'
        return f'Export alerts {accessible+unavailable}/{expected} ({accessible} accessible, {unavailable} unavailable) | real total unknown | response not executed'
    if s.get('inventory_basis')=='PARTIAL_INVENTORY':
        if not accessible+unavailable:
            return ('개별 Alert ID 미확보 | 전체 수 미확인 | 대응 미실행' if lang=='KO' else
                    'No individual Alert IDs acquired | total unknown | no response')
        if lang=='KO':return f'확보 Alert ID {accessible+unavailable}개 (접근 {accessible}, 불가 {unavailable}) | 전체 수 미확인 | 대응 미실행'
        return f'Known alert IDs: {accessible+unavailable} ({accessible} accessible, {unavailable} unavailable) | total unknown | no response'
    total=str(expected) if expected is not None else ('미확인' if lang=='KO' else 'unknown')
    if lang=='KO':
        return f'Alert 회계 {accessible+unavailable}/{total} | 접근 가능 {accessible}, 접근 불가 {unavailable} | 대응 미실행'
    return f'Alerts accounted {accessible+unavailable}/{total} | {accessible} accessible, {unavailable} unavailable | response not executed'


def unresolved_line(l,v,lang):
    claims=idx(l['claims'])
    count=sum(claims[i]['status']=='UNKNOWN' for i in v['claim_ids'])
    if count:
        return (f'미확인 주장 {count}개: 본문에서 근거 공백 확인' if lang=='KO' else f'{count} unresolved claims: see evidence gaps in body')
    return ('미확인 주장 표기 없음; 조사 범위 내 평가' if lang=='KO' else 'No UNKNOWN claims listed; assessment limited to recorded scope')


def linked_evidence_rows(l,v,lang):
    """Use only links supplied by the ledger, not new relationships inferred by rendering."""
    obs=idx(l['observations']); claims=idx(l['claims'])
    missing='미제공' if lang=='KO' else 'Not supplied'
    for cid in v['claim_ids']:
        c=claims[cid]
        for key,rel in [('observation_ids','근거' if lang=='KO' else 'Support'),('contrary_ids','반증' if lang=='KO' else 'Contrary')]:
            for oid in c[key]:
                o=obs[oid]
                yield [cid,rel,f"{oid} / {o.get('record_id') or missing}",f"{o['source_type']} | {o.get('original_time') or missing}"]
        if not c['observation_ids'] and not c['contrary_ids']:
            yield [cid,'—',missing,missing]


def decision_word_widths(scope, records):
    """Preserve long Alert identifiers without squeezing the verdict column.
    All profiles use the same 6.67-inch available table width.
    """
    if scope.get('event_profile')=='O365_FILE_ACTIVITY':
        return [2.8,1.2,1.35,1.32]
    if scope.get('inventory_basis')=='LAB_EVENT_EXPORT':
        return [1.15,.65,2.08,2.89]
    if any(len(str(row[0]))>36 for row in records):
        return [2.45,.65,1.15,2.42]
    return [1.45,.75,1.65,2.82]


def editorial_table(d,headers,rows,lang,widths,size=10):
    t=d.add_table(rows=1,cols=len(headers));t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    for i,row in enumerate([headers]+list(rows)):
        cells=t.rows[0].cells if i==0 else t.add_row().cells
        for cell,value,w in zip(cells,row,widths):
            cell.width=Inches(w);p=cell.paragraphs[0];p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(3)
            run(p,value,lang,size,i==0,'FFFFFF' if i==0 else NAVY)
            sh=DX('w:shd');sh.set(qn('w:fill'),NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
        t.rows[i]._tr.get_or_add_trPr().append(DX('w:cantSplit'))
        if i==0:t.rows[0]._tr.get_or_add_trPr().append(DX('w:tblHeader'))
    return t


def lab_register(d,l,lang):
    """Compact lossless source projection: common fields once; every row keeps its alias and source lines."""
    events=[o for o in l['observations'] if o['field']=='CLOUDTRAIL_DELETEGROUP']
    expected={'source_sha256','source_lines','event_source','event_name','api_result','error_code','response_elements_null','target_alias','principal_alias','request_alias'}
    common=('source_sha256','event_source','event_name','api_result','response_elements_null')
    groups={}
    for o in events:
        if set(o['value'])!=expected or o['record_id']!=o['id'][2:] or o['unit']!='unique event' or any(o.get(k) is not None for k in ('display_time','capture_time','evidence_id')):return False
        key=(o['entity_id'],o['coverage_id'],o['source_type'],*(o['value'][k] for k in common))
        groups.setdefault(key,[]).append(o)
    for key,obs in groups.items():
        entity,coverage,source_type,digest,service,operation,result,null=key
        head(d,('이벤트 원장' if lang=='KO' else 'Event register')+' — '+entity,lang)
        para(d,f'{coverage} | {source_type} | CLOUDTRAIL_DELETEGROUP | unique event | {service} / {operation} | {result} | responseElements null={null}',lang,9,after=3)
        para(d,'SHA-256: '+digest,lang,9,False,GRAY,4)
        para(d,'원본 시각 UTC / 표시·캡처 시각 및 증거 이미지 미제공 / O- 접두사를 제외하면 Record ID' if lang=='KO' else 'Original time UTC / display and capture time, evidence image not supplied / Record ID = observation ID without O- prefix',lang,9,False,GRAY,5)
        header=['Observation / lines','UTC original time','Error','Request','Target / principal']
        rows=[]
        for o in obs:
            v=o['value'];rows.append([o['id']+'\n'+', '.join(map(str,v['source_lines'])),o['original_time'],v['error_code'] or '—',v['request_alias'] or '—',(v['target_alias'] or '—')+'\n'+(v['principal_alias'] or '—')])
        editorial_table(d,header,rows,lang,[1.25,1.48,1.30,1.10,1.54],size=8.5)
    return True


STYLE_LABELS={'A':('Executive brief','핵심 요약형'),'B':('Operational standard','표준 운영형'),'C':('Evidence detail','상세 분석형')}

def style_label(style,lang):
    if style not in STYLE_LABELS:raise ValueError('Unsupported report style')
    return style+' | '+STYLE_LABELS[style][lang=='KO']

def brief_links(l,v,lang):
    # Only selected claims; retain all support/contrary references, without copying source payloads.
    for cid in v['claim_ids']:
        c=idx(l['claims'])[cid]
        yield cid, ('근거: ' if lang=='KO' else 'Support: ')+(', '.join(c['observation_ids']) or '—')+(' | 반증: ' if lang=='KO' else ' | Contrary: ')+(', '.join(c['contrary_ids']) or '—')

def catalog_reference_rows(l,v):
    """Claim-level projection; every support and contrary ID stays in its original relation."""
    claims=idx(l['claims'])
    for cid in v['claim_ids']:
        c=claims[cid]
        yield [cid, ', '.join(c['observation_ids']) or '—', ', '.join(c['contrary_ids']) or '—']


def catalog_observation_rows(l,v,lang):
    """One exact source register row per linked observation, not one per claim edge."""
    obs=idx(l['observations']);claims=idx(l['claims']);seen=set()
    missing='미제공' if lang=='KO' else 'Not supplied'
    for cid in v['claim_ids']:
        c=claims[cid]
        for oid in c['observation_ids']+c['contrary_ids']:
            if oid in seen:continue
            seen.add(oid);o=obs[oid]
            yield [oid,o.get('record_id') or missing,o['source_type'],o.get('original_time') or missing]


def missing_discriminators(claim,lang):
    """Use claim-level authored translations only; preserve original on fallback."""
    raw=claim.get('missing',[])
    if 'missing_localized' in claim:
        loc=claim['missing_localized']
        if not isinstance(loc,dict) or set(loc)!= {'KO','EN'} or loc['EN']!=raw:
            raise ValueError('Missing discriminator language set / canonical EN mismatch')
        ko=loc['KO']
        if not isinstance(ko,list) or len(ko)!=len(raw) or not all(isinstance(t,str) and t.strip() for t in ko):
            raise ValueError('Missing discriminator KO mapping')
        return loc[lang]
    if lang=='KO':return ['[번역 미제공] '+t for t in raw]
    return raw


def catalog_missing_claims(l,v,lang):
    """Do not repeat the reference matrix; preserve exact missing discriminators and status."""
    claims=idx(l['claims'])
    for cid in v['claim_ids']:
        c=claims[cid]
        yield cid, c['status']+' | '+('미확보 근거: ' if lang=='KO' else 'Missing discriminators: ')+('; '.join(missing_discriminators(c,lang)) or ('별도 기재 없음' if lang=='KO' else 'None specified'))


def detail_claims(l,v,lang):
    for cid in v['claim_ids']:
        c=idx(l['claims'])[cid]
        missing=missing_discriminators(c,lang)
        yield cid, c['status']+' | '+('근거: ' if lang=='KO' else 'Support: ')+(', '.join(c['observation_ids']) or '—')+(' | 반증: ' if lang=='KO' else ' | Contrary: ')+(', '.join(c['contrary_ids']) or '—')+('\n미확보 근거: ' if lang=='KO' else '\nMissing discriminators: ')+('; '.join(missing) or ('별도 기재 없음' if lang=='KO' else 'None specified'))

CATALOG_AUDIENCES={'A':'executive','B':'customer','C':'analyst'}

def reader_heading(style,lang):
    style_label(style,lang)
    return {
        'A':('Leadership decision','경영진 의사결정'),
        'B':('Operational decision and ownership','운영 결정 및 책임'),
        'C':('Investigation and proof limits','조사 및 입증 범위'),
    }[style][lang=='KO']

def write_action_block(d,lines,lang):
    """Keep short owner/action/closure groups intact; long tasks may flow."""
    compact=line_cost('\n'.join(lines),100)<=12
    for j,line in enumerate(lines):
        p=para(d,line,lang,10,j==0,BLUE if j==0 else NAVY,3)
        p.paragraph_format.keep_with_next=j<len(lines)-1 and (compact or j==0)
        if compact:p.paragraph_format.keep_together=True


def doc(l,lang,aud,logo,ev,out,style='B'):
    label=style_label(style,lang)
    v=l['views'][lang][aud]; lab=LABELS[lang]; s=l['scope']; d=Document(); sec=d.sections[0]
    sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.left_margin=sec.right_margin=Inches(.80);sec.top_margin=sec.bottom_margin=Inches(.80)
    p=sec.header.paragraphs[0];p.add_run().add_picture(io.BytesIO(logo),width=Inches(1.65));p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    f=sec.footer.paragraphs[0];footer=({'PARTIAL':'부분 조사','COMPLETE':'조사 완료'}[s['status']]+' | 대응 권고·미실행 | 사람 검토 전' if lang=='KO' else s['status']+' | RECOMMENDED_NOT_EXECUTED | HUMAN REVIEW PENDING');run(f,s['case_id']+' | '+footer+' | ',lang,8,False,GRAY);field=DX('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
    para(d,lab[aud]+(' | '+label if style!='B' else ''),lang,12,True,BLUE);para(d,title(l,lang),lang,23,True);para(d,reader_meta(l,lang),lang,10,True,GRAY)
    para(d,scope_context(l)+(f" | score {s['score']}" if s.get('score') is not None else ''),lang,10,False,GRAY,3)
    para(d,scope_line(l,lang),lang,10,False,GRAY,8)
    head(d,reader_heading(style,lang),lang)
    # Keep the source-authored conclusion, decision and proposed actions prominent.
    # In the technical view the scoped observations and evidence limits lead.
    if style!='C':
        para(d,v['decision_request'],lang,11,True)
    for i in v['summary_claim_ids']:para(d,v['claim_text'][i]+f' [{i}]',lang,11,after=6)
    para(d,unresolved_line(l,v,lang),lang,10,False,GRAY,6)
    if style=='C':
        head(d,'지금 필요한 결정' if lang=='KO' else 'Decision requested',lang);para(d,v['decision_request'],lang,11,True)
    head(d,'우선 조치 (권고)' if lang=='KO' else 'Priority actions (proposed)',lang)
    aa=idx(l['actions']);reader_first=style in ('A','B') and aud==CATALOG_AUDIENCES[style]
    for i in v['priority_action_ids']:
        a=report_action_lines(l,v,aa[i],lang)
        if reader_first:write_action_block(d,a[:2],lang)
        else:para(d,a[0],lang,10,True,BLUE,3);para(d,a[1],lang,10)
    def decision_register():
        dt,dh=decision_table_labels(l,lang,lab);head(d,dt,lang)
        records=report_rows(l,v,style)
        widths=decision_word_widths(s,records)
        if s.get('inventory_basis') in ('PARTIAL_INVENTORY','PUBLISHED_EXPORT') and not (s['accessible_alert_ids']+s['unavailable_alert_ids']):
            para(d,'개별 Alert ID 미확보. 실제 전체 수 미확인. 개별 판정 없음.' if lang=='KO' else
                 'No individual Alert IDs acquired. Actual total unknown. No individual dispositions.',lang,10)
        else:
            editorial_table(d,dh,records,lang,widths)
    if not reader_first:decision_register()
    others=[i for i in v['claim_ids'] if i not in v['summary_claim_ids']]
    if others:head(d,lab['observed'],lang)
    for i in others:para(d,f"[{i}] {v['claim_text'][i]}",lang,11)
    def reference_register():
        head(d,'주장별 근거 연결' if lang=='KO' else 'Claim-to-evidence references',lang)
        if style=='A':
            for cid,body in brief_links(l,v,lang):para(d,cid+' | '+body,lang,9,after=4)
        elif reader_first and style=='B':
            editorial_table(d,['Claim','근거 관측 ID' if lang=='KO' else 'Support observation IDs','반증 ID' if lang=='KO' else 'Contrary IDs'],catalog_reference_rows(l,v),lang,[1.0,4.17,1.5])
            source_rows=list(catalog_observation_rows(l,v,lang))
            if source_rows:
                head(d,'관측 ID별 원본 대장' if lang=='KO' else 'Observation-to-source register',lang)
                editorial_table(d,['Obs.','Record ID','원본 유형' if lang=='KO' else 'Source type','원본 시각' if lang=='KO' else 'Original time'],source_rows,lang,[.65,2.62,1.4,2.0],size=9)
        else:
            editorial_table(d,['Claim','관계' if lang=='KO' else 'Relation','Record / obs.','원본 시각 / 유형' if lang=='KO' else 'Source type / original time'],linked_evidence_rows(l,v,lang),lang,[1.0,1.1,2.0,2.57])
    if not reader_first:reference_register()
    head(d,lab['actions'],lang)
    for i in v['action_ids']:
        lines=report_action_lines(l,v,aa[i],lang)
        if i in v['priority_action_ids']:
            # The action identity and instruction are already visible in the lead.
            label=i+' | '+('완료 및 상향 보고' if lang=='KO' else 'Closure and escalation')
            if reader_first:write_action_block(d,[label,*lines[2:]],lang)
            else:
                lead=para(d,label,lang,10,True,BLUE,3)
                lead.paragraph_format.keep_with_next=True
                compact=line_cost('\n'.join(lines[2:]),100)<=10
                for j,line in enumerate(lines[2:]):
                    part=para(d,line,lang,10,False,NAVY,3)
                    part.paragraph_format.keep_with_next=compact and j<len(lines[2:])-1
        elif reader_first:write_action_block(d,lines,lang)
        else:
            for j,line in enumerate(lines):para(d,line,lang,10,j==0,BLUE if j==0 else NAVY,3)
    if style=='A':
        if reader_first and any(idx(l['claims'])[cid].get('missing') for cid in v['claim_ids']):
            head(d,'추가 확인이 필요한 근거' if lang=='KO' else 'Evidence still required',lang)
        for cid in v['claim_ids']:
            missing=missing_discriminators(idx(l['claims'])[cid],lang)
            if missing:para(d,cid+(' | 미확보: ' if lang=='KO' else ' | Missing: ')+'; '.join(missing),lang,9)
    if style=='C':
        head(d,'판단 근거 및 미확보 증거' if lang=='KO' else 'Assessment and missing discriminators',lang)
        for cid,body in detail_claims(l,v,lang):para(d,cid+' | '+body,lang,10)
    if aud=='analyst' and style=='A':
        head(d,lab['limits'],lang)
        for q in l['coverage']:para(d,f"{q['id']} | {q['status']} | {q['source']} | count: {q['result_count']} | {q['limitations']}",lang,9)
    if aud=='analyst' and style!='A':
        head(d,lab['trace'],lang)
        for c in l['claims']:para(d,f"{c['id']} | {c['status']} | support: {', '.join(c['observation_ids']) or '—'} | contrary: {', '.join(c['contrary_ids']) or '—'}",lang,10)
        if l.get('scope_contract')=='1.0' or style=='C':
            for dec in l['decisions']:
                para(d,f"{dec['id']} | {dec['scope_type']} / {dec['scope_id']} / {dec['entity_id']} | {dec['verdict']} / {dec['outcome']} / {dec['confidence']}\nClaims: {', '.join(dec['claim_ids'])} | Effect: {dec.get('effect_claim_id','—')} | Operation: {dec.get('operation_id','—')}\n{dec['rationale']}",lang,9)
        o365=s.get('event_profile')=='O365_FILE_ACTIVITY'
        if o365:
            head(d,'원본 변형 원장' if lang=='KO' else 'Source variant register',lang)
            groups=[o for o in l['observations'] if o['field']=='O365_ID_GROUP']
            para(d,'SHA-256: '+groups[0]['value']['source_sha256'],lang,9,False,GRAY)
            para(d,('동일 ID 변형을 모두 보존. 원본 시간 문자열, 시간대 미확인. 별칭은 해당 배포본 한정.' if lang=='KO' else
                    'All ID variants retained. Raw time strings, zone unverified. Aliases local to this export.'),lang,9)
            records=[]
            for o in groups:
                for variant in o['value']['variants']:
                    records.append([o['id']+' / '+str(variant['line']),variant['operation'],variant['creation_time_raw'],variant['actor_alias']+' / '+variant['object_alias']+' / '+str(variant['client_alias']),variant['payload_sha256']])
            editorial_table(d,['Obs. / line','Operation','Raw time','Actor / object / client','Payload SHA-256'],records,lang,[1.0,1.3,1.15,1.22,2.0],size=8.5)
        compact=not o365 and s.get('inventory_basis')=='LAB_EVENT_EXPORT' and lab_register(d,l,lang)
        for o in l['observations']:
            if (compact and o['field']=='CLOUDTRAIL_DELETEGROUP') or (o365 and o['field']=='O365_ID_GROUP'):continue
            para(d,f"{o['id']} | {o['source_type']} | {o['record_id']}\n{o['field']}: {o['value']}\nOriginal: {o['original_time']} | Display: {o['display_time']} | Evidence: {o['evidence_id']}"+(f" | Capture: {o.get('capture_time')}" if style=='C' else ''),lang,9)
            if o.get('derived_from'):
                para(d,('집계 근거: ' if lang=='KO' else 'Derived from: ')+', '.join(o['derived_from']),lang,9)
        head(d,lab['limits'],lang)
        for q in l['coverage']:para(d,f"{q['id']} | {q['status']} | {q['source']}\n{q['filters']} | {q['zone']} | count: {q['result_count']}\n{q['limitations']}",lang,10)
    for eid in v['evidence_ids']:
        # Natural pagination: keep the heading, original image and start of
        # metadata together, rather than inserting a potentially blank page.
        e,data,(w,h)=ev[eid];head(d,lab['source']+' '+eid,lang)
        d.add_picture(io.BytesIO(data),width=Inches(min(6.7,6.8*w/h)))
        d.paragraphs[-1].paragraph_format.keep_with_next=True
        para(d,evidence_text(e),lang,9,False,GRAY)
    if reader_first:
        head(d,'부록 | Alert 및 근거 추적 대장' if lang=='KO' else 'Appendix | Alert and evidence register',lang)
        decision_register()
        reference_register()
    d.save(out/f"{s['case_id']}_{aud}_{lang}.docx")


def line_cost(text, budget=76):
    # Conservative glyph-width estimate: CJK full width, Latin half width.
    # Native Office wrapping preserves identifiers, not manually inserted breaks.
    total=0
    for line in str(text).split('\n'):
        width=sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 1 for c in line)
        total+=max(1,(width+budget-1)//budget)+1
    return total


def segments(text, limit=720):
    # Split at natural whitespace when possible; never discard characters.
    while len(text)>limit:
        cut=text.rfind(' ',0,limit+1)
        if cut<limit//2:cut=limit
        else:cut+=1
        yield text[:cut];text=text[cut:]
    if text:yield text


def bounded_segments(text, limit=340, units=10, budget=80, measure=line_cost):
    """Preserve exact text while bounding both characters and estimated rows."""
    while text:
        lo,hi=1,min(limit,len(text))
        while lo<hi:
            mid=(lo+hi+1)//2
            if measure(text[:mid],budget)<=units:lo=mid
            else:hi=mid-1
        cut=lo
        if measure(text[:cut],budget)>units:raise ValueError('Text cannot fit row budget')
        if cut<len(text):
            # Prefer a complete source line; then a word boundary. Preserve
            # every character, including newline/space separators.
            split=text.rfind('\n',0,cut)+1
            if split<cut//2 or not split:split=text.rfind(' ',0,cut)+1
            if split>=cut//2 and split>0:cut=split
        yield text[:cut];text=text[cut:]


def wrapped_rows(text,budget=80):
    """Conservative glyph-width rows, without double-counting paragraph spacing."""
    return sum(max(1,(sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 1 for c in line)+budget-1)//budget) for line in str(text).split('\n'))


def group_layout(blocks):
    """Lossless continuation pages at 17 pt with explicit vertical budgets."""
    pages=[];page=[];height=0.0
    for label,body in blocks:
        if line_cost(label,95)>2:
            body=label+'\n'+body;label='Detail / 상세'
        for n,part in enumerate(bounded_segments(body,limit=680,units=12,budget=80,measure=wrapped_rows)):
            name=label+(f' ({n+1})' if n else '')
            h=.52+.32*wrapped_rows(part,80)
            if page and height+h>4.90:pages.append(page);page=[];height=0.0
            page.append((name,part,h));height+=h
    if page:pages.append(page)
    return pages


def action_register_blocks(l,v,lang,aids):
    """Preserve canonical action lines; group short manager tasks for one operational handoff."""
    aa=idx(l['actions']);lab=LABELS[lang]
    blocks=[]
    for aid in aids:
        lines=report_action_lines(l,v,aa[aid],lang)
        blocks.append((lines[0],lab['action']+': '+lines[1]+'\n'+'\n'.join(lines[2:])))
    return blocks

def deck(l,lang,template,ev,out,style='B',aud='executive',catalog=False):
    label=style_label(style,lang)
    if aud not in ('executive','customer','analyst'):raise ValueError('Unsupported audience')
    v=l['views'][lang][aud];lab=LABELS[lang];s=l['scope'];p=Presentation(template)
    for sid in list(p.slides._sldIdLst):p.part.drop_rel(sid.rId);p.slides._sldIdLst.remove(sid)
    layout=next(x for x in p.slide_layouts if x.name=='SC Blank')
    def txt(sl,x,y,w,h,t,size=20,bold=False,color=NAVY):
        f=sl.shapes.add_textbox(I(x),I(y),I(w),I(h)).text_frame;f.word_wrap=True
        for a in ('margin_left','margin_right','margin_top','margin_bottom'):setattr(f,a,I(.02))
        # Paragraphs rather than literal linefeed in a run.
        for j,line in enumerate(t.split('\n')):
            para_obj=f.paragraphs[0] if j==0 else f.add_paragraph();para_obj.space_before=P(0);para_obj.space_after=P(0);para_obj.line_spacing=P(size*1.25);r=para_obj.add_run();r.text=line;r.font.name=font(lang);r.font.size=P(size);r.font.bold=bold;r.font.color.rgb=C.from_string(color)
            ea=OxmlElement('a:ea');ea.set('typeface',font(lang));r._r.get_or_add_rPr().append(ea)
    def new(t):
        sl=p.slides.add_slide(layout);txt(sl,.75,.35,11.9,.65,t,27,True);txt(sl,.75,1.03,11.8,.5,reader_meta(l,lang)+(' | '+label if style!='B' else ''),12,False,GRAY);return sl
    def groups(t,blocks):
        pages=group_layout(blocks)
        for j,page in enumerate(pages):
            sl=new(t+(f' ({j+1}/{len(pages)})' if len(pages)>1 else ''));y=1.6
            for label,body,h in page:
                txt(sl,.8,y,11.65,.36,label,16,True,BLUE)
                txt(sl,.8,y+.37,11.65,h-.42,body,17);y+=h
    summary='\n'.join(v['claim_text'][i] for i in v['summary_claim_ids'])
    decision=v['decision_request']
    # The decision must appear on the first slide; reject excessive text, never silently move it.
    if line_cost(summary,80)>10 or line_cost(decision,80)>4:raise ValueError('Executive first page too long')
    sl=new(title(l,lang));txt(sl,.8,1.53,11.65,.27,scope_context(l),11,False,GRAY)
    txt(sl,.8,1.84,11.65,.30,scope_line(l,lang),12,False,GRAY)
    txt(sl,.8,2.18,11.65,.29,reader_heading(style,lang),15,True,BLUE)
    if style=='C':
        txt(sl,.8,2.53,11.65,2.55,summary,18)
        txt(sl,.8,5.12,11.65,.32,('근거: ' if lang=='KO' else 'Basis: ')+', '.join(v['summary_claim_ids']),11,False,GRAY)
        txt(sl,.8,5.48,11.65,.30,'요청할 결정' if lang=='KO' else 'Decision requested',14,True,BLUE)
        txt(sl,.8,5.80,11.65,.68,decision,16,True)
    else:
        txt(sl,.8,2.53,11.65,.84,decision,16,True)
        txt(sl,.8,3.42,11.65,2.55,summary,18)
        txt(sl,.8,6.03,11.65,.34,('근거: ' if lang=='KO' else 'Basis: ')+', '.join(v['summary_claim_ids']),11,False,GRAY)
    aa=idx(l['actions'])
    txt(sl,.8,6.52,11.65,.27,first_owner_line(l,v,lang),11,True,BLUE)
    def action_slide(aid):
        parts=report_action_lines(l,v,aa[aid],lang)
        # Keep the full action on one slide when it fits a conservative row budget.
        heights=[max(.92,line_cost(x,94)*.29+.20) for x in parts[1:]]
        if len(parts)==4 and line_cost(parts[0],95)<=3 and sum(heights)+.18*len(heights)<=4.50:
            sl=new(lab['actions']);txt(sl,.8,1.62,11.65,.55,parts[0],15,True,BLUE);y=2.30
            for label,body in zip((lab['action'],lab['completion'],lab['escalation']),parts[1:]):
                h=max(.92,line_cost(body,94)*.29+.20)
                txt(sl,.8,y,1.67,.45,label,15,True,BLUE)
                txt(sl,2.55,y,9.90,h,body,16);y+=h+.18
            if y>6.80:raise ValueError('Action slide exceeds layout budget')
        else:groups(lab['actions'],[(aid,'\n'.join(parts))])
    reader_register=catalog and style in ('A','B') and aud==CATALOG_AUDIENCES[style]
    if reader_register:
        groups(lab['actions'],action_register_blocks(l,v,lang,v['priority_action_ids']))
    else:
        for aid in v['priority_action_ids']:action_slide(aid)
    other=[(v.get('claim_titles',{}).get(i,i)+f' [{i}]',v['claim_text'][i]) for i in v['claim_ids'] if i not in v['summary_claim_ids']]
    def operational_followup():
        remaining=[i for i in v['action_ids'] if i not in v['priority_action_ids']]
        if reader_register:
            if remaining:groups(lab['actions'],action_register_blocks(l,v,lang,remaining))
        else:
            for i in remaining:action_slide(i)
        for eid in v['evidence_ids']:
            e,data,(w,h)=ev[eid];sl=new(lab['source']);scale=min(11.6/w,3.8/h);sl.shapes.add_picture(io.BytesIO(data),I((13.333-w*scale)/2),I(1.55),width=I(w*scale),height=I(h*scale))
            detail=evidence_text(e)
            if line_cost(detail,140)<=6:txt(sl,.8,5.45,11.7,1.4,detail,11,False,GRAY)
            else:
                txt(sl,.8,5.45,11.7,.75,'Evidence metadata follows / 증거 정보 다음 장',14,False,GRAY)
                groups(lab['source'],[(eid,detail)])
    rs=report_rows(l,v,style)
    dt,dh=decision_table_labels(l,lang,lab)
    combine=bool(not reader_register and s.get('inventory_basis')=='LAB_EVENT_EXPORT' and len(rs)<=3 and len(other)==1 and line_cost(other[0][1],80)<=4)
    if other and not combine:groups(lab['observed'],other)
    if reader_register:
        operational_followup()
        dt=('부록 | ' if lang=='KO' else 'Appendix | ')+dt
    def slide_table(t,headers,records,widths,font_size=14,note=None):
        for n in range(0,len(records),6):
            chunk=records[n:n+6];sl=new(t+(f' ({n//6+1}/{(len(records)+5)//6})' if len(records)>6 else ''))
            tbl=sl.shapes.add_table(len(chunk)+1,len(headers),I(.8),I(1.70),I(11.65),I(.55+len(chunk)*.70)).table
            for col,w in zip(tbl.columns,widths):col.width=I(w)
            for i,row in enumerate([headers]+chunk):
                tbl.rows[i].height=I(.55 if i==0 else .70)
                for j,value in enumerate(row):
                    cell=tbl.cell(i,j);cell.fill.solid();cell.fill.fore_color.rgb=C.from_string(NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'))
                    cell.margin_left=cell.margin_right=I(.08);cell.margin_top=cell.margin_bottom=I(.05);cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                    q=cell.text_frame.paragraphs[0];q.space_before=q.space_after=P(0)
                    r=q.add_run();r.text=str(value);r.font.name=font(lang);r.font.size=P(font_size);r.font.bold=i==0;r.font.color.rgb=C.from_string('FFFFFF' if i==0 else NAVY)
                    ea=OxmlElement('a:ea');ea.set('typeface',font(lang));r._r.get_or_add_rPr().append(ea)
            if note and n+len(chunk)==len(records):
                y=1.95+.55+len(chunk)*.70
                txt(sl,.8,y,11.65,.42,note[0],16,True,BLUE)
                txt(sl,.8,y+.48,11.65,1.18,note[1],17)
    if rs and all(all(line_cost(val,b)<=3 for val,b in zip(row,(24,10,34,62))) for row in rs):
        slide_table(dt,dh,rs,(2.10,1.05,3.05,5.45),note=other[0] if combine else None)
    elif rs:
        groups(dt,[(row[0],f'{dh[1]}: {row[1]} | {dh[2]}: {row[2]} | {dh[3]}: {row[3]}') for row in rs])
        if combine:groups(lab['observed'],other)
    refs=list(linked_evidence_rows(l,v,lang));ref_title='주장별 근거 연결' if lang=='KO' else 'Claim-to-evidence references'
    if reader_register:ref_title=('부록 | ' if lang=='KO' else 'Appendix | ')+ref_title
    # Dense editable reference tables for bounded rows. Long values retain the
    # existing lossless segmented-text fallback, never truncate or shrink.
    def fits(row):
        return all(line_cost(value,budget)<=3 for value,budget in zip(row,(16,10,36,54)))
    if catalog:
        # All role-matched decks have the corresponding full analyst Word in
        # the same deliverable. Group links per claim instead of duplicating
        # a record row for every edge, without changing scope or evidence.
        compact_refs=list(catalog_reference_rows(l,v))
        headers=['Claim','근거 관측 ID' if lang=='KO' else 'Support observation IDs','반증 ID' if lang=='KO' else 'Contrary IDs']
        if compact_refs and all(all(line_cost(val,b)<=3 for val,b in zip(row,(24,72,18))) for row in compact_refs):
            slide_table(ref_title,headers,compact_refs,(2.45,7.30,1.90))
        elif compact_refs:
            groups(ref_title,[(row[0],headers[1]+': '+row[1]+' | '+headers[2]+': '+row[2]) for row in compact_refs])
        # Source details stay accessible without creating a standalone sparse
        # companion slide. The full Word accompanies every catalog deck.
        companion=f"{s['case_id']}_analyst_{lang}.docx"
        txt(p.slides[-1],.8,6.63,11.65,.30,('상세 원본·조사 범위: ' if lang=='KO' else 'Full source register and scope: ')+companion,11,False,GRAY)
    elif style=='A':
        blocks=[]
        for cid,body in brief_links(l,v,lang):
            missing=missing_discriminators(idx(l['claims'])[cid],lang)
            if missing:body+=('\n미확보: ' if lang=='KO' else '\nMissing: ')+'; '.join(missing)
            blocks.append((cid,body))
        groups(ref_title,blocks)
    elif refs and all(fits(row) for row in refs):
        headers=['Claim','관계' if lang=='KO' else 'Relation','Record / obs.','원본 시각 / 유형' if lang=='KO' else 'Source type / original time']
        pages=[refs[i:i+7] for i in range(0,len(refs),7)]
        for n,chunk in enumerate(pages,1):
            sl=new(ref_title+(f' ({n}/{len(pages)})' if len(pages)>1 else ''))
            t=sl.shapes.add_table(len(chunk)+1,4,I(.8),I(1.70),I(11.65),I(.50+len(chunk)*.61)).table
            for col,w in zip(t.columns,(1.55,1.30,3.65,5.15)):col.width=I(w)
            for i,row in enumerate([headers]+chunk):
                t.rows[i].height=I(.50 if i==0 else .61)
                for j,value in enumerate(row):
                    cell=t.cell(i,j);cell.fill.solid();cell.fill.fore_color.rgb=C.from_string(NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'))
                    cell.margin_left=cell.margin_right=I(.07);cell.margin_top=cell.margin_bottom=I(.04);cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                    q=cell.text_frame.paragraphs[0];q.space_before=q.space_after=P(0)
                    r=q.add_run();r.text=str(value);r.font.name=font(lang);r.font.size=P(13);r.font.bold=i==0;r.font.color.rgb=C.from_string('FFFFFF' if i==0 else NAVY)
                    ea=OxmlElement('a:ea');ea.set('typeface',font(lang));r._r.get_or_add_rPr().append(ea)
    elif refs:
        groups(ref_title,[(row[0]+' / '+row[1],row[2]+' | '+row[3]) for row in refs])
    if style=='C':groups('판단 근거 및 미확보 증거' if lang=='KO' else 'Assessment and missing discriminators',list(catalog_missing_claims(l,v,lang) if catalog else detail_claims(l,v,lang)))
    if catalog and aud=='analyst':
        # The full observation and coverage register remains in the matched
        # analyst Word report. This briefing still uses the analyst's claims,
        # decisions, actions, and all of its selected original evidence.
        groups('원본 원장 및 조사 범위' if lang=='KO' else 'Source register and investigation scope',[
            ('조사 범위' if lang=='KO' else 'Coverage',
             '\n'.join(f"{q['id']} | {q['status']} | {q['source']} | count: {q['result_count']}" for q in l['coverage']) or ('자료 없음' if lang=='KO' else 'Not supplied'))])
    if not reader_register:operational_followup()
    p.save(out/f"{s['case_id']}_{aud}_{lang}.pptx")


def main():
    a=argparse.ArgumentParser();a.add_argument('ledger',type=Path);a.add_argument('--validator',type=Path,required=True);a.add_argument('--template',type=Path,required=True);a.add_argument('--logos',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--style',choices=['A','B','C']);a.add_argument('--catalog',action='store_true',help='Generate the 12 role-matched A/B/C KO/EN Word/PPT reports');q=a.parse_args()
    if q.catalog and q.style is not None:a.error('--catalog generates all three roles; do not combine with --style')
    validate(q.ledger,q.validator);l=json.loads(q.ledger.read_text(encoding='utf-8'));ev=prepare(l,q.ledger.parent)
    with zipfile.ZipFile(q.logos) as z:logo=z.read('SC_Horizontal_full-color-black.png')
    q.output.mkdir(parents=True,exist_ok=False)
    for lang in ('KO','EN'):
        if q.catalog:
            for style,aud in CATALOG_AUDIENCES.items():
                doc(l,lang,aud,logo,ev,q.output,style=style)
                deck(l,lang,q.template,ev,q.output,style=style,aud=aud,catalog=True)
        else:
            style=q.style or 'B'
            for aud in ('customer','analyst'):doc(l,lang,aud,logo,ev,q.output,style=style)
            deck(l,lang,q.template,ev,q.output,style=style)
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(q.output.iterdir())};(q.output/'output_sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
if __name__=='__main__':main()
