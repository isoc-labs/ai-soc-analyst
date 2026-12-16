"""Private exact-window lifecycle intake; not a DP collector or release gate.

The caller must independently establish authorization, source semantics and
inventory completeness. This validates the supplied package and computes
counts; referenced bytes alone do not establish that source assertions are true.
"""
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import hashlib
import json
import subprocess
from pathlib import Path
from periodic_rollup import require, utc

CADENCES = ('daily','weekly','monthly','quarterly','halfYear','annualRolling')
SITE = 'poc-apac.stellarcyber.cloud'

def strict_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate JSON key')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)

def keys(obj,expected):
    require(isinstance(obj,dict) and set(obj)==set(expected),'unexpected package fields')

def nonempty(x):
    return isinstance(x,str) and bool(x.strip()) and len(x)<=512 and not any(ord(c)<32 for c in x)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def load_intake(path,digest,tenant,evidence_root):
    require(nonempty(tenant) and tenant.casefold() not in ('all tenants','all','*'),'explicit tenant required')
    raw=path.read_bytes()
    require(sha(raw)==digest,'intake digest mismatch')
    p=strict_json(raw)
    keys(p,('version','site','kind','receipt','sources','opening','transitions','ending'))
    require(p['version']=='1.0' and p['site']==SITE and p['kind'] in ('DEMO','ACTUAL'),'unsupported source')
    r=p['receipt']
    require(r.get('tenant')==tenant and r.get('cadence') in CADENCES,'tenant or cadence mismatch')
    require(r.get('clockBasis')=='lifecycle_transition','lifecycle clock required')
    validator=Path(__file__).with_name('period_receipt.mjs').resolve().as_uri()
    js=f"import {{validatePeriodReceipt}} from {json.dumps(validator)};let s='';for await(const c of process.stdin)s+=c;console.log(JSON.stringify(validatePeriodReceipt(JSON.parse(s))))"
    out=subprocess.run(['node','--input-type=module','-e',js],input=json.dumps(r),text=True,capture_output=True,check=True)
    require(json.loads(out.stdout)['status']=='STRUCTURAL_PASS','period receipt not eligible')
    start,end=utc(r['start']),utc(r['end'])
    sources=p['sources'];require(isinstance(sources,list) and sources,'source manifest absent')
    root=evidence_root.resolve(strict=True);refs={}
    for s in sources:
        keys(s,('id','file','sha256'))
        ref=s['id'];name=s['file']
        require(nonempty(ref) and ref not in refs,'duplicate or invalid source ref')
        require(nonempty(name) and Path(name).name==name and name not in ('.','..'),'evidence basename only')
        f=root/name
        require(not f.is_symlink() and f.is_file() and f.resolve().parent==root,'invalid evidence path')
        require(sha(f.read_bytes())==s['sha256'],'evidence digest mismatch')
        refs[ref]=s['sha256']
    used=set()
    def evidence(ref):
        require(nonempty(ref) and ref in refs,'unknown evidence reference')
        used.add(ref)
    for k in ('boundaryEvidenceRef','clockEvidenceRef','queryReceiptRef'):
        evidence(r[k])
    def inventory(name,fields):
        inv=p[name];keys(inv,('receipt_ref','tenant','start','end','basis','expected_count','records'))
        basis={'opening':'STATE_IMMEDIATELY_BEFORE_START','transitions':'START_INCLUSIVE_END_EXCLUSIVE','ending':'STATE_IMMEDIATELY_BEFORE_END'}[name]
        require((inv['tenant'],inv['start'],inv['end'],inv['basis'])==(tenant,r['start'],r['end'],basis),'inventory scope mismatch')
        evidence(inv['receipt_ref'])
        rows=inv['records']
        require(isinstance(rows,list) and type(inv['expected_count']) is int and inv['expected_count']>=0 and len(rows)==inv['expected_count'],'inventory count mismatch')
        for row in rows:
            keys(row,fields)
            require(nonempty(row['case_id']) and row['tenant']==tenant,'foreign or invalid case identity')
            evidence(row['source_ref'])
        return rows
    opening=inventory('opening',('case_id','tenant','state','source_ref'))
    transitions=inventory('transitions',('event_id','case_id','tenant','at','operation','source_ref'))
    ending=inventory('ending',('case_id','tenant','source_ref'))
    state={}
    for row in opening:
        cid=row['case_id']
        require(cid not in state and row['state'] in ('OPEN','CLOSED'),'duplicate or invalid opening case')
        state[cid]=row['state']
    initial_open=sum(v=='OPEN' for v in state.values())
    seen=set();last=None;case_times=set();counts={'new_cases':0,'reopen_transitions':0,'close_transitions':0}
    for t in transitions:
        eid=t['event_id'];cid=t['case_id'];at=utc(t['at']);op=t['operation']
        require(nonempty(eid) and eid not in seen,'duplicate transition identity')
        require(start<=at<end and (last is None or at>=last),'out-of-window or unordered transition')
        require((cid,at) not in case_times,'ambiguous same-case transition timestamp')
        seen.add(eid);last=at;case_times.add((cid,at))
        if op=='CREATE':
            require(cid not in state,'case already existed')
            state[cid]='OPEN';counts['new_cases']+=1
        elif op=='REOPEN':
            require(state.get(cid)=='CLOSED','reopen without known closed state')
            state[cid]='OPEN';counts['reopen_transitions']+=1
        elif op=='CLOSE':
            require(state.get(cid)=='OPEN','close without known open state')
            state[cid]='CLOSED';counts['close_transitions']+=1
        else:raise ValueError('unsupported lifecycle operation')
    ids=[x['case_id'] for x in ending]
    require(len(ids)==len(set(ids)) and set(ids)=={c for c,v in state.items() if v=='OPEN'},'ending inventory mismatch')
    require(used==set(refs),'unreferenced evidence')
    # SLA not supplied by this narrow adapter; never turn absence into a zero denominator.
    counts.update(opening_open=initial_open,ending_open=len(ids))
    return {'kind':p['kind'],'coverage':'PARTIAL','review':'AUTHOR_ONLY','cadence':r['cadence'],
            'authorized_tenants':[tenant],'site':SITE,'start':r['start'],'end':r['end'],'timezone':r['timezone'],
            'source_digest':digest,'source_ref_count':len(refs),'window_basis':r.get('windowBasis','CALENDAR'),'metrics':{**counts,'sla':None},
            'intake_status':'STRUCTURAL_ONLY','case_inventory_verified':False}

