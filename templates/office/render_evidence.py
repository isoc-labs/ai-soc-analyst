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


def report_rows(l,v):
    if l['scope'].get('inventory_basis')=='LAB_EVENT_EXPORT':
        ob=idx(l['observations'])
        return [[d['scope_id'],str(ob[d['api_result_summary_id']]['value']['unique_events']),ob[d['api_result_summary_id']]['value']['api_result'],d['verdict']+' / '+d['outcome']+' / '+d['confidence']] for d in l['decisions'] if d['scope_type']=='ENTITY_ACTION']
    return scoped_rows(l,v,rows)


def decision_table_labels(l,lang,lab):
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
    # Fixed first-page fields must fit; reject rather than silently omit or clip.
    if line_cost(meta(l),100)>3: raise ValueError('Case header too long')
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
    return scoped_title(l,lang,fallback)


def evidence_text(e):
    return f"{e['id']} | {e['caption']} | {e['verification']}\n{e['source']} | {e['captured_at']}\nSHA-256: {e['local_sha256']}"


def scope_context(l):
    s=l['scope'];return f"{s['site']} / {s['tenant']} | {s['snapshot']}"


def first_owner_line(l,v,lang):
    a=idx(l['actions'])[v['priority_action_ids'][0]]
    return ('최우선 담당: ' if lang=='KO' else 'First priority owner: ')+a['role_id']


def scope_line(l,lang):
    """Accounted includes explicitly inaccessible alerts; it does not mean investigated."""
    s=l['scope']; accessible=len(s['accessible_alert_ids']); unavailable=len(s['unavailable_alert_ids'])
    expected=s.get('expected_total')
    if s.get('inventory_basis')=='LAB_EVENT_EXPORT':
        i=s['event_inventory']
        if lang=='KO':return f"실험 로그 {i['source_rows']}행 / 고유 이벤트 {i['unique_events']}건 / 중복 {i['duplicate_rows']}행 | Alert 자료 없음"
        return f"Lab export {i['source_rows']} rows / {i['unique_events']} unique events / {i['duplicate_rows']} duplicates | No alert inventory"
    if s.get('inventory_basis')=='PUBLISHED_EXPORT':
        if lang=='KO':return f'배포본 Alert {accessible+unavailable}/{expected} (접근 {accessible}, 불가 {unavailable}) | 실제 전체 미확인 | 대응 미실행'
        return f'Export alerts {accessible+unavailable}/{expected} ({accessible} accessible, {unavailable} unavailable) | real total unknown | response not executed'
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


