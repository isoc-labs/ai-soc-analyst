"""Full-export projection for the existing GUIDE quarantine group identities.

Private runtime only. No raw source or derived payload is published.
Keep prior v1 artifacts unchanged; retain case/alert aliases, not gold labels, in observables.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
from build_guide_candidates import COLUMNS, OBS_FIELDS, encoded, sha
from resume_guide_inventory import atomic_json, PREFIX_SHA, load_pairs, unpack_sets
from verify_guide_full_inventory import context, physical_lines, tail

REVISION='kaggle-v2-full-test'
SOURCE_SHA='fdfd7523efd6e3c26bd0290ba6acbcb237196cf923dd56a28e96802035db35a3'
LIMIT='Complete inventory within the published GUIDE_Test.csv v2 export only. Real incident alert total unknown. Source assertions are anonymized publisher-derived fields, not independently verified original events; timestamps perturbed. No authorization, executed response or confirmed effect established.'
FORBIDDEN=('IncidentGrade','QueueRank','TruePositive','FalsePositive','BenignPositive','LastVerdict','SuspicionLevel','ActionGrouped','ActionGranular')

def private_write(path,data):
    with path.open('xb') as f:f.write(data)
    path.chmod(0o600)

def extract(root,start,end):
    work,state,aggregate,pairs,expected,baseline,paths=context(root)
    if not 0<=start<end<=len(paths) or end-start>4:
        raise ValueError('invalid bounded partition')
    if aggregate['full_source_sha256']!=SOURCE_SHA:raise ValueError('source digest mismatch')
    hashes=[PREFIX_SHA]+[r['sha256'] for r in state['ranges']]
    sizes=[64*1024**2]+[r['end']-r['start']+1 for r in state['ranges']]
    for i in range(start,end):
        h=hashlib.sha256();n=0
        with paths[i].open('rb') as f:
            while block:=f.read(1024**2):h.update(block);n+=len(block)
        if n!=sizes[i] or h.hexdigest()!=hashes[i]:raise ValueError('stored source segment changed')
    carry=tail(paths[start-1]) if start else b''
    reader=csv.reader(physical_lines(paths[start:end],carry,end==len(paths)),strict=True)
    header=state['header']
    if start==0 and next(reader)!=header:raise ValueError('header mismatch')
    oi,ii,ai,gi=[header.index(x) for x in ('OrgId','IncidentId','AlertId','IncidentGrade')]
    ci=[header.index(x) for x in COLUMNS]
    rows=[];n=0
    for row in reader:
        if len(row)!=len(header):raise ValueError('row width')
        n+=1
        pair=(row[oi],row[ii])
        if pair in pairs:
            if not row[ai]:raise ValueError('blank alert')
            rows.append([list(pair),row[ai],row[gi],[row[i] for i in ci]])
    prior=json.loads((work/f'verify_{start}_{end}.private.json').read_text())
    found={k:set() for k in pairs}
    for pair,aid,grade,values in rows:found[tuple(pair)].add(aid)
    if n!=prior['rows'] or len(rows)!=prior['matched'] or found!=unpack_sets(prior['sets']):
        raise ValueError('partition reconciliation differs')
    folder=work/'projection_parts';folder.mkdir(mode=0o700,exist_ok=True)
    path=folder/f'{start}_{end}.private.json'
    data={'start':start,'end':end,'rows':n,'records':rows,'source_hashes':hashes[start:end]}
    private_write(path,encoded(data))
    print(json.dumps({'start':start,'end':end,'rows':n,'scoped_rows':len(rows),'sha256':sha(path.read_bytes())}))

def validate_payload(p,cid):
    if set(p)!=OBS_FIELDS:raise ValueError('observable fields')
    a,c,m=(p[x] for x in ('initial_alert','coverage','source_metadata'))
    if set(a)!={'case_id','records'} or a['case_id']!=cid:raise ValueError('case identity')
    if set(c)!={'scope_status','export_inventory_status','export_alert_count','export_row_count','observed_alert_count','expected_total_alert_count','original_events_verified','limitations'}:raise ValueError('coverage fields')
    if (c['scope_status'],c['export_inventory_status'],c['expected_total_alert_count'],c['original_events_verified'],c['limitations'])!=('PARTIAL','COMPLETE_PUBLISHED_EXPORT',None,0,LIMIT):raise ValueError('false real coverage')
    if m!={'dataset':'GUIDE v2','data_kind':'PUBLIC_DERIVED','purpose':'DEVELOPMENT_QUARANTINE','timestamp_provenance':'publisher perturbed','source_revision':REVISION,'source_sha256':SOURCE_SHA}:raise ValueError('source metadata')
    ids=set();alerts=set()
    for r in a['records']:
        if set(r)!={'record_alias','alert_alias','source_assertions'} or set(r['source_assertions'])!=set(COLUMNS):raise ValueError('record fields')
        if not all(isinstance(v,str) for v in r['source_assertions'].values()):raise ValueError('source scalar')
        if r['record_alias'] in ids:raise ValueError('duplicate record alias')
        ids.add(r['record_alias']);alerts.add(r['alert_alias'])
    if len(ids)!=c['export_row_count'] or len(alerts)!=c['export_alert_count'] or len(alerts)!=c['observed_alert_count']:raise ValueError('count mismatch')
    raw=encoded(p).decode()
    if any(x in raw for x in FORBIDDEN):raise ValueError('explicit evaluator token')

def project(cid,rows,old):
    aids={r[0] for r in rows}
    prior=sorted(old['source_alert_ids'])
    if not set(prior)<=aids:raise ValueError('prior alerts lost')
    aliases={a:f'AL{i:03d}' for i,a in enumerate(prior+sorted(aids-set(prior)),1)}
    records=[{'record_alias':f'R{i:04d}','alert_alias':aliases[aid],'source_assertions':dict(zip(COLUMNS,values))}
             for i,(aid,grade,values) in enumerate(rows,1)]
    p={'initial_alert':{'case_id':cid,'records':records},'coverage':{'scope_status':'PARTIAL','export_inventory_status':'COMPLETE_PUBLISHED_EXPORT','export_alert_count':len(aids),'export_row_count':len(records),'observed_alert_count':len(aids),'expected_total_alert_count':None,'original_events_verified':0,'limitations':LIMIT},'source_metadata':{'dataset':'GUIDE v2','data_kind':'PUBLIC_DERIVED','purpose':'DEVELOPMENT_QUARANTINE','timestamp_provenance':'publisher perturbed','source_revision':REVISION,'source_sha256':SOURCE_SHA}}
    validate_payload(p,cid)
    e={'case_id':cid,'source_pair':old['source_pair'],'author_incident_grades':sorted({r[1] for r in rows}),'publisher_selected_queue_rank':old['publisher_selected_queue_rank'],'source_alert_ids':sorted(aids),'alert_alias_map':aliases,'human_adjudication':None,'admission':'PENDING','scope_status':'PARTIAL','export_inventory_status':'COMPLETE_PUBLISHED_EXPORT','source_revision':REVISION,'source_sha256':SOURCE_SHA,'prior_evaluator_sha256':sha(encoded(old))}
    return p,e

def load_projection(root):
    work,state,aggregate,pairs,expected,baseline,paths=context(root)
    files=sorted((work/'projection_parts').glob('*.private.json'),key=lambda p:int(p.name.split('_')[0]))
    groups={k:[] for k in pairs};n=offset=0
    hashes=[PREFIX_SHA]+[r['sha256'] for r in state['ranges']]
    for path in files:
        part=json.loads(path.read_text())
        if part['start']!=offset or not offset<part['end']<=len(paths) or part['source_hashes']!=hashes[offset:part['end']]:raise ValueError('projection partition scope')
        ref=json.loads((work/f"verify_{offset}_{part['end']}.private.json").read_text())
        if part['rows']!=ref['rows'] or len(part['records'])!=ref['matched']:raise ValueError('projection partition counts')
        offset=part['end'];n+=part['rows']
        for k,aid,grade,values in part['records']:
            if len(values)!=len(COLUMNS):raise ValueError('projection value width')
            groups[tuple(k)].append((aid,grade,values))
    if offset!=len(paths) or n!=state['rows'] or sum(map(len,groups.values()))!=state['matched'] or any({r[0] for r in g}!=expected[k] for k,g in groups.items()):raise ValueError('full source scope mismatch')
    return groups

def build(root,verify_only=False):
    groups=load_projection(root)
    oldroot=root/'guide_candidates_v1'
    manifest=json.loads((oldroot/'manifest.json').read_text())
    out=root/'guide_candidates_v2'
    if not verify_only:
        out.mkdir(mode=0o700,exist_ok=False)
        for sub in ('observable','evaluator'):(out/sub).mkdir(mode=0o700)
    entries=[];counts=collections.Counter();seen=set()
    for item in manifest['entries']:
        cid=item['id']
        oldob=(oldroot/'observable'/f'{cid}.json').read_bytes()
        oldev=(oldroot/'evaluator'/f'{cid}.json').read_bytes()
        if sha(oldob)!=item['observable_sha256'] or sha(oldev)!=item['evaluator_sha256']:raise ValueError('historical artifact changed')
        old=json.loads(oldev);k=tuple(old['source_pair'])
        if k in seen or cid!=old['case_id']:raise ValueError('candidate identity mismatch')
        seen.add(k);rows=groups[k]
        p,e=project(cid,rows,old)
        # Preserve every original alert alias, and verify prefix projected rows remain identical.
        prev=json.loads(oldob)['initial_alert']['records']
        if prev!=p['initial_alert']['records'][:len(prev)]:raise ValueError('historical projection not preserved')
        ob,ev=encoded(p),encoded(e)
        if ob==ev:raise ValueError('same payload')
        entry={**item,'source_id':'GUIDE-v2-full-test','source_revision':REVISION,'observable_sha256':sha(ob),'evaluator_sha256':sha(ev)}
        if (entry['split'],entry['admission'],entry['adjudication'],entry['group_status'])!=('quarantine','PENDING','UNREVIEWED','UNKNOWN'):raise ValueError('unsafe promotion')
        entries.append(entry)
        for sub,data in [('observable',ob),('evaluator',ev)]:
            path=out/sub/f'{cid}.json'
            if verify_only:
                if path.read_bytes()!=data or path.stat().st_mode&0o777!=0o600:raise ValueError('payload readback mismatch')
            else:private_write(path,data)
        counts['records']+=len(rows);counts['alerts']+=p['coverage']['export_alert_count']
        counts['prefix_records_preserved']+=len(prev);counts['groups_with_multiple_source_grades']+=len(e['author_incident_grades'])>1
        counts['groups_with_grade_set_change']+=e['author_incident_grades']!=old['author_incident_grades']
        counts['max_payload_bytes']=max(counts['max_payload_bytes'],len(ob))
        counts['max_records']=max(counts['max_records'],len(rows))
    if len(seen)!=60 or set(seen)!=set(groups) or counts['records']!=47686 or counts['alerts']!=9011:raise ValueError('aggregate mismatch')
    data=encoded({'version':'0.1','entries':entries})
    if verify_only:
        if (out/'manifest.json').read_bytes()!=data:raise ValueError('manifest mismatch')
    else:private_write(out/'manifest.json',data)
    if any(len(list((out/sub).glob('*.json')))!=60 for sub in ('observable','evaluator')):raise ValueError('unexpected payload count')
    result={'candidate_groups':60,'observable_files':60,'evaluator_files':60,'historical_payload_pairs_verified':60,'private_manifest_sha256':sha(data),'export_alert_ids':counts['alerts'],'export_rows':counts['records'],'historical_records_preserved':counts['prefix_records_preserved'],'groups_with_multiple_source_grades':counts['groups_with_multiple_source_grades'],'groups_with_grade_set_change':counts['groups_with_grade_set_change'],'max_observable_bytes':counts['max_payload_bytes'],'max_observable_records':counts['max_records'],'source_sha256':SOURCE_SHA,'all_quarantine':True,'qualified_heldout':0,'original_events_verified':0,'exact_readback':verify_only}
    if verify_only:atomic_json(out/'aggregate.json',result)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--segment',type=int,nargs=2);mode.add_argument('--build',action='store_true');mode.add_argument('--verify',action='store_true')
    args=ap.parse_args()
    if args.segment:extract(args.root,*args.segment)
    else:build(args.root,args.verify)
