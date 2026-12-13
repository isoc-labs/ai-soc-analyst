"""Bounded observable-only case delivery and coverage receipts.

This is a GUIDE v2 quarantine adapter, not an analyst or an adjudicator.
Delivery, self-reported review, and independent evidence verification are distinct.
Never read evaluator payloads. Keep all plans/chunks/receipts private.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
from build_guide_full_candidates import validate_payload

MAX_ROWS = 128
MAX_BYTES = 65536
MANIFEST_SHA = 'd106ae8e5a8e0ba5709be3294fd0d48fd058ba2cfdf0d227a5810357e2dad7b2'

def encode(x):
    return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:raise ValueError(message)

def write(path,data):
    with path.open('xb') as f:f.write(data)
    path.chmod(0o600)

def order_key(alias,prefix):
    require(isinstance(alias,str) and alias.startswith(prefix) and alias[len(prefix):].isascii() and alias[len(prefix):].isdigit(),'invalid alias')
    n=int(alias[len(prefix):])
    require(n>0,'invalid alias number')
    return n

def chunk_object(p,source_sha,index,records):
    return {'version':'1.0','case_id':p['initial_alert']['case_id'],'source_observable_sha256':source_sha,
            'chunk_id':f'B{index:04d}','coverage':p['coverage'],'source_metadata':p['source_metadata'],'records':records}

def make_plan(p,source_sha,max_rows=MAX_ROWS,max_bytes=MAX_BYTES):
    cid=p['initial_alert']['case_id']
    validate_payload(p,cid)
    require(type(max_rows) is int and 1<=max_rows<=MAX_ROWS and type(max_bytes) is int and 1<=max_bytes<=MAX_BYTES,'invalid limits')
    require(isinstance(source_sha,str) and len(source_sha)==64 and all(c in '0123456789abcdef' for c in source_sha),'bad digest')
    records=p['initial_alert']['records']
    require(records,'empty case')
    by_alert=collections.defaultdict(list)
    for r in records:
        order_key(r['record_alias'],'R');order_key(r['alert_alias'],'AL')
        by_alert[r['alert_alias']].append(r)
    # Keep related alerts adjacent; split oversized alert groups instead of dropping rows.
    ordered=[r for aid in sorted(by_alert,key=lambda a:order_key(a,'AL')) for r in sorted(by_alert[aid],key=lambda r:order_key(r['record_alias'],'R'))]
    chunks=[];current=[];size=len(encode(chunk_object(p,source_sha,1,[])))
    for r in ordered:
        record_bytes=len(encode(r))-1
        if len(current)+1>max_rows or size+record_bytes+bool(current)>max_bytes:
            require(current,'single record exceeds byte budget')
            chunks.append(chunk_object(p,source_sha,len(chunks)+1,current))
            current=[];size=len(encode(chunk_object(p,source_sha,len(chunks)+1,[])))
        require(size+record_bytes+bool(current)<=max_bytes,'single record exceeds byte budget')
        size+=record_bytes+bool(current);current.append(r)
    if current:chunks.append(chunk_object(p,source_sha,len(chunks)+1,current))
    entries=[];alert_chunks=collections.defaultdict(list)
    for c in chunks:
        aids=sorted({r['alert_alias'] for r in c['records']},key=lambda a:order_key(a,'AL'))
        for aid in aids:alert_chunks[aid].append(c['chunk_id'])
        data=encode(c)
        entries.append({'chunk_id':c['chunk_id'],'sha256':sha(data),'bytes':len(data),'record_ids':[r['record_alias'] for r in c['records']],'alert_ids':aids})
    plan={'version':'1.0','case_id':cid,'source_observable_sha256':source_sha,'limits':{'max_rows':max_rows,'max_bytes':max_bytes},
          'scope_status':'PARTIAL','expected_real_alert_count':None,'export_alert_count':len(by_alert),'export_record_count':len(records),
          'chunks':entries,'alert_chunks':dict(alert_chunks)}
    return plan,chunks

def validate_delivery(p,source_sha,plan,chunks):
    require(plan['source_observable_sha256']==source_sha,'source binding')
    # Recompute plan from authoritative observable, not from delivered inventory.
    expected,expected_chunks=make_plan(p,source_sha,**plan['limits'])
    require(plan==expected,'plan differs from source')
    ids=[c['chunk_id'] for c in chunks]
    require(len(ids)==len(set(ids)),'duplicate chunk')
    require(set(ids)=={c['chunk_id'] for c in expected_chunks},'missing or foreign chunk')
    actual={c['chunk_id']:c for c in chunks}
    source_rows={r['record_alias']:r for r in p['initial_alert']['records']}
    received={}
    for c,e in zip(expected_chunks,plan['chunks']):
        a=actual[c['chunk_id']]
        require(encode(a)==encode(c) and sha(encode(a))==e['sha256'],'chunk bytes differ')
        require(len(a['records'])<=plan['limits']['max_rows'] and len(encode(a))<=plan['limits']['max_bytes'],'chunk budget')
        for r in a['records']:
            require(r['record_alias'] not in received,'duplicate record')
            received[r['record_alias']]=r
    require(received==source_rows,'record reconciliation')
    return {'delivered_chunks':len(chunks),'delivered_records':len(received),'delivered_alerts':len({r['alert_alias'] for r in received.values()}),'delivery_verified':True}

def transport_receipt(plan,c):
    # A mechanical receipt does not indicate that any record was analyzed.
    return {'version':'1.0','case_id':plan['case_id'],'plan_sha256':sha(encode(plan)),
            'chunk_id':c['chunk_id'],'chunk_sha256':sha(encode(c)),'receipt_kind':'TRANSPORT_ONLY',
            'record_ids':[r['record_alias'] for r in c['records']],'review_status':'NOT_REVIEWED'}

def validate_receipts(plan,chunks,receipts):
    expected={c['chunk_id']:transport_receipt(plan,c) for c in chunks}
    seen=set()
    for r in receipts:
        cid=r.get('chunk_id')
        require(cid in expected and cid not in seen,'duplicate or foreign receipt')
        require(r==expected[cid],'receipt mismatch or false review claim')
        seen.add(cid)
    require(seen==set(expected),'missing receipt')
    return {'transport_receipts':len(seen),'analysis_reviewed_records':0,'analysis_reviewed_alerts':0,
            'analysis_status':'NOT_PERFORMED','real_investigation_scope':'PARTIAL','qualified_heldout':0}

def reconcile_review_receipts(p,source_sha,plan,chunks,reviews):
    """Validate author-reported review coverage, never independent adjudication.

    All chunks must have a receipt. Unreviewed records stay explicitly unreviewed.
    No alert verdict, original-event assertion or case outcome is accepted here.
    """
    validate_delivery(p,source_sha,plan,chunks)
    expected={c['chunk_id']:c for c in chunks};seen=set();reviewed=set();unreviewed=set()
    record_alert={r['record_alias']:r['alert_alias'] for c in chunks for r in c['records']}
    plan_sha=sha(encode(plan))
    for r in reviews:
        require(set(r)=={'version','case_id','plan_sha256','chunk_id','chunk_sha256','receipt_kind','record_reviews'},'review receipt fields')
        cid=r['chunk_id'];require(cid in expected and cid not in seen,'duplicate or foreign review')
        c=expected[cid]
        require((r['version'],r['case_id'],r['plan_sha256'],r['chunk_sha256'],r['receipt_kind'])==('1.0',plan['case_id'],plan_sha,sha(encode(c)),'AUTHOR_REVIEW'),'review binding')
        ids={x['record_alias'] for x in c['records']};local=set()
        for x in r['record_reviews']:
            require(set(x)=={'record_id','status','note'},'review record fields')
            rid=x['record_id'];require(rid in ids and rid not in local,'duplicate or foreign reviewed record')
            require(x['status'] in ('REVIEWED_SOURCE_ASSERTION','UNREVIEWED') and isinstance(x['note'],str) and bool(x['note'].strip()),'review status or note')
            local.add(rid)
            (reviewed if x['status']=='REVIEWED_SOURCE_ASSERTION' else unreviewed).add(rid)
        require(local==ids,'missing record review accounting');seen.add(cid)
    require(seen==set(expected),'missing review receipt')
    require(reviewed.isdisjoint(unreviewed) and reviewed|unreviewed==set(record_alert),'review reconciliation')
    aid_rows=collections.defaultdict(set)
    for rid,aid in record_alert.items():aid_rows[aid].add(rid)
    coverage={aid:('FULLY_REVIEWED_SOURCE_ASSERTIONS' if ids<=reviewed else 'PARTIAL' if ids&reviewed else 'UNREVIEWED') for aid,ids in aid_rows.items()}
    return {'review_receipts':len(seen),'author_reported_reviewed_records':len(reviewed),'unreviewed_records':len(unreviewed),
            'alert_review_status':coverage,'fully_reviewed_export_alerts':sum(x=='FULLY_REVIEWED_SOURCE_ASSERTIONS' for x in coverage.values()),
            'real_investigation_scope':'PARTIAL','independent_review_verified':False,'original_events_verified':0,'qualified_heldout':0}

def load_observable_manifest(source):
    raw=(source/'manifest.json').read_bytes()
    require(sha(raw)==MANIFEST_SHA,'private frozen manifest digest')
    m=json.loads(raw)
    require(m['version']=='0.1' and len(m['entries'])==60,'manifest size')
    expected={}
    for e in m['entries']:
        require((e['split'],e['admission'],e['adjudication'],e['group_status'])==('quarantine','PENDING','UNREVIEWED','UNKNOWN'),'unqualified entry')
        cid=e['id']
        require(cid not in expected and cid.isascii() and cid.replace('-','').isalnum(),'case ID')
        expected[cid]=e['observable_sha256']
    require({p.stem for p in (source/'observable').glob('*.json')}==set(expected),'observable inventory')
    return expected

def run(source,out,verify=False):
    os.umask(0o077)
    expected=load_observable_manifest(source)
    if not verify:out.mkdir(mode=0o700,exist_ok=False)
    require(out.is_dir(),'output not found')
    totals=collections.Counter()
    for cid,digest in sorted(expected.items()):
        raw=(source/'observable'/f'{cid}.json').read_bytes()
        require(sha(raw)==digest,'observable digest')
        p=json.loads(raw);validate_payload(p,cid)
        plan,chunks=make_plan(p,digest)
        receipts=[transport_receipt(plan,c) for c in chunks]
        root=out/cid
        if not verify:
            root.mkdir(mode=0o700)
            (root/'chunks').mkdir(mode=0o700);(root/'receipts').mkdir(mode=0o700)
            write(root/'plan.json',encode(plan))
            for c,r in zip(chunks,receipts):
                write(root/'chunks'/f"{c['chunk_id']}.json",encode(c))
                write(root/'receipts'/f"{r['chunk_id']}.json",encode(r))
        plan_bytes=(root/'plan.json').read_bytes();stored=json.loads(plan_bytes)
        require(stored==plan and plan_bytes==encode(plan),'stored plan differs')
        for sub in ('chunks','receipts'):
            require({x.stem for x in (root/sub).glob('*.json')}=={c['chunk_id'] for c in chunks},'file inventory')
        got=[];rec=[]
        for c,r in zip(chunks,receipts):
            cb=(root/'chunks'/f"{c['chunk_id']}.json").read_bytes();rb=(root/'receipts'/f"{c['chunk_id']}.json").read_bytes()
            require(cb==encode(c) and rb==encode(r),'stored payload bytes differ')
            got.append(json.loads(cb));rec.append(json.loads(rb))
        delivery=validate_delivery(p,digest,stored,got)
        status=validate_receipts(stored,got,rec)
        totals['cases']+=1;totals['chunks']+=delivery['delivered_chunks'];totals['rows']+=delivery['delivered_records'];totals['alerts']+=delivery['delivered_alerts']
        totals['receipts']+=status['transport_receipts']
        totals['multi_chunk_cases']+=len(chunks)>1
        totals['split_alerts']+=sum(len(x)>1 for x in plan['alert_chunks'].values())
        totals['max_chunks_per_case']=max(totals['max_chunks_per_case'],len(chunks))
        totals['max_chunk_rows']=max(totals['max_chunk_rows'],max(len(c['records']) for c in chunks))
        totals['max_chunk_bytes']=max(totals['max_chunk_bytes'],max(len(encode(c)) for c in chunks))
    require({p.name for p in out.iterdir() if p.is_dir()}==set(expected),'case directory inventory')
    require((totals['cases'],totals['rows'],totals['alerts'])==(60,47686,9011),'aggregate mismatch')
    result={**totals,'source_manifest_sha256':MANIFEST_SHA,'max_rows_budget':MAX_ROWS,'max_bytes_budget':MAX_BYTES,
            'exact_delivery_reconciliation':True,'transport_only':True,'analysis_reviewed_records':0,'analysis_reviewed_alerts':0,
            'analysis_status':'NOT_PERFORMED','qualified_heldout':0,'verification_pass':verify}
    if verify:write(out/'aggregate.json',encode(result))
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--verify',action='store_true')
    a=ap.parse_args();run(a.source,a.out,a.verify)