def editorial_table(d,headers,rows,lang,widths):
    t=d.add_table(rows=1,cols=len(headers));t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    for i,row in enumerate([headers]+list(rows)):
        cells=t.rows[0].cells if i==0 else t.add_row().cells
        for cell,value,w in zip(cells,row,widths):
            cell.width=Inches(w);p=cell.paragraphs[0];p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(3)
            run(p,value,lang,10,i==0,'FFFFFF' if i==0 else NAVY)
            sh=DX('w:shd');sh.set(qn('w:fill'),NAVY if i==0 else ('F1F4F8' if i%2 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
        if i==0:t.rows[0]._tr.get_or_add_trPr().append(DX('w:tblHeader'))
    return t


def doc(l,lang,aud,logo,ev,out):
    v=l['views'][lang][aud]; lab=LABELS[lang]; s=l['scope']; d=Document(); sec=d.sections[0]
    sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.left_margin=sec.right_margin=Inches(.80);sec.top_margin=sec.bottom_margin=Inches(.80)
    p=sec.header.paragraphs[0];p.add_run().add_picture(io.BytesIO(logo),width=Inches(1.65));p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    f=sec.footer.paragraphs[0];run(f,s['case_id']+' | '+s['status']+' | RECOMMENDED_NOT_EXECUTED | HUMAN REVIEW PENDING | ',lang,8,False,GRAY);field=DX('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
    para(d,lab[aud],lang,12,True,BLUE);para(d,title(l,lang),lang,23,True);para(d,meta(l),lang,10,True,GRAY)
    para(d,scope_context(l)+f" | score {s.get('score','—')}",lang,10,False,GRAY,3)
    para(d,scope_line(l,lang),lang,10,False,GRAY,8)
    head(d,lab['assessment'],lang)
    for i in v['summary_claim_ids']:para(d,v['claim_text'][i]+f' [{i}]',lang,11)
    para(d,unresolved_line(l,v,lang),lang,10,False,GRAY,8)
    head(d,'지금 필요한 결정' if lang=='KO' else 'Decision requested',lang);para(d,v.get('decision_request','—'),lang,11,True)
    head(d,'우선 조치' if lang=='KO' else 'Immediate next steps',lang)
    aa=idx(l['actions'])
    for i in v['priority_action_ids']:
        a=report_action_lines(l,v,aa[i],lang);para(d,a[0],lang,10,True,BLUE,3);para(d,a[1],lang,10)
    dt,dh=decision_table_labels(l,lang,lab);d.add_page_break();head(d,dt,lang);editorial_table(d,dh,report_rows(l,v),lang,[1.45,.75,1.65,2.82])
    head(d,lab['observed'],lang)
    for i in v['claim_ids']:
        if i not in v['summary_claim_ids']:para(d,f"[{i}] {v['claim_text'][i]}",lang,11)
    head(d,'주장별 근거 연결' if lang=='KO' else 'Claim-to-evidence references',lang)
    editorial_table(d,['Claim','관계' if lang=='KO' else 'Relation','Record / obs.','원본 시각 / 유형' if lang=='KO' else 'Source type / original time'],linked_evidence_rows(l,v,lang),lang,[1.0,1.1,2.0,2.57])
    head(d,lab['actions'],lang)
    for i in v['action_ids']:
        for j,line in enumerate(report_action_lines(l,v,aa[i],lang)):para(d,line,lang,10,j==0,BLUE if j==0 else NAVY,3)
    if aud=='analyst':
        head(d,lab['trace'],lang)
        for c in l['claims']:para(d,f"{c['id']} | {c['status']} | support: {', '.join(c['observation_ids']) or '—'} | contrary: {', '.join(c['contrary_ids']) or '—'}",lang,10)
        if l.get('scope_contract')=='1.0':
            for dec in l['decisions']:
                para(d,f"{dec['id']} | {dec['scope_type']} / {dec['scope_id']} / {dec['entity_id']} | {dec['verdict']} / {dec['outcome']} / {dec['confidence']}\nClaims: {', '.join(dec['claim_ids'])} | Effect: {dec.get('effect_claim_id','—')} | Operation: {dec.get('operation_id','—')}\n{dec['rationale']}",lang,9)
        for o in l['observations']:
            para(d,f"{o['id']} | {o['source_type']} | {o['record_id']}\n{o['field']}: {o['value']}\nOriginal: {o['original_time']} | Display: {o['display_time']} | Evidence: {o['evidence_id']}",lang,9)
            if o.get('derived_from'):
                para(d,('집계 근거: ' if lang=='KO' else 'Derived from: ')+', '.join(o['derived_from']),lang,9)
        head(d,lab['limits'],lang)
        for q in l['coverage']:para(d,f"{q['id']} | {q['status']} | {q['source']}\n{q['filters']} | {q['zone']} | count: {q['result_count']}\n{q['limitations']}",lang,10)
    for eid in v['evidence_ids']:
        e,data,(w,h)=ev[eid];d.add_page_break();head(d,lab['source']+' '+eid,lang)
        d.add_picture(io.BytesIO(data),width=Inches(min(6.7,6.8*w/h)));para(d,evidence_text(e),lang,9,False,GRAY)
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


def bounded_segments(text, limit=340, units=10, budget=80):
    """Preserve exact text while bounding both characters and estimated rows."""
    while text:
        lo,hi=1,min(limit,len(text))
        while lo<hi:
            mid=(lo+hi+1)//2
            if line_cost(text[:mid],budget)<=units:lo=mid
            else:hi=mid-1
        cut=lo
        if line_cost(text[:cut],budget)>units:raise ValueError('Text cannot fit row budget')
        if cut<len(text):
            split=max(text.rfind(' ',0,cut),text.rfind('\n',0,cut))+1
            if split>=cut//2 and split>0:cut=split
        yield text[:cut];text=text[cut:]


def deck(l,lang,template,ev,out):
    v=l['views'][lang]['executive'];lab=LABELS[lang];s=l['scope'];p=Presentation(template)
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
        sl=p.slides.add_slide(layout);txt(sl,.75,.35,11.9,.65,t,27,True);txt(sl,.75,1.03,11.8,.5,meta(l),12,False,GRAY);return sl
    def groups(t,blocks):
        # Group short related text; long blocks are split into bounded pages.
        pages=[];page=[];cost=0
        for label,body in blocks:
            if line_cost(label,95)>2:
                body=label+'\n'+body;label='Detail / 상세'
            for n,part in enumerate(bounded_segments(body)):
                name=label+(f' ({n+1})' if n else '')
                units=2+line_cost(part,80)
                if page and cost+units>14:pages.append(page);page=[];cost=0
                page.append((name,part,units));cost+=units
        if page:pages.append(page)
        for j,page in enumerate(pages):
            sl=new(t+(f' ({j+1}/{len(pages)})' if len(pages)>1 else ''));y=1.6
            for label,body,units in page:
                h=units*.33
                txt(sl,.8,y,11.65,.36,label,16,True,BLUE)
                txt(sl,.8,y+.37,11.65,h-.34,body,17);y+=h
    summary='\n'.join(v['claim_text'][i]+f' [{i}]' for i in v['summary_claim_ids'])
    decision=v['decision_request']
    # The decision must appear on the first slide; reject excessive text, never silently move it.
    if line_cost(summary,80)>10 or line_cost(decision,80)>4:raise ValueError('Executive first page too long')
    sl=new(title(l,lang));txt(sl,.8,1.53,11.65,.27,scope_context(l),11,False,GRAY)
    txt(sl,.8,1.84,11.65,.30,scope_line(l,lang),12,False,GRAY)
    txt(sl,.8,2.2,11.65,2.72,summary,16)
    txt(sl,.8,4.97,11.65,.26,unresolved_line(l,v,lang),11,False,GRAY)
    txt(sl,.8,5.28,11.65,.35,'요청할 결정' if lang=='KO' else 'Decision requested',16,True,BLUE)
    txt(sl,.8,5.65,11.65,.84,decision,16,True)
    aa=idx(l['actions'])
    txt(sl,.8,6.52,11.65,.27,first_owner_line(l,v,lang),11,True,BLUE)
    groups(lab['actions'],[(i,'\n'.join(report_action_lines(l,v,aa[i],lang))) for i in v['priority_action_ids']])
    other=[(v.get('claim_titles',{}).get(i,i)+f' [{i}]',v['claim_text'][i]) for i in v['claim_ids'] if i not in v['summary_claim_ids']]
    if other:groups(lab['observed'],other)
    rs=report_rows(l,v)
    dt,dh=decision_table_labels(l,lang,lab)
    if rs:groups(dt,[(row[0],f'{dh[1]}: {row[1]} | {dh[2]}: {row[2]} | {dh[3]}: {row[3]}') for row in rs])
    refs=list(linked_evidence_rows(l,v,lang));ref_title='주장별 근거 연결' if lang=='KO' else 'Claim-to-evidence references'
    # Dense editable reference tables for bounded rows. Long values retain the
    # existing lossless segmented-text fallback, never truncate or shrink.
    def fits(row):
        return all(line_cost(value,budget)<=3 for value,budget in zip(row,(16,10,36,54)))
    if refs and all(fits(row) for row in refs):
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
    extra=[(i,'\n'.join(report_action_lines(l,v,aa[i],lang))) for i in v['action_ids'] if i not in v['priority_action_ids']]
    if extra:groups(lab['actions'],extra)
    for eid in v['evidence_ids']:
        e,data,(w,h)=ev[eid];sl=new(lab['source']);scale=min(11.6/w,3.8/h);sl.shapes.add_picture(io.BytesIO(data),I((13.333-w*scale)/2),I(1.55),width=I(w*scale),height=I(h*scale))
        detail=evidence_text(e)
        if line_cost(detail,140)<=6:txt(sl,.8,5.45,11.7,1.4,detail,11,False,GRAY)
        else:
            txt(sl,.8,5.45,11.7,.75,'Evidence metadata follows / 증거 정보 다음 장',14,False,GRAY)
            groups(lab['source'],[(eid,detail)])
    p.save(out/f"{s['case_id']}_executive_{lang}.pptx")


def main():
    a=argparse.ArgumentParser();a.add_argument('ledger',type=Path);a.add_argument('--validator',type=Path,required=True);a.add_argument('--template',type=Path,required=True);a.add_argument('--logos',type=Path,required=True);a.add_argument('--output',type=Path,required=True);q=a.parse_args()
    validate(q.ledger,q.validator);l=json.loads(q.ledger.read_text(encoding='utf-8'));ev=prepare(l,q.ledger.parent)
    with zipfile.ZipFile(q.logos) as z:logo=z.read('SC_Horizontal_full-color-black.png')
    q.output.mkdir(parents=True,exist_ok=False)
    for lang in ('KO','EN'):
        for aud in ('customer','analyst'):doc(l,lang,aud,logo,ev,q.output)
        deck(l,lang,q.template,ev,q.output)
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(q.output.iterdir())};(q.output/'output_sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
if __name__=='__main__':main()
