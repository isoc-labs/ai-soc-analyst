"""Score frozen source-only candidates against separate publisher flags.
Retrieval metrics only; unflagged is not independently benign.
"""
import argparse, collections as C, json, math
from pathlib import Path
from select_simbian_evidence import stamp,sha,CATEGORIES

def evaluate(candidate, flags, score_hunt):
    if candidate['seed']!=flags['seed']:raise ValueError('Seed mismatch')
    counts=candidate['timestamp_counts']
    if sum(counts.values())!=candidate['row_count'] or any(type(n)!=int or n<1 for n in counts.values()):raise ValueError('Invalid source counts')
    gold=C.Counter(stamp(f['value']) for f in flags['flags'])
    observed=set(counts); positives=set(gold)
    def metrics(submitted,selected_rows):
        selected=set(submitted)
        if not selected<=observed:raise ValueError('Timestamp not in source')
        hits=selected&positives
        publisher=score_hunt({'submitted_timestamps':sorted(selected)},flags)
        return {'selected_rows':selected_rows,'submitted_timestamps':len(selected),
            'flagged_timestamps':len(hits),'unflagged_timestamps':len(selected-hits),
            'flag_timestamp_coverage':len(hits)/len(positives) if positives else None,
            'flag_timestamp_yield':len(hits)/len(selected) if selected else None,
            'publisher_coverage':publisher['coverage_score_per_run'],
            'matched_flag_entries':publisher['n_flags_detected'],
            'ambiguous_hit_timestamps':sum(counts[t]>1 for t in hits),
            'source_rows_at_hit_timestamps':sum(counts[t] for t in hits)}
    out={'rows':candidate['row_count'],'unique_timestamps':len(observed),'flag_entries':sum(gold.values()),
         'unique_flag_timestamps':len(positives),'flags_missing_from_source':sum(gold[t] for t in positives-observed),
         'ambiguous_flag_timestamps':sum(counts.get(t,0)>1 for t in positives),
         'source_rows_at_flag_timestamps':sum(counts.get(t,0) for t in positives),
         'excess_flags_at_repeated_timestamps':sum(gold.values())-len(positives),
         'relevance_counts':dict(C.Counter(str(f.get('relevance')) for f in flags['flags'])),
         'all_source_timestamps':metrics(observed,candidate['row_count']),'categories':{}}
    combined=[]
    if not set(candidate['categories'])<=set(CATEGORIES):raise ValueError('Unknown category')
    for k,v in candidate['categories'].items():
        if any(type(r['row'])!=int or not 1<=r['row']<=candidate['row_count'] or (r['channel'],r['event_id']) not in CATEGORIES[k] or r['time'] not in observed for r in v):raise ValueError('Invalid candidate reference')
        if len({r['row'] for r in v})!=len(v):raise ValueError('Repeated selected row')
        out['categories'][k]=metrics([r['time'] for r in v],len(v));combined.extend(v)
    if len({r['row'] for r in combined})!=len(combined):raise ValueError('Overlapping category rows')
    if any(n>counts[t] for t,n in C.Counter(r['time'] for r in combined).items()):raise ValueError('Candidate timestamp multiplicity')
    out['combined']=metrics([r['time'] for r in combined],len(combined))
    return out

if __name__=='__main__':
    import sys
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidate',type=Path);p.add_argument('flags',type=Path);p.add_argument('source_repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    sys.path.insert(0,str(a.source_repo.resolve()))
    from benchmark.scorer import score_hunt
    c=json.loads(a.candidate.read_text());f=json.loads(a.flags.read_text())
    v=evaluate(c,f,score_hunt)
    v['candidate_sha256']=sha(a.candidate);v['flag_sha256']=sha(a.flags)
    with a.output.open('x') as o:json.dump(v,o,indent=2,sort_keys=True,allow_nan=False);o.write('\n')
    print(json.dumps(v,indent=2))
