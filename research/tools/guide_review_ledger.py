"""Integrate reviewed GUIDE export assertions into canonical ledger v0.4.

No evaluator access. Analyst supplies notes and judgments; code checks identity,
scope and provenance, not semantic truth. This adapter permits abstention only.
"""
import argparse
import collections
import json
import os
import re
from pathlib import Path
from guide_case_batches import (encode, sha, require, validate_delivery,
    reconcile_review_receipts, load_observable_manifest, transport_receipt)

def load_case(source,batches,cid):
    manifest=load_observable_manifest(source)
    digest=manifest[cid]
    raw=(source/'observable'/f'{cid}.json').read_bytes()
    require(sha(raw)==digest,'observable digest')
    p=json.loads(raw)
    root=batches/cid
    pb=(root/'plan.json').read_bytes();plan=json.loads(pb)
    require(pb==encode(plan),'plan bytes')
    chunks=[]
    for e in plan['chunks']:
        b=(root/'chunks'/f"{e['chunk_id']}.json").read_bytes()
        require(sha(b)==e['sha256'],'chunk digest')
        chunks.append(json.loads(b))
    validate_delivery(p,digest,plan,chunks)
    return p,digest,plan,chunks

def build_ledger(p,digest,plan,chunks,review,snapshot):
    cid=plan['case_id']
    required={'case_id','plan_sha256','review_receipts','alert_assessments','case_assessment','action'}
    require(set(review) in (required,required|{'original_queries'}),'assessment fields')
    require(review['case_id']==cid and review['plan_sha256']==sha(encode(plan)),'assessment binding')
    result=reconcile_review_receipts(p,digest,plan,chunks,review['review_receipts'])
    notes={x['record_id']:x for r in review['review_receipts'] for x in r['record_reviews']}
    rows=p['initial_alert']['records']
    by_alert=collections.defaultdict(list)
    for r in rows:by_alert[r['alert_alias']].append(r)
    require(set(review['alert_assessments'])==set(by_alert),'alert accounting')
    require(result['author_reported_reviewed_records']==len(rows),'this adapter requires review of every exported row; retain partial receipts separately')
    def localized(x):
        require(isinstance(x,dict) and set(x)=={'EN','KO'} and all(isinstance(v,str) and v.strip() for v in x.values()),'localized text')
        return x
    def assessment(a,allowed):
        require(set(a)=={'statement','rationale','missing','support_record_ids','gap_support_record_ids','contrary_record_ids','verdict','outcome','confidence'},'assessment keys')
        require((a['verdict'],a['outcome'],a['confidence'])==('INCONCLUSIVE','UNKNOWN','LOW'),'unsupported verdict for assertion-only adapter')
        localized(a['statement']);localized(a['rationale'])
        require(isinstance(a['missing'],list) and a['missing'] and all(isinstance(x,str) and x.strip() for x in a['missing']),'missing discriminators')
        sup,con=a['support_record_ids'],a['contrary_record_ids']
        gap=a['gap_support_record_ids']
        require(isinstance(gap,list) and len(gap)==len(set(gap)) and set(gap)<=set(sup) and set(gap).isdisjoint(con),'gap references')
        require(isinstance(sup,list) and isinstance(con,list) and bool(sup) and len(sup)==len(set(sup)) and len(con)==len(set(con)) and set(sup).isdisjoint(con) and set(sup+con)<=allowed,'assessment references')
        return a
    l={'version':'0.4','scope_contract':'1.0',
       'scope':{'case_id':cid,'site':'GUIDE v2 Test export','tenant':'Anonymized research','source_zone':'UTC','snapshot':snapshot,'data_kind':'UNKNOWN','status':'PARTIAL','inventory_basis':'PUBLISHED_EXPORT','expected_real_alert_count':None,'accessible_alert_ids':sorted(by_alert),'unavailable_alert_ids':[],'expected_total':len(by_alert)},
       'entities':[{'id':'CASE-EXPORT','label':'Export case (not verified affected asset)'}]+[{'id':aid,'label':'Alert scope '+aid} for aid in sorted(by_alert)],
       'evidence':[],
       'coverage':[{'id':'Q-EXPORT','source':'GUIDE v2 published Test.csv restricted observable projection','filters':'Frozen observable SHA-256: '+digest+'; plan SHA-256: '+sha(encode(plan)),'zone':'UTC','limitations':'Review of publisher-derived assertions only. UTC review snapshot; supplied timestamps perturbed. Export denominator known, real incident denominator unknown. No raw event, identities, authorization or actual effects verified.','status':'PERFORMED','start':snapshot,'end':snapshot,'result_count':len(rows)},
                   {'id':'Q-ORIGINAL','source':'Original telemetry relevant to the scoped hypotheses','filters':'No authorized original telemetry supplied','zone':'UTC','limitations':'Original queries not performed','status':'NOT_PERFORMED','result_count':None}],
       'observations':[],'claims':[],'decisions':[],'actions':[],'views':{}}
    # Requested original sources are a plan, never a performed query or negative finding.
    if 'original_queries' in review:
        queries=review['original_queries'];require(isinstance(queries,list) and 1<=len(queries)<=16,'original query inventory')
        planned=[];covered=set();seen=set()
        for i,q in enumerate(queries,1):
            require(isinstance(q,dict) and set(q)=={'source','role_id','question','alert_ids'},'original query fields')
            require(all(isinstance(q[k],str) and q[k].strip() for k in ('source','role_id','question')),'original query text')
            require(re.fullmatch(r'[A-Za-z0-9_-]{1,64}',q['role_id']) is not None,'original query role')
            aids=q['alert_ids'];require(isinstance(aids,list) and aids and all(isinstance(a,str) and a in by_alert for a in aids) and len(aids)==len(set(aids)),'original query alert scope')
            key=(q['source'],q['role_id'],q['question']);require(key not in seen,'duplicate original query');seen.add(key);covered.update(aids)
            planned.append({'id':f'Q-ORIGINAL-{i:02d}','source':q['source'],'filters':f"Owner: {q['role_id']} | Export alerts: {', '.join(aids)} | Question: {q['question']}",'zone':'UNKNOWN','limitations':'Actual identity and unperturbed event window must be recovered from authorized original records; no query executed. Published timestamps are not an original-event query window.','status':'NOT_PERFORMED','result_count':None})
        require(covered==set(by_alert),'original query plan omits alerts')
        l['coverage']=l['coverage'][:1]+planned
    for r in rows:
        rid=r['record_alias']
        l['observations'].append({'id':'O-'+rid,'record_id':rid,'field':'GUIDE projected source assertions','value':r['source_assertions'],'unit':'record','entity_id':r['alert_alias'],'coverage_id':'Q-EXPORT','source_type':'VENDOR_ASSERTION','original_time':None,'display_time':None,'capture_time':None,'evidence_id':None})
    translations={}
    def claim(id,entity,status,text,sup,con,missing):
        text=localized(text)
        l['claims'].append({'id':id,'entity_id':entity,'statement':text['EN'],'status':status,'observation_ids':['O-'+r for r in sup],'contrary_ids':['O-'+r for r in con],'missing':missing,'negative':False})
        translations[id]=text
    def add_assessment(a,entity,scope_type,scope_id,allowed):
        a=assessment(a,allowed)
        src='C-SOURCE-'+entity;unk='C-GAP-'+entity
        claim(src,entity,'SOURCE_ASSERTION',a['statement'],a['support_record_ids'],[],[])
        claim(unk,entity,'UNKNOWN',a['rationale'],a['gap_support_record_ids'],a['contrary_record_ids'],a['missing'])
        d={'id':'D-'+entity,'scope_type':scope_type,'scope_id':scope_id,'entity_id':entity,'verdict':a['verdict'],'outcome':a['outcome'],'confidence':a['confidence'],'claim_ids':[src,unk],'rationale':a['rationale']['EN']}
        if scope_type=='CASE':d['local_effect_decision_ids']=[]
        l['decisions'].append(d)
    add_assessment(review['case_assessment'],'CASE-EXPORT','CASE',cid,set(notes))
    for aid in sorted(by_alert):
        a=review['alert_assessments'][aid]
        add_assessment(a,aid,'ALERT',aid,{r['record_alias'] for r in by_alert[aid]})
    action=review['action']
    require(set(action)=={'instruction','completion','escalation'},'action fields')
    localized(action['instruction']);localized(action['completion']);localized(action['escalation'])
    reason=['C-GAP-CASE-EXPORT']
    l['actions']=[{'id':'A-VERIFY','priority':'P2','role_id':'SOC','target_id':'CASE-EXPORT','reason_claim_ids':reason,'completion_id':'CR-VERIFY','escalation_id':'ER-VERIFY','completion':action['completion']['EN'],'escalation':action['escalation']['EN'],'state':'RECOMMENDED_NOT_EXECUTED','localized':{lang:{k:v[lang] for k,v in action.items()} for lang in ('EN','KO')}}]
    all_claims=list(translations)
    for lang in ('EN','KO'):
        l['views'][lang]={}
        for audience in ('analyst','customer','executive'):
            claims=all_claims if audience=='analyst' else ['C-GAP-CASE-EXPORT']
            l['views'][lang][audience]={'claim_ids':claims,'decision_ids':[d['id'] for d in l['decisions']],'action_ids':['A-VERIFY'],'priority_action_ids':['A-VERIFY'],'summary_claim_ids':['C-GAP-CASE-EXPORT'],'evidence_ids':[],'decision_request':('Authorize original-evidence collection and assign a SOC reviewer.' if lang=='EN' else '원본 증거 확보 승인 및 SOC 담당자 지정.'),'claim_text':{c:translations[c][lang] for c in claims},'action_text':{'A-VERIFY':action['instruction'][lang]}}
    return l,result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('batches',type=Path);ap.add_argument('review',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--snapshot',required=True);args=ap.parse_args()
    os.umask(0o077)
    review=json.loads(args.review.read_bytes())
    p,digest,plan,chunks=load_case(args.source,args.batches,review['case_id'])
    l,result=build_ledger(p,digest,plan,chunks,review,args.snapshot)
    args.output.mkdir(mode=0o700,exist_ok=False)
    (args.output/'ledger.json').write_bytes(encode(l))
    (args.output/'coverage.json').write_bytes(encode(result))
    print(json.dumps({'observations':len(l['observations']),'alerts':len(l['scope']['accessible_alert_ids']),'claims':len(l['claims']),'decisions':len(l['decisions']),'author_reported_reviewed_records':result['author_reported_reviewed_records'],'fully_reviewed_export_alerts':result['fully_reviewed_export_alerts'],'independent_review_verified':False,'qualified_heldout':0},sort_keys=True))
if __name__=='__main__':main()