# Narrow adapter for retained PoC daily, weekly and monthly UI queue receipts. The positional
# row format is the observed receipt layout, not a general Stellar Cyber API.
QUEUE_SEVERITIES = ('Critical','High','Medium','Low')
# Title cues only: controlled review routing, not incident classification.
QUEUE_REVIEW_FAMILIES = ('credential','endpoint','dns','exploit','transfer','unmapped')
def queue_review_family(title):
    import re
    lead=re.sub(r' and [0-9]+ others$', '', title.strip(), flags=re.I).casefold()
    cues={
        'credential': ('credential dump','credential dumping'),
        'endpoint': ('process anomaly','process creation','parent / child process','malware'),
        'dns': ('dns tunneling',),
        'exploit': ('exploit anomaly','exploited vulnerability'),
        'transfer': ('exfiltration over web service',),
    }
    matches=[k for k,phrases in cues.items() if any(x in lead for x in phrases)]
    return matches[0] if len(matches)==1 else 'unmapped'

def load_open_queue_snapshot(path,digest,tenant):
    require(nonempty(tenant) and tenant.casefold() not in ('all tenants','all','*'),'explicit tenant required')
    raw=path.read_bytes()
    require(sha(raw)==digest,'snapshot digest mismatch')
    p=strict_json(raw)
    keys(p,('scope','reported_total','unique_ids','overlap','conflicts','severity','blank_verdict','rows'))
    scope=p['scope']
    legacy=('tenant','start','end','queue','time_basis')
    require(isinstance(scope,dict) and set(scope) in (set(legacy),set(legacy)|{'cadence'}),'unexpected scope fields')
    cadence=scope.get('cadence','monthly')
    require(cadence in ('daily','weekly','monthly'),'unsupported queue snapshot cadence')
    require(scope['tenant']==tenant and scope['queue']=='All Open Cases','queue scope mismatch')
    require(scope['time_basis']=='UI filter, field and endpoint semantics unverified','unexpected time basis')
    start,end=(datetime.fromisoformat(scope[k]) for k in ('start','end'))
    zone=ZoneInfo('Asia/Seoul')
    require(all(t.tzinfo is not None and t.utcoffset()==t.astimezone(zone).utcoffset() and
                (t.hour,t.minute,t.second,t.microsecond)==(0,0,0,0)
                for t in (start,end)),'Seoul midnight filter required')
    if cadence=='monthly':
        require(start.day==end.day==1 and (end.year,end.month)==(start.year+(start.month==12),start.month%12+1),'one calendar month filter required')
    elif cadence=='daily':
        require(end.date()-start.date()==timedelta(days=1),'one local day filter required')
    else:
        require(start.weekday()==end.weekday()==0 and end.date()-start.date()==timedelta(days=7),'one Monday-based local week filter required')
    for k in ('reported_total','unique_ids','overlap','conflicts','blank_verdict'):
        require(type(p[k]) is int and p[k]>=0,'invalid receipt count')
    rows=p['rows']
    require(isinstance(rows,list) and len(rows)==p['reported_total']==p['unique_ids'] and p['conflicts']==0,
            'unreconciled queue inventory')
    require(p['blank_verdict']<=len(rows),'invalid receipt metadata')
    ids=set();counts=Counter();blank=0
    groups={k:Counter() for k in QUEUE_REVIEW_FAMILIES}
    for row in rows:
        require(isinstance(row,list) and len(row)==8 and all(isinstance(v,str) for v in row),'unsupported receipt row')
        require(row[1]==tenant and nonempty(row[2]) and row[2].isascii() and row[2].isdigit() and row[2] not in ids,
                'foreign or duplicate case identity')
        require(row[6] in QUEUE_SEVERITIES,'unsupported severity label')
        ids.add(row[2]);counts[row[6]]+=1
        blank+=not row[4].strip();groups[queue_review_family(row[3])][row[6]]+=1
    require(blank==p['blank_verdict'],'blank verdict count mismatch')
    require(isinstance(p['severity'],dict) and set(p['severity'])<=set(QUEUE_SEVERITIES) and
            all(type(v) is int and v>=0 for v in p['severity'].values()) and
            all(p['severity'].get(k,0)==counts[k] for k in QUEUE_SEVERITIES),'severity count mismatch')
    # No lifecycle, incident, SLA, verdict, as-of instant, or coverage metric
    # is admitted. The receipt does not independently prove source completeness.
    return {'kind':'POC_QUEUE_RECEIPT','coverage':'PARTIAL','review':'AUTHOR_ONLY','cadence':cadence,
            'authorized_tenants':[tenant],'site':SITE,'start':scope['start'],'end':scope['end'],'timezone':'Asia/Seoul',
            'source_digest':digest,'intake_status':'STRUCTURAL_ONLY','case_inventory_verified':False,
            'metrics':{'observed_open_queue':len(ids),'severity':{k:counts[k] for k in QUEUE_SEVERITIES},
                       'blank_verdict_count':blank,
                       'review_groups':{g:{k:groups[g][k] for k in QUEUE_SEVERITIES} for g in QUEUE_REVIEW_FAMILIES}}}

