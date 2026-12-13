"""Synthetic projection regression; no source identifiers or dataset records."""
import copy
import unittest
from build_guide_full_candidates import project, validate_payload, COLUMNS
def fixture():
    old={'source_pair':['private-org','private-case'],'source_alert_ids':['z'],'publisher_selected_queue_rank':1}
    vals=['synthetic']*len(COLUMNS)
    return [('z','TP',vals),('a','BP',vals),('z','TP',vals)],old
class FullCandidateTests(unittest.TestCase):
    def test_aliases_scope_and_label_isolation(self):
        rows,old=fixture();p,e=project('QA-001',rows,old)
        self.assertEqual([r['alert_alias'] for r in p['initial_alert']['records']],['AL001','AL002','AL001'])
        self.assertEqual(e['author_incident_grades'],['BP','TP'])
        self.assertEqual(e['alert_alias_map'],{'z':'AL001','a':'AL002'})
        self.assertIsNone(p['coverage']['expected_total_alert_count'])
        self.assertEqual(p['coverage']['export_alert_count'],2)
        self.assertEqual(p['coverage']['export_row_count'],3)
        self.assertNotIn('private-org',str(p));self.assertNotIn('publisher_selected_queue_rank',str(p))
    def test_mutations(self):
        rows,old=fixture();base,_=project('QA-001',rows,old)
        mutations=[
            lambda p:p['coverage'].update(scope_status='COMPLETE'),
            lambda p:p['coverage'].update(expected_total_alert_count=2),
            lambda p:p['coverage'].update(original_events_verified=1),
            lambda p:p['coverage'].update(export_alert_count=3),
            lambda p:p['coverage'].update(export_row_count=2),
            lambda p:p['source_metadata'].update(purpose='HELDOUT'),
            lambda p:p['initial_alert']['records'][0]['source_assertions'].update(IncidentGrade='TP'),
            lambda p:p['initial_alert']['records'][0]['source_assertions'].update(Category='TruePositive'),
            lambda p:p['initial_alert']['records'].append(copy.deepcopy(p['initial_alert']['records'][0])),
            lambda p:p['initial_alert'].update(case_id='OTHER'),
        ]
        for i,change in enumerate(mutations):
            p=copy.deepcopy(base);change(p)
            with self.subTest(i=i),self.assertRaises(ValueError):validate_payload(p,'QA-001')
    def test_missing_historical_alert(self):
        rows,old=fixture();old['source_alert_ids']=['missing']
        with self.assertRaises(ValueError):project('QA-001',rows,old)
if __name__=='__main__':unittest.main()
