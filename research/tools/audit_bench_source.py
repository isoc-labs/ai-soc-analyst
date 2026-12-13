"""Audit exact SOC-AgentBench Parquet bytes; output aggregate metadata only."""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

import pyarrow.parquet as pq

REPO = 'alirezaaminzadeh/soc-agent-bench'
REVISION = '4f4233dcfa28ba68ae67bc992951dca5bf742453'
EXPECTED = {
    'train': (67427, 'dabc86af47311b8ad387ce172a1739c9d64226a9addb9b2035c527903d4461e6', 84),
    'validation': (36544, '05f65d9898e32ac8606b838267713cf5b7f59bd4ccd46337e60f8deabdc85643', 18),
    'test': (36985, 'a38f547b1098b4ae2025008b8d77dce46412bf7ac705f55a09529fda466304e6', 18),
}


def audit(root):
    results = {}
    families = {}
    all_ids = []
    required = {'episode_id','scenario_name','initial_alert','hidden_ground_truth',
                'gold_evidence','log_corpus','expected_response'}
    for split, (size, digest, row_count) in EXPECTED.items():
        path = root / f'soc_agent_bench_{split}_4f4233d.parquet'
        raw = path.read_bytes()
        actual_hash = hashlib.sha256(raw).hexdigest()
        if len(raw) != size or actual_hash != digest:
            raise ValueError(f'{split}: pinned input byte/hash mismatch')
        t = pq.read_table(path)
        if t.num_rows != row_count or not required <= set(t.column_names):
            raise ValueError(f'{split}: schema/row count mismatch')
        counter = collections.Counter()
        labels = collections.Counter()
        confidence = collections.Counter()
        actions = collections.Counter()
        generic = matches = 0
        for row in t.to_pylist():
            all_ids.append(row['episode_id'])
            family = re.sub(r'_v\d+$','',row['scenario_name'])
            counter[family] += 1
            a = json.loads(row['initial_alert'])
            g = json.loads(row['hidden_ground_truth'])
            e = json.loads(row['gold_evidence'])
            logs = json.loads(row['log_corpus'])
            response = json.loads(row['expected_response'])
            labels[str(g['is_true_positive'])] += 1
            confidence[str(response['confidence'])] += 1
            actions[tuple(response['recommended_actions'])] += 1
            generic += int(len(logs)==7 and logs[0]['message'].endswith(a['title']) and logs[1]['message'].startswith('Correlated alert on ') and logs[2]['message'].startswith('Network activity from '))
            matches += int(all(any(l.get('message')==x.get('message') and l.get('source')==x.get('source') for l in logs) for x in e))
        families[split] = set(counter)
        results[split] = {'rows':t.num_rows,'bytes':len(raw),'sha256':actual_hash,
                          'family_counts':dict(counter),'author_tp_labels':dict(labels),
                          'author_confidence':dict(confidence),'generic_7_log_pattern':generic,
                          'selected_evidence_text_matches':matches,
                          'distinct_expected_action_lists':len(actions),
                          'expected_action_list_frequencies':sorted(actions.values())}
    train = families['train']
    return {'repository':REPO,'revision':REVISION,'analysis_status':'DEVELOPMENT_RESEARCH_ONLY',
            'splits':results,'unique_episode_ids':len(set(all_ids)),
            'rows_total':len(all_ids),
            'unique_name_families':len(set.union(*families.values())),
            'family_grouping_method':'remove terminal _v followed by digits from scenario_name; heuristic, not semantic deduplication',
            'train_validation_family_overlap':sorted(train & families['validation']),
            'train_test_family_overlap':sorted(train & families['test']),
            'validation_test_family_overlap':sorted(families['validation'] & families['test']),
            'validation_rows_with_train_family':sum(v for k,v in results['validation']['family_counts'].items() if k in train),
            'test_rows_with_train_family':sum(v for k,v in results['test']['family_counts'].items() if k in train)}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('directory', type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.directory),ensure_ascii=False,indent=2))