def attach_queue_recheck(retained,current):
    """Compare two independently loaded receipts; never replace historical facts.
    The caller must separately prove source/query authority and acquisition order.
    A count difference is a discrepancy, not a diagnosis or lifecycle transition.
    """
    import re
    for d in (retained,current):
        require(d.get('kind')=='POC_QUEUE_RECEIPT' and d.get('coverage')=='PARTIAL' and d.get('intake_status')=='STRUCTURAL_ONLY','queue receipts required')
        require(isinstance(d.get('source_digest'),str) and re.fullmatch(r'[a-f0-9]{64}',d['source_digest']),'receipt digest required')
        require('recheck' not in d,'nested rechecks not supported')
    fields=('authorized_tenants','site','cadence','start','end','timezone')
    require(all(retained[k]==current[k] for k in fields),'recheck scope mismatch')
    require(retained['source_digest']!=current['source_digest'],'distinct receipts required')
    a,b=(d['metrics']['observed_open_queue'] for d in (retained,current))
    require(all(type(n) is int and n>=0 for n in (a,b)),'invalid recheck count')
    # Matching counts alone are not identity, effect or historical population proof.
    return {**retained,'recheck':{'source_digest':current['source_digest'],'displayed_total':b,
        'status':'DISPLAY_COUNT_CHANGED' if a!=b else 'DISPLAY_COUNT_EQUAL_IDENTITY_UNVERIFIED'}}

