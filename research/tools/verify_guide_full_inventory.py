"""Independent partitioned stream reconciliation of private GUIDE export.

Use small file groups to stay within synchronous remote command limits.
Only aggregate results leave the private directory.
"""
import argparse
import csv
import json
from pathlib import Path
from resume_guide_inventory import TOTAL, load_pairs, validate_state, atomic_json, pack_sets, unpack_sets

def context(root):
    work=root/'guide_inventory_resume_v2'
    state=json.loads((work/'state.private.json').read_text())
    aggregate=json.loads((work/'aggregate.json').read_text())
    pairs=load_pairs(root)
    expected, baseline=validate_state(state,pairs)
    if state['offset']!=TOTAL or state['carry'] or not aggregate['full_export_inventory_verified']:
        raise ValueError('not full source')
    paths=[root/'guide_v2_test_prefix_64MiB.csv.partial']+[work/f"{r['start']}-{r['end']}.bin" for r in state['ranges']]
    return work,state,aggregate,pairs,expected,baseline,paths

def tail(path):
    # At most one unfinished physical line; reject unexpectedly long rows.
    with path.open('rb') as f:
        n=f.seek(0,2)
        f.seek(max(0,n-1024**2));data=f.read()
    i=data.rfind(b'\n')
    if i<0 and n>len(data):
        raise ValueError('no row boundary in tail')
    return data[i+1:]

def physical_lines(paths,carry,final):
    for path in paths:
        with path.open('rb') as f:
            for raw in f:
                raw=carry+raw
                if raw.endswith(b'\n'):
                    yield raw.decode('utf-8')
                    carry=b''
                else:
                    carry=raw
    if final and carry:
        yield carry.decode('utf-8')

def segment(root,start,end):
    work,state,aggregate,pairs,expected,baseline,paths=context(root)
    if not 0<=start<end<=len(paths) or end-start>4:
        raise ValueError('invalid bounded partition')
    carry=tail(paths[start-1]) if start else b''
    reader=csv.reader(physical_lines(paths[start:end],carry,end==len(paths)),strict=True)
    header=state['header']
    if start==0 and next(reader)!=header:
        raise ValueError('header differs')
    oi,ii,ai=(header.index(k) for k in ('OrgId','IncidentId','AlertId'))
    sets={k:set() for k in pairs};n=matched=0
    for row in reader:
        if len(row)!=len(header):
            raise ValueError('invalid row width')
        n+=1;pair=(row[oi],row[ii])
        if pair in sets:
            sets[pair].add(row[ai]);matched+=1
    result={'start':start,'end':end,'rows':n,'matched':matched,'sets':pack_sets(sets)}
    atomic_json(work/f'verify_{start}_{end}.private.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='sets'}),flush=True)

def merge(root):
    work,state,aggregate,pairs,expected,baseline,paths=context(root)
    parts=sorted((json.loads(p.read_text()) for p in work.glob('verify_*_*.private.json')),key=lambda x:x['start'])
    sets={k:set() for k in pairs};n=matched=offset=0
    for p in parts:
        if p['start']!=offset or not offset<p['end']<=len(paths):
            raise ValueError('invalid verification partition coverage')
        offset=p['end'];n+=p['rows'];matched+=p['matched']
        local=unpack_sets(p['sets'])
        if set(local)!=set(sets):
            raise ValueError('partition candidate set differs')
        for k,v in local.items():sets[k].update(v)
    if offset!=len(paths) or (n,matched,sets)!=(state['rows'],state['matched'],expected):
        raise ValueError('partition and resumable scans differ')
    if not all(pairs[k]<=baseline[k]<=sets[k] for k in pairs):
        raise ValueError('prior alert sets missing')
    size=sorted(map(len,sets.values()))
    delta=[len(sets[k]-pairs[k]) for k in pairs]
    result={'partitioned_stream_reconciliation':'PASS','partitions':len(parts),'total_rows':n,'scoped_rows':matched,'candidate_groups':len(sets),'distinct_scoped_alert_ids':sum(size),'prior_4MiB_distinct_alert_ids':sum(map(len,pairs.values())),'additional_vs_4MiB':sum(delta),'expanded_groups_vs_4MiB':sum(x>0 for x in delta),'max_additional_vs_4MiB':max(delta),'min_alerts_per_group':min(size),'max_alerts_per_group':max(size),'one_alert_groups':size.count(1),'multi_alert_groups':sum(x>1 for x in size),'groups_over_100_alerts':sum(x>100 for x in size),'groups_over_1000_alerts':sum(x>1000 for x in size),'full_source_sha256':aggregate['full_source_sha256'],'scope':'published v2 GUIDE_Test.csv only','qualified_heldout':0}
    atomic_json(work/'reconciliation.json',result)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--segment',type=int,nargs=2);p.add_argument('--merge',action='store_true');a=p.parse_args()
    if a.merge==bool(a.segment):p.error('choose segment or merge')
    if a.merge:merge(a.root)
    else:segment(a.root,*a.segment)
