"""Merge per-export audit results and verify nested manifest counts.

Raw line hash sets measure byte-identical records, not unique underlying events.
All input files are local private research artifacts; no labels are read.
"""
import argparse, hashlib, json
from pathlib import Path
from collections import Counter
from audit_secops_es_source import EXPECTED, REVISION

def merge(root):
    cases={}; sets={}; streams=Counter()
    for k in EXPECTED:
        x=json.loads((root/(k+'.audit.json')).read_text())
        if x['revision']!=REVISION or list(x['cases'])!=[k]:
            raise ValueError("Unexpected source audit")
        c=x['cases'][k]
        if (c['manifest_sha256'],c['data_sha256'])!=EXPECTED[k]:
            raise ValueError("Unexpected recorded source digest")
        raw=(root/'dataset'/k/'manifest.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=EXPECTED[k][0]:
            raise ValueError("Manifest bytes do not match pinned digest")
        m=json.loads(raw)
        network=m['network']
        if m['case']!=k or network['case']!=k or network['window_utc']!=m['window_utc']:
            raise ValueError("Manifest scope mismatch")
        combined=Counter(m['by_dataset'])+Counter(network['by_dataset'])
        top=m['total_docs']; net=network['network_docs']
        if sum(m['by_dataset'].values())!=top or sum(network['by_dataset'].values())!=net:
            raise ValueError("Manifest component count mismatch")
        if c['rows']!=top+net or dict(combined)!=c['streams']:
            raise ValueError("Combined host/network counts do not match audited source")
        c=dict(c)
        c['manifest_top_level_rows']=c.pop('manifest_declared_rows')
        c['matches_top_level_only']=c.pop('manifest_matches')
        c['stream_count_delta_from_top_level']=c.pop('stream_count_delta')
        c['manifest_network_rows']=net
        c['manifest_combined_rows']=top+net
        c['combined_manifest_matches']=True
        cases[k]=c; streams.update(c['streams'])
        h=(root/(k+'.linehashes')).read_bytes()
        if len(h)%32: raise ValueError("Truncated line digest set")
        sets[k]={h[i:i+32] for i in range(0,len(h),32)}
        if len(sets[k])!=c['unique_exact_line_documents']:
            raise ValueError("Digest inventory mismatch")
    overlap={k+' / '+j:len(sets[k]&sets[j]) for i,k in enumerate(EXPECTED) for j in list(EXPECTED)[i+1:]}
    return {'revision':REVISION,'cases':cases,'total_rows':sum(v['rows'] for v in cases.values()),
            'manifest_top_level_rows':sum(v['manifest_top_level_rows'] for v in cases.values()),
            'manifest_network_rows':sum(v['manifest_network_rows'] for v in cases.values()),
            'manifest_combined_rows':sum(v['manifest_combined_rows'] for v in cases.values()),
            'combined_manifest_matches_all':all(v['combined_manifest_matches'] for v in cases.values()),
            'unique_exact_line_documents':len(set.union(*sets.values())),
            'pairwise_identical_document_overlap':overlap,'streams':dict(streams),
            'outside_half_open_window':sum(v['outside_half_open_window'] for v in cases.values()),
            'unsupported_timestamp_rows':sum(sum(v['unsupported_timestamp_by_stream'].values()) for v in cases.values()),
            'evaluation_group':'SINGLE_LINKED_PUBLISHER_LAB_CHAIN','independent_gold_cases':0,
            'answer_key_opened':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(merge(a.root),sort_keys=True,indent=2))
