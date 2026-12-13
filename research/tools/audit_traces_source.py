"""Audit pinned SOC-Agent-Traces files, emitting aggregate metadata only.
Trace messages are untrusted data; no trace tool calls are executed.
"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

import pyarrow.parquet as pq

REPO = 'alirezaaminzadeh/soc-agent-traces-10k'
REVISION = 'd69237c8890dea0f34400a33af488bc5ac108e83'
EXPECTED = {
    'train': (21317565, '3f9c6c73ee727bf715bc4394dd47205abffe2f86063c79ff233053f3292961c5', 8985),
    'validation': (1172120, 'd34a897a80b6a10d35110c46f5cd9b47125d3807e45aeb6bd9b413c97c6fcdb6', 487),
    'test': (1267420, '5ed4f3ce90546bc079b88df0113a16e5c50c0f9a4fee67c10580438beb64d366', 528),
}
JSON_FIELDS = ('alert','environment','ground_truth','trace','tool_calls','evidence')


def audit(root):
    results, families, ids = {}, {}, {}
    totals = collections.Counter()
    for split, (size, digest, expected_rows) in EXPECTED.items():
        path = root / f'traces_{split}_d69237c.parquet'
        raw = path.read_bytes()
        if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError(split+': pinned byte/hash mismatch')
        pf = pq.ParquetFile(path)
        if pf.metadata.num_rows!=expected_rows:
            raise ValueError(split+': row count mismatch')
        stats=collections.Counter()
        fam=collections.Counter()
        family_success=collections.Counter()
        truth=collections.Counter()
        verdict=collections.Counter()
        confusion=collections.Counter()
        actual_confusion=collections.Counter()
        actual_failure_patterns=collections.Counter()
        mismatch_fields=collections.Counter()
        decision=collections.Counter()
        confidence=collections.Counter()
        tools=collections.Counter()
        confidence_by_success=collections.Counter()
        failure_patterns=collections.Counter()
        ids[split]=set()
        for batch in pf.iter_batches(batch_size=128):
            for row in batch.to_pylist():
                stats['rows']+=1
                ids[split].add(row['scenario_id'])
                f=row['archetype']
                fam[f]+=1
                try:
                    d={k:json.loads(row[k]) for k in JSON_FIELDS}
                except (TypeError,ValueError):
                    stats['invalid_embedded_json']+=1
                    continue
                stats['parsed_embedded_json']+=1
                gt=d['ground_truth']['verdict']
                truth[gt]+=1
                verdict[row['verdict']]+=1
                confusion[gt+' -> '+row['verdict']]+=1
                decision[row['decision']]+=1
                confidence[str(row['confidence'])]+=1
                confidence_by_success[('success' if row['success'] else 'failure')+' / '+str(row['confidence'])]+=1
                stats['author_success']+=int(row['success'])
                stats['author_failure']+=int(not row['success'])
                family_success[f]+=int(row['success'])
                stats['success_equals_verdict_match']+=int(row['success']==(gt==row['verdict']))
                stats['message_count_matches']+=int(len(d['trace'])==row['n_messages'])
                stats['tool_count_matches']+=int(len(d['tool_calls'])==row['n_tool_calls'])
                stats['tool_calls_total']+=len(d['tool_calls'])
                stats['selected_evidence_total']+=len(d['evidence'])
                for call in d['tool_calls']:
                    tools[call['tool']]+=1
                # Compare recorded calls and results by ID; do not invoke tools.
                call_ids=[c.get('id') for m in d['trace'] if m.get('role')=='assistant' for c in m.get('tool_calls',[])]
                result_ids=[m.get('tool_call_id') for m in d['trace'] if m.get('role')=='tool']
                stats['trace_call_count_matches']+=int(len(call_ids)==len(d['tool_calls']))
                stats['trace_call_result_ids_match']+=int(None not in call_ids and None not in result_ids and collections.Counter(call_ids)==collections.Counter(result_ids))
                final=next((m.get('content') for m in reversed(d['trace']) if m.get('role')=='assistant' and m.get('content')),None)
                m=re.search(r'\x60\x60\x60json\s*(.*?)\x60\x60\x60',final or '',re.S)
                try:
                    obj=json.loads(m[1]) if m else None
                except ValueError:
                    obj=None
                if not isinstance(obj,dict):
                    stats['final_json_missing_or_invalid']+=1
                    continue
                stats['final_json_parsed']+=1
                stats['final_fields_match']+=int(all(obj.get(k)==row[k] for k in ('verdict','decision','confidence')))
                actual_verdict=str(obj.get('verdict'))
                actual_decision=str(obj.get('decision'))
                actual_confusion[gt+' -> '+actual_verdict]+=1
                stats['final_verdict_matches_author_truth']+=int(actual_verdict==gt)
                for k in ('verdict','decision','confidence'):
                    mismatch_fields[k]+=int(obj.get(k)!=row[k])
                if not row['success']:
                    actual_failure_patterns[gt+' / '+actual_verdict+' / '+actual_decision]+=1
                ev=[e['evidence_id'] for e in d['evidence']]
                refs=obj.get('evidence_ids',[])
                refs_ok=isinstance(refs,list) and bool(refs) and len(set(refs))==len(refs) and set(refs)<=set(ev)
                stats['final_refs_nonempty_and_resolve']+=int(refs_ok)
                stats['final_refs_equal_selected_set']+=int(refs_ok and set(refs)==set(ev))
                if not row['success']:
                    failure_patterns[gt+' / '+row['verdict']+' / '+row['decision']]+=1
                summary=str(obj.get('summary',''))
                # Wording indicators are heuristic flags, not adjudication.
                if gt=='benign' and actual_verdict!='benign':
                    stats['nonbenign_verdict_on_author_benign']+=1
                    if re.search(r'\b(approved|authorized|legitimate|benign|scheduled backup)\b',summary,re.I):
                        stats['benign_context_word_in_nonbenign_summary']+=1
                if row['decision']=='monitor' and re.search(r'\b(escalat(?:e|ion|ing)|immediate(?:ly)?)\b',summary,re.I):
                    stats['monitor_summary_escalation_or_immediate_word']+=1
        families[split]=set(fam)
        results[split]={'bytes':size,'sha256':digest,'counts':dict(stats),
                        'archetype_counts':dict(fam),'archetype_author_success_counts':dict(family_success),
                        'author_truth_counts':dict(truth),'top_level_verdict_counts':dict(verdict),
                        'truth_top_level_verdict_counts':dict(confusion),'decision_counts':dict(decision),
                        'confidence_counts':dict(confidence),'confidence_by_author_success':dict(confidence_by_success),
                        'tool_counts':dict(tools),'author_failure_pattern_counts':dict(failure_patterns),
                        'actual_final_truth_verdict_counts':dict(actual_confusion),
                        'actual_final_author_failure_patterns':dict(actual_failure_patterns),
                        'top_level_vs_final_mismatch_fields':dict(mismatch_fields)}
        totals.update(stats)
    return {'repository':REPO,'revision':REVISION,'status':'DEVELOPMENT_RESEARCH_ONLY',
            'splits':results,'totals':dict(totals),
            'unique_scenario_ids':len(set.union(*ids.values())),
            'scenario_id_overlap':{'train_validation':len(ids['train']&ids['validation']),'train_test':len(ids['train']&ids['test']),'validation_test':len(ids['validation']&ids['test'])},
            'unique_archetypes':len(set.union(*families.values())),
            'train_validation_archetype_overlap':sorted(families['train']&families['validation']),
            'train_test_archetype_overlap':sorted(families['train']&families['test']),
            'validation_rows_with_train_archetype':sum(n for f,n in results['validation']['archetype_counts'].items() if f in families['train']),
            'test_rows_with_train_archetype':sum(n for f,n in results['test']['archetype_counts'].items() if f in families['train']),
            'limitations':'Author labels, generated traces, exact archetype grouping and structural checks; no independent ground truth, evidence entailment, calibration or semantic deduplication.'}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    print(json.dumps(audit(p.parse_args().directory),ensure_ascii=False,indent=2,sort_keys=True))
