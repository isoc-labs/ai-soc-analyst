"""Regression tests for the bounded candidate builder. Uses private source bytes."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from build_guide_candidates import validate_payload, verify, checked, PREFIX_SHA

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'guide_candidates_v1'
PREFIX=ROOT/'guide_v2_test_prefix_4MiB.csv.partial'
RANK=ROOT/'guide_v2_queue_rankings.csv'
CID='GUIDE-Q-001'


class CandidateTests(unittest.TestCase):
    def test_actual_pair_verification(self):
        self.assertEqual(verify(OUT,PREFIX,RANK),{'verified_pairs':60,'distinct_organizations':60,'qualified_heldout':0})

    def test_observable_mutations(self):
        base=json.loads((OUT/'observable'/(CID+'.json')).read_bytes())
        def top(p):p['IncidentGrade']='TruePositive'
        def nested(p):p['initial_alert']['records'][0]['source_assertions']['QueueRank']='1'
        def hidden_value(p):p['initial_alert']['records'][0]['source_assertions']['Category']='TruePositive'
        def wrong_case(p):p['initial_alert']['case_id']='OTHER'
        def complete(p):p['coverage']['scope_status']='COMPLETE'
        def false_total(p):p['coverage']['expected_total_alert_count']=99
        def false_original(p):p['coverage']['original_events_verified']=1
        def wrong_count(p):p['coverage']['observed_alert_count']+=1
        def duplicate_record(p):p['initial_alert']['records'].append(copy.deepcopy(p['initial_alert']['records'][0]))
        def false_admission(p):p['source_metadata']['purpose']='HELDOUT'
        for change in (top,nested,hidden_value,wrong_case,complete,false_total,false_original,wrong_count,duplicate_record,false_admission):
            with self.subTest(change=change.__name__):
                p=copy.deepcopy(base);change(p)
                with self.assertRaises(ValueError):validate_payload(p,CID)

    def test_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'altered'
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):checked(p,4194304,PREFIX_SHA)


if __name__=='__main__':unittest.main()
