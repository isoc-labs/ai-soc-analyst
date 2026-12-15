"""Prepare source-only candidate references; do not inspect evaluator data."""
import argparse, collections as C, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

SYSMON='Microsoft-Windows-Sysmon/Operational'
# Broad evidence collection categories fixed independently of ground-truth flags.
CATEGORIES={
    'identity': {('Security',i) for i in ('4624','4625','4648','4672','4720','4726','4728','4732','4738','4740','4756')},
    'process': {(SYSMON,'1'),('Security','4688')},
    'service_task': {('System','7045'),('Security','4697'),('Security','4698'),('Security','4702')},
}
def stamp(value):
    if not isinstance(value,str):raise ValueError('Timestamp type')
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.utcoffset() is None:raise ValueError('Naive timestamp')
    return t.astimezone(timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def select(path):
    with path.open(encoding='utf-8') as f:x=json.load(f)
    rows=x['logs']; refs=[]; groups={k:[] for k in CATEGORIES}
    for i,r in enumerate(rows,1):
        ts=stamp(r['TimeCreated']); c=r['Channel']; eid=str(r['EventID'])
        refs.append(ts)
        for name,keys in CATEGORIES.items():
            if (c,eid) in keys:groups[name].append({'row':i,'time':ts,'channel':c,'event_id':eid})
    return {'source_sha256':sha(path),'seed':x['seed'],'row_count':len(rows),
            'categories':groups,'timestamp_counts':dict(C.Counter(refs))}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    v=select(a.source)
    with a.output.open('x',encoding='utf-8') as f:json.dump(v,f,sort_keys=True,separators=(',',':'));f.write('\n')
    print(json.dumps({'sha256':sha(a.output),'rows':v['row_count'],'unique_timestamps':len(v['timestamp_counts']),'categories':{k:len(x) for k,x in v['categories'].items()}}))
