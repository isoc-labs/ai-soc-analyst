"""Audit pinned ECS telemetry, without accessing answer keys or attack scripts.

Raw line hashes measure byte-identical released JSON records, not unique
underlying events. This script does not score attacks or assign verdicts.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip, hashlib, json
from pathlib import Path
import re

REVISION = "4e28554302b733f94b8e4a41dd6142c73ea3c53f"
EXPECTED = {
    'case-01-recon':('7c22f1a9ec89180c357824ee05111a05a3d403c6687608d95fc9d8c7317f112b','9bfb3ccec074a3fc421724dd3428a33aad9596cd8028e0e760f792d4d5212b3c'),
    'case-02-collection-exfil':('8c96d2de5f9ad3f1013fca74799cd46b78a19ce9f97e763f5e8071d313f555f0','a8bdb54012de9f6c9fece5a58610194e7438f39512c7d9ff67b2acbe0ebb0590'),
    'case-03-web-exploit-revshell':('ffe066a272d88653ad21b5591e18e0471959942a22a2d6e4a855aba5972ec296','9e6c84062e4de4d9b4b9c70faea483ca9705aade7ad66bdaff7e08d8b042390e'),
    'case-04-privesc':('ddcbc739a311b34f9e3a4e7d7b12ce3480fb88eadbcb1c1ac1b59fb7b34eb6a7','bcc8c13a6c843c5d48bb5bd7bfdda4e62bb18f247d1a2e081883bf99c2cb7d23'),
    'case-05-lateral-movement':('eeae083b27442fa3563d20d556ff1221d426b93a0e7f5d2f66911871d3229ff4','cffbd12666f742cb8812e57003858044c7dd12a2f80e46be90e0cac3e0a47677'),
}
# Exact nanosecond timestamp comparison; no float conversion or local timezone.
def stamp(s):
    m=re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?Z', s)
    if not m: raise ValueError('Unsupported UTC timestamp')
    t=datetime.fromisoformat(m[1]).replace(tzinfo=timezone.utc)
    delta=t-datetime(1970,1,1,tzinfo=timezone.utc)
    return (delta.days*86400+delta.seconds)*10**9+int((m[2] or '').ljust(9,'0'))

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def require(ok,message):
    if not ok:raise ValueError(message)

def nested(d,*keys):
    for k in keys:
        if not isinstance(d,dict):return None
        d=d.get(k)
    return d

def audit(root,selected=None):
    cases={}
    sets={}
    all_streams=Counter()
    for case,(mh,dh) in EXPECTED.items():
        if selected is not None and case!=selected:continue
        p=root/'dataset'/case
        manifest=p/'manifest.json'; data=p/'security.ndjson.gz'
        require(digest(manifest)==mh and digest(data)==dh,'Pinned hash mismatch: '+case)
        m=json.loads(manifest.read_bytes())
        require(m['case']==case,'Manifest scope mismatch')
        start,end=map(stamp,m['window_utc'])
        require(start<end,'Invalid manifest window')
        c=Counter();fields=Counter();dupes=set();event_ids=Counter();n=0;out=0;missing_time=0;unsupported_time=Counter()
        for line in gzip.open(data,'rb'):
            d=json.loads(line);require(isinstance(d,dict),'Non-object event')
            n+=1;stream=nested(d,'data_stream','dataset') or '?';c[stream]+=1
            t=d.get('@timestamp')
            if t is None:missing_time+=1
            else:
                try:out+=int(not start<=stamp(t)<end)
                except (ValueError,TypeError):unsupported_time[stream]+=1
            if nested(d,'host','name') is not None:fields['host_name']+=1
            if nested(d,'process','entity_id') is not None:fields['process_entity_id']+=1
            if nested(d,'process','parent','entity_id') is not None:fields['parent_process_entity_id']+=1
            if nested(d,'source','ip') is not None and nested(d,'destination','ip') is not None:fields['network_pair']+=1
            if nested(d,'file','path') is not None:fields['file_path']+=1
            if nested(d,'event','id') is not None:
                fields['event_id']+=1
                event_ids[str(nested(d,'event','id'))]+=1
            # Hash exact line bytes; do not export content or identifiers.
            dupes.add(hashlib.sha256(line.rstrip(b'\r\n')).digest())
        delta={k:c[k]-m['by_dataset'].get(k,0) for k in sorted(c.keys()|m['by_dataset'].keys()) if c[k]!=m['by_dataset'].get(k,0)}
        cases[case]={'window_utc':m['window_utc'],'rows':n,'manifest_declared_rows':m['total_docs'],'manifest_matches':n==m['total_docs'] and not delta,'stream_count_delta':delta,'manifest_bytes':manifest.stat().st_size,'data_bytes':data.stat().st_size,'manifest_sha256':mh,'data_sha256':dh,'streams':dict(c),'field_presence':dict(fields),'outside_half_open_window':out,'missing_timestamp':missing_time,'unsupported_timestamp_by_stream':dict(unsupported_time),'unique_exact_line_documents':len(dupes),'distinct_event_ids_within_export':len(event_ids),'repeated_event_id_rows':sum(v-1 for v in event_ids.values())}
        sets[case]=dupes;all_streams.update(c)
        if selected is not None:
            (root/(case+".linehashes")).write_bytes(b"".join(sorted(dupes)))
    overlap={}
    keys=list(sets)
    for i,k in enumerate(keys):
        for j in keys[i+1:]:
            overlap[k+' / '+j]=len(sets[k]&sets[j])
    return {'revision':REVISION,'cases':cases,'total_rows':sum(x['rows'] for x in cases.values()),'unique_exact_line_documents':len(set.union(*sets.values())),'pairwise_identical_document_overlap':overlap,'streams':dict(all_streams),'evaluation_group':'SINGLE_LINKED_PUBLISHER_LAB_CHAIN','independent_gold_cases':0,'answer_key_opened':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--case',choices=EXPECTED);a=p.parse_args()
    print(json.dumps(audit(a.root,a.case),indent=2,sort_keys=True))