# Author transcription of a retained Dashboard screenshot, not a lifecycle receipt.
# The raw screenshot digest is provenance supplied by the author; this adapter
# verifies the receipt bytes, not screenshot pixel semantics or completeness.
DASHBOARD_STAGES=('Initial Attempts','Persistent Foothold','Exploration','Propagation','Exfiltration & Impact')

def load_dashboard_snapshot(path,digest,tenant):
    require(nonempty(tenant) and tenant.casefold() not in ('all tenants','all','*'),'explicit tenant required')
    raw=path.read_bytes()
    require(sha(raw)==digest,'snapshot digest mismatch')
    p=strict_json(raw)
    keys(p,('version','site','scope','capture','metrics'))
    require(p['version']=='1.0' and p['site']==SITE,'unsupported dashboard receipt')
    s=p['scope']
    keys(s,('tenant','ui_date','time_type','timezone','visible_query','filter_application'))
    require(s['tenant']==tenant and s['time_type']=='daily' and s['timezone']=='Asia/Seoul','dashboard scope mismatch')
    from datetime import date
    day=date.fromisoformat(s['ui_date'])
    require(day.isoformat()==s['ui_date'],'invalid UI date')
    require(nonempty(s['visible_query']) and s['filter_application']=='UNVERIFIED','visible filter/application receipt required')
    c=p['capture']
    keys(c,('sha256','observed_at','verification'))
    import re
    require(isinstance(c['sha256'],str) and re.fullmatch(r'[a-f0-9]{64}',c['sha256']) and c['verification']=='AUTHOR_RETAINED_PNG_HASH','capture provenance required')
    at=datetime.fromisoformat(c['observed_at'])
    require(at.tzinfo is not None and at.utcoffset()==at.astimezone(ZoneInfo(s['timezone'])).utcoffset() and at.date()>=day,'capture clock mismatch')
    m=p['metrics']
    keys(m,('cases','alerts','users','assets','stages'))
    def counts(row,fields):
        keys(row,fields)
        require(all(type(v) is int and v>=0 for v in row.values()),'invalid displayed counts')
        require(all(v<=row['total'] for v in row.values()),'displayed subset exceeds total')
    counts(m['cases'],('total','critical','closed'))
    counts(m['alerts'],('total','critical'))
    for group in ('users','assets'):counts(m[group],('total','risky'))
    require(isinstance(m['stages'],list) and len(m['stages'])==len(DASHBOARD_STAGES),'stage inventory mismatch')
    for name,row in zip(DASHBOARD_STAGES,m['stages']):
        keys(row,('name','total','critical'))
        require(row['name']==name,'stage order or identity mismatch')
        counts({k:row[k] for k in ('total','critical')},('total','critical'))
    require(all(sum(row[k] for row in m['stages'])==m['alerts'][k] for k in ('total','critical')),'stage sums mismatch')
    return {'kind':'POC_DASHBOARD_RECEIPT','coverage':'PARTIAL','review':'AUTHOR_ONLY','cadence':'daily',
            'authorized_tenants':[tenant],'site':SITE,'ui_date':s['ui_date'],'timezone':s['timezone'],
            'visible_query':s['visible_query'],'filter_application':'UNVERIFIED',
            'capture':c,'source_digest':digest,'intake_status':'STRUCTURAL_ONLY',
            'case_inventory_verified':False,'metrics':m}
