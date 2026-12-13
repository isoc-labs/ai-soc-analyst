"""Bounded exact-version source inventory scan for existing private candidate groups."""
from pathlib import Path
import csv,hashlib,json,io,urllib.request,sys,collections
ROOT=Path(__file__).resolve().parent
URL='https://www.kaggle.com/api/v1/datasets/download/Microsoft/microsoft-security-incident-prediction/GUIDE_Test.csv?datasetVersionNumber=2'
TOTAL=1087963831
ETAG='879da214668cae6bd1b258f527d39813'
base=ROOT/'guide_v2_test_prefix_16MiB.csv.partial'
raw=base.read_bytes()
assert len(raw)==16*1024**2 and hashlib.sha256(raw).hexdigest()=='fa7692155fdc99766c81015dc1167180cd279b9486ccf184dbe3aae96c36e47d'
limit=int(sys.argv[1])*1024**2
assert len(raw)<limit<=TOTAL and limit-len(raw)<=64*1024**2
req=urllib.request.Request(URL,headers={'Range':f'bytes={len(raw)}-{limit-1}','Accept-Encoding':'identity'})
with urllib.request.urlopen(req,timeout=20) as r:
    assert r.status==206 and r.headers['Content-Range']==f'bytes {len(raw)}-{limit-1}/{TOTAL}'
    assert r.headers['ETag'].strip('"')==ETAG
    extra=r.read(limit-len(raw)+1)
assert len(extra)==limit-len(raw)
raw+=extra
out=ROOT/f'guide_v2_test_prefix_{sys.argv[1]}MiB.csv.partial'
with out.open('xb') as f:f.write(raw)
def scope_scan(data,pairs):
    lines=data[:data.rfind(b'\n')+1].decode('utf-8')
    rows=csv.reader(io.StringIO(lines),strict=True)
    h=next(rows); assert len(h)==46 and len(set(h))==46
    oi,ii,ai=(h.index(k) for k in ('OrgId','IncidentId','AlertId'))
    result={pair:set() for pair in pairs}; n=matched=0
    for row in rows:
        assert len(row)==len(h)
        n+=1; pair=(row[oi],row[ii])
        if pair in result:
            result[pair].add(row[ai]);matched+=1
    return result,n,matched
evals=[json.loads(p.read_text()) for p in sorted((ROOT/'guide_candidates_v1/evaluator').glob('*.json'))]
pairs={tuple(map(str,e['source_pair'])):set(map(str,e['source_alert_ids'])) for e in evals}
assert len(pairs)==len(evals)==60
prior,n0,m0=scope_scan(raw[:16*1024**2],pairs)
actual,n,m=scope_scan(raw,pairs)
assert all(pairs[p]<=prior[p]<=actual[p] for p in pairs)
assert sum(map(len,prior.values()))==675 and n0==63957 and m0==734
diff=[len(actual[p]-prior[p]) for p in pairs]
summary=dict(source_version=2,etag=ETAG,source_total_bytes=TOTAL,prefix_bytes=len(raw),prefix_sha256=hashlib.sha256(raw).hexdigest(),range_start=16*1024**2,range_end=len(raw)-1,range_sha256=hashlib.sha256(extra).hexdigest(),complete_rows=n,scoped_rows=m,candidate_groups=60,prior_16MiB_distinct_alerts=675,current_distinct_alerts=sum(map(len,actual.values())),additional_distinct_alerts=sum(diff),expanded_groups=sum(x>0 for x in diff),max_additional_alerts=max(diff),full_inventory_verified=False,qualified_heldout=0)
with (ROOT/f'guide_scope_{sys.argv[1]}MiB.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
print(json.dumps(summary))
