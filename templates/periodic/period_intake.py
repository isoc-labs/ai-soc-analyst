"""Private exact-window lifecycle intake; not a DP collector or release gate.

The caller must independently establish authorization, source semantics and
inventory completeness. This validates the supplied package and computes
counts; referenced bytes alone do not establish that source assertions are true.
"""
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
