"""Bounded GUIDE v2 prefix audit and private quarantine-candidate builder.
Not a ground-truth benchmark. No original incident data in public Git.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path

PREFIX_SHA = 'ca255f6d9f4800bf6dc9f01368083adf0af11db1eae1f381f2288e66c9f6d396'
RANK_SHA = 'e4ea9308f45821128a3cd446ab19e6559edfc50709e72034ce957b6f0e2e65d6'
REVISION = 'kaggle-v2-prefix-0-4194303'
COLUMNS = ('Timestamp','DetectorId','AlertTitle','Category','MitreTechniques','EntityType','EvidenceRole')
OBS_FIELDS = {'initial_alert','coverage','source_metadata'}
LABEL_FIELDS = {'IncidentGrade','QueueRank','ActionGrouped','ActionGranular','LastVerdict','SuspicionLevel'}
LIMIT = 'Only first 4 MiB of CSV, trailing partial row discarded; incident alert inventory may be incomplete; no original raw event or authorization evidence; source timestamps perturbed; selected identity/action/label fields removed.'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, size, digest):
    data = path.read_bytes()
    if len(data) != size or sha(data) != digest:
        raise ValueError('Source byte/hash mismatch: '+path.name)
    return data


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode('utf-8')


def read_sources(prefix, rankings):
    data = checked(prefix,4194304,PREFIX_SHA)
    rank_bytes = checked(rankings,136325,RANK_SHA)
    reader=csv.DictReader(io.StringIO(data[:data.rfind(b'\n')+1].decode('utf-8-sig')))
    rows=list(reader)
    if len(reader.fieldnames)!=46 or not set(COLUMNS)|{'Id','OrgId','IncidentId','AlertId','IncidentGrade'} <= set(reader.fieldnames):
        raise ValueError('Unexpected incident schema')
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError('Incomplete CSV row')
    ranks={(x['OrgId'],x['IncidentId']):int(x['QueueRank']) for x in csv.DictReader(io.StringIO(rank_bytes.decode('utf-8-sig')))}
    groups=collections.defaultdict(list)
    for row in rows:
        groups[(row['OrgId'],row['IncidentId'])].append(row)
    return rows,groups,ranks


def summary(rows,groups,ranks):
    joined=set(groups)&set(ranks)
    return {'source_revision':REVISION,'source_prefix_sha256':PREFIX_SHA,'source_prefix_bytes':4194304,
            'file_total_bytes':1087963831,'complete_rows':len(rows),'organizations':len({k[0] for k in groups}),
            'incident_pairs':len(groups),'incident_ids_without_org':len({k[1] for k in groups}),
            'alert_triples':len({(r['OrgId'],r['IncidentId'],r['AlertId']) for r in rows}),
            'distinct_id_values':len({r['Id'] for r in rows}),
            'id_constant_within_incident_pairs':sum(len({r['Id'] for r in g})==1 for g in groups.values()),
            'distinct_full_rows':len({tuple(r.values()) for r in rows}),
            'pairs_with_multiple_alerts':sum(len({r['AlertId'] for r in g})>1 for g in groups.values()),
            'pairs_with_multiple_rows':sum(len(g)>1 for g in groups.values()),
            'pairs_with_conflicting_grade':sum(len({r['IncidentGrade'] for r in g})>1 for g in groups.values()),
            'row_grades':dict(collections.Counter(r['IncidentGrade'] for r in rows)),
            'rank_join_pairs':len(joined),
            'rank_join_grades':dict(collections.Counter(groups[k][0]['IncidentGrade'] for k in joined)),
            'rank1_join_grades':dict(collections.Counter(groups[k][0]['IncidentGrade'] for k in joined if ranks[k]==1)),
            'category_grade_counts':{c:dict(collections.Counter(r['IncidentGrade'] for r in rows if r['Category']==c)) for c in ('Exfiltration','CommandAndControl','InitialAccess','Execution')},
            'limitations':LIMIT}


def selected_pairs(groups):
    # Deterministic label-independent selection: 30 multi-alert, 30 single-alert;
    # distinct organizations across both groups. No gold/rank in selection.
    selected=[];used=set()
    keys=sorted(groups,key=lambda k:sha(('guide-prefix-review-v1|'+k[0]+'|'+k[1]).encode()))
    for multi in (True,False):
        count=0
        for k in keys:
            if k[0] in used or (len({r['AlertId'] for r in groups[k]})>1)!=multi:
                continue
            selected.append(k);used.add(k[0]);count+=1
            if count==30:break
        if count!=30:raise ValueError('Insufficient distinct-organization candidates')
    return selected


def make_payload(case_id,group):
    alert_ids={a:f'AL{i:03d}' for i,a in enumerate(sorted({r['AlertId'] for r in group}),1)}
    records=[]
    for i,r in enumerate(group,1):
        records.append({'record_alias':f'R{i:04d}','alert_alias':alert_ids[r['AlertId']],
                        'source_assertions':{c:r[c] for c in COLUMNS}})
    return {'initial_alert':{'case_id':case_id,'records':records},
            'coverage':{'scope_status':'PARTIAL','observed_alert_count':len(alert_ids),
                        'expected_total_alert_count':None,'original_events_verified':0,'limitations':LIMIT},
            'source_metadata':{'dataset':'GUIDE v2','data_kind':'PUBLIC_DERIVED',
                               'purpose':'DEVELOPMENT_QUARANTINE','timestamp_provenance':'publisher perturbed'}}


def validate_payload(payload,case_id):
    if set(payload)!=OBS_FIELDS:raise ValueError('Unexpected observable field')
    a=payload['initial_alert'];cov=payload['coverage']
    if set(a)!={'case_id','records'} or a['case_id']!=case_id:raise ValueError('Case identity mismatch')
    if set(cov)!={'scope_status','observed_alert_count','expected_total_alert_count','original_events_verified','limitations'} or cov['scope_status']!='PARTIAL' or cov['expected_total_alert_count'] is not None or cov['original_events_verified']!=0:raise ValueError('Invalid partial coverage')
    if set(payload['source_metadata'])!={'dataset','data_kind','purpose','timestamp_provenance'} or payload['source_metadata']['purpose']!='DEVELOPMENT_QUARANTINE':raise ValueError('Invalid source metadata')
    for r in a['records']:
        if set(r)!={'record_alias','alert_alias','source_assertions'} or set(r['source_assertions'])!=set(COLUMNS):raise ValueError('Unexpected nested observable field')
        if not all(isinstance(v,str) for v in r['source_assertions'].values()):raise ValueError('Non-scalar source value')
    if len({r['record_alias'] for r in a['records']})!=len(a['records']) or len({r['alert_alias'] for r in a['records']})!=cov['observed_alert_count']:raise ValueError('Record or alert count mismatch')
    # Detect explicit label strings; no claim that legitimate detector/category fields
    # cannot statistically predict a label. Candidates are never blind gold.
    blob=encoded(payload).decode()
    if any(x in blob for x in ('IncidentGrade','QueueRank','TruePositive','FalsePositive','BenignPositive','LastVerdict','SuspicionLevel','ActionGrouped','ActionGranular')):
        raise ValueError('Explicit evaluator label present')


def build(prefix,rankings,out):
    rows,groups,ranks=read_sources(prefix,rankings)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for sub in ('observable','evaluator'):(out/sub).mkdir(mode=0o700)
    entries=[];private_orgs=set()
    for i,k in enumerate(selected_pairs(groups),1):
        cid=f'GUIDE-Q-{i:03d}';group=groups[k]
        payload=make_payload(cid,group);validate_payload(payload,cid)
        gold={'case_id':cid,'source_pair':list(k),'author_incident_grades':sorted({r['IncidentGrade'] for r in group}),
              'publisher_selected_queue_rank':ranks.get(k),'source_alert_ids':sorted({r['AlertId'] for r in group}),
              'human_adjudication':None,'admission':'PENDING','scope_status':'PARTIAL'}
        ob,ev=encoded(payload),encoded(gold)
        for folder,data in [('observable',ob),('evaluator',ev)]:
            p=out/folder/(cid+'.json')
            p.write_bytes(data);p.chmod(0o600)
        private_orgs.add(k[0])
        entries.append({'id':cid,'source_id':'GUIDE-v2-prefix','source_family':'Microsoft-GUIDE',
                        'source_revision':REVISION,'scenario_group':'org-'+sha(k[0].encode()),
                        'leakage_group':'pending-org-'+sha(k[0].encode()),'split':'quarantine',
                        'data_kind':'PUBLIC_DERIVED','adjudication':'UNREVIEWED','admission':'PENDING','group_status':'UNKNOWN',
                        'observable_fields':sorted(OBS_FIELDS),'observable_sha256':sha(ob),'evaluator_sha256':sha(ev)})
    manifest={'version':'0.1','entries':entries}
    p=out/'manifest.json';p.write_bytes(encoded(manifest));p.chmod(0o600)
    report=summary(rows,groups,ranks)
    report['candidate_build']={'count':len(entries),'distinct_organizations':len(private_orgs),'multi_alert':30,'single_alert':30,
                               'all_quarantine':True,'qualified_heldout':0,'reviewed_human':0,
                               'selection':'deterministic distinct-organization hash order, no labels/ranks; partial source only'}
    return report


def verify(out,prefix,rankings):
    _,groups,ranks=read_sources(prefix,rankings)
    pairs=selected_pairs(groups)
    m=json.loads((out/'manifest.json').read_bytes())
    if len(m['entries'])!=60 or len(pairs)!=60:raise ValueError('Candidate count')
    if len(list((out/'observable').glob('*.json')))!=60 or len(list((out/'evaluator').glob('*.json')))!=60:raise ValueError('Payload file count')
    for i,(e,k) in enumerate(zip(m['entries'],pairs),1):
        cid=f'GUIDE-Q-{i:03d}'
        if e['id']!=cid or e['split']!='quarantine' or e['admission']!='PENDING' or e['adjudication']!='UNREVIEWED' or e['group_status']!='UNKNOWN':raise ValueError('Unqualified admission')
        ob=(out/'observable'/(cid+'.json')).read_bytes()
        ev=(out/'evaluator'/(cid+'.json')).read_bytes()
        if sha(ob)!=e['observable_sha256'] or sha(ev)!=e['evaluator_sha256'] or ob==ev:raise ValueError('Payload hash mismatch')
        payload=json.loads(ob);validate_payload(payload,cid)
        if payload!=make_payload(cid,groups[k]):raise ValueError('Observable source mismatch')
        gold=json.loads(ev)
        if gold['case_id']!=cid or gold['source_pair']!=list(k) or gold['author_incident_grades']!=sorted({r['IncidentGrade'] for r in groups[k]}) or gold['publisher_selected_queue_rank']!=ranks.get(k) or gold['human_adjudication'] is not None:raise ValueError('Evaluator source mismatch')
    return {'verified_pairs':60,'distinct_organizations':len({k[0] for k in pairs}),'qualified_heldout':0}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('prefix',type=Path);p.add_argument('rankings',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    result=build(args.prefix,args.rankings,args.output)
    result['verification']=verify(args.output,args.prefix,args.rankings)
    print(json.dumps(result,indent=2,sort_keys=True))
