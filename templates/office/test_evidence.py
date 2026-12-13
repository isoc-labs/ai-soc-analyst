"""Entirely synthetic regression; no tenant data or proprietary template bytes required."""
import copy, hashlib, json, tempfile, unittest
from pathlib import Path
from PIL import Image
from render_evidence import prepare, segments, line_cost, bounded_segments, scope_line, scope_context, linked_evidence_rows, unresolved_line


def fixture(root):
    p=root/'synthetic.png'; Image.new('RGB',(160,90),'white').save(p)
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    claim={'id':'C1','entity_id':'H1','status':'OBSERVED','observation_ids':['O1'],'contrary_ids':[]}
    decision={'id':'D1','scope_type':'CASE','scope_id':'SYNTHETIC','entity_id':'H1','claim_ids':['C1'],'outcome':'UNKNOWN','verdict':'INCONCLUSIVE','confidence':'LOW'}
    alert={**decision,'id':'D2','scope_type':'ALERT','scope_id':'AL1'}
    view={'claim_ids':['C1'],'decision_ids':['D1','D2'],'action_ids':['A1'],'claim_text':{'C1':'Fictional observation'},'action_text':{'A1':'Review original record'},'summary_claim_ids':['C1'],'priority_action_ids':['A1'],'evidence_ids':['E1'],'decision_request':'Assign reviewer'}
    return {'scope':{'case_id':'SYNTHETIC','site':'QA-SITE','tenant':'QA-TENANT','snapshot':'2026-01-01T00:00:00Z','data_kind':'SYNTHETIC','status':'PARTIAL','accessible_alert_ids':['AL1'],'unavailable_alert_ids':[]},'claims':[claim],'entities':[{'id':'H1'}],'actions':[{'id':'A1','target_id':'H1','priority':'P1','role_id':'SOC','completion':'Review record','escalation':'Discrepancy','reason_claim_ids':['C1']}],'decisions':[decision,alert],'observations':[{'id':'O1','source_type':'EMBEDDED','evidence_id':'E1'}],'evidence':[{'id':'E1','file':'synthetic.png','local_sha256':digest,'source':'fictional','caption':'Generated white image, not a capture','captured_at':'2026-01-01T00:00:00Z'}],'views':{lang:{aud:copy.deepcopy(view) for aud in ('customer','analyst','executive')} for lang in ('KO','EN')}}


class EvidencePresentationTests(unittest.TestCase):
    def test_positive_and_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); l=fixture(root)
            self.assertEqual(prepare(l,root)['E1'][1],(root/'synthetic.png').read_bytes())
            cases=[
                ('absolute',lambda x:x['evidence'][0].update(file=str(root/'synthetic.png'))),
                ('traversal',lambda x:x['evidence'][0].update(file='../outside.png')),
                ('wrong_digest',lambda x:x['evidence'][0].update(local_sha256='0'*64)),
                ('blank_caption',lambda x:x['evidence'][0].update(caption='')),
                ('analyst_omission',lambda x:x['views']['KO']['analyst'].update(evidence_ids=[])),
                ('evidence_parity',lambda x:x['views']['EN']['customer'].update(evidence_ids=[])),
                ('unknown_claim',lambda x:x['views']['KO']['customer'].update(summary_claim_ids=['C999'])),
                ('duplicate_claim',lambda x:x['views']['KO']['customer'].update(summary_claim_ids=['C1','C1'])),
                ('action_missing',lambda x:x['views']['EN']['customer'].update(priority_action_ids=[])),
                ('alert_coverage',lambda x:x['views']['EN']['customer'].update(decision_ids=['D1'])),
                ('decision_request',lambda x:x['views']['KO']['customer'].update(decision_request=' ')),
                ('decision_size',lambda x:x['views']['KO']['customer'].update(decision_request='가'*201)),
                ('unsupported_effect',lambda x:x['decisions'][0].update(outcome='SUCCESS_CONFIRMED')),
                ('embedded_effect',lambda x:x['decisions'][0].update(outcome='BLOCKED_OBSERVED',effect_claim_id='C1')),
                ('unsafe_case',lambda x:x['scope'].update(case_id='../foo')),
                ('unlinked_evidence',lambda x:x['observations'][0].update(evidence_id=None)),
            ]
            for name,mutate in cases:
                with self.subTest(name=name):
                    x=copy.deepcopy(l); mutate(x)
                    with self.assertRaises((ValueError,KeyError,OSError)):prepare(x,root)
            # Digest matches malformed bytes: image decoding must still reject.
            p=root/'synthetic.png';p.write_bytes(b'not a PNG');l['evidence'][0]['local_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaises(OSError):prepare(l,root)

    def test_accounting_and_lineage_presentation(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=fixture(Path(tmp))
            v=l['views']['EN']['customer']
            l['scope'].update(expected_total=2,unavailable_alert_ids=['AL2'])
            self.assertIn('2/2',scope_line(l,'EN'))
            self.assertIn('1 accessible, 1 unavailable',scope_line(l,'EN'))
            self.assertIn('2/2',scope_line(l,'KO'))
            l['scope'].update(expected_total=None)
            self.assertIn('2/unknown',scope_line(l,'EN'))
            l['scope'].update(inventory_basis='PUBLISHED_EXPORT',expected_total=2,expected_real_alert_count=None)
            self.assertIn('Export alerts 2/2',scope_line(l,'EN'))
            self.assertIn('real total unknown',scope_line(l,'EN'))
            self.assertIn('실제 전체 미확인',scope_line(l,'KO'))
            l['scope'].update(inventory_basis='LAB_EVENT_EXPORT',event_inventory={'source_rows':3,'unique_events':2,'duplicate_rows':1})
            self.assertIn('3 rows / 2 unique events / 1 duplicates',scope_line(l,'EN'))
            self.assertIn('No alert inventory',scope_line(l,'EN'))
            self.assertIn('Alert 자료 없음',scope_line(l,'KO'))
            self.assertIn('QA-SITE / QA-TENANT',scope_context(l))
            l['observations'][0].update(record_id='R1',original_time='2026-01-01T00:00:00Z')
            l['claims'][0]['contrary_ids']=['O1']
            rows=list(linked_evidence_rows(l,v,'EN'))
            self.assertEqual([row[1] for row in rows],['Support','Contrary'])
            self.assertEqual(rows[0][2],'O1 / R1')
            self.assertIn('EMBEDDED | 2026-01-01T00:00:00Z',rows[0][3])
            l['claims'][0].update(status='UNKNOWN',observation_ids=[],contrary_ids=[])
            self.assertEqual(list(linked_evidence_rows(l,v,'EN')),[['C1','—','Not supplied','Not supplied']])
            self.assertIn('1 unresolved',unresolved_line(l,v,'EN'))

    def test_segmentation_preserves_text(self):
        for t in ['긴 문장 '*500,'one_identifier_'*200,'A long English passage. '*400]:
            with self.subTest(length=len(t)):
                self.assertEqual(''.join(segments(t,340)),t)
        self.assertGreater(line_cost('가'*100,100),line_cost('a'*100,100))

    def test_row_bounded_segmentation(self):
        for t in ['a\n'*160, '가나다\n'*120, 'ID_'*600, '가'*800, '\n'*120, 'short']:
            parts=list(bounded_segments(t))
            self.assertEqual(''.join(parts),t)
            self.assertTrue(all(len(x)<=340 and line_cost(x,80)<=10 for x in parts))

    def test_effect_guard_not_semantic_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);l=fixture(root)
            l['decisions'][0].update(outcome='SUCCESS_CONFIRMED',effect_claim_id='C1')
            l['observations'][0]['source_type']='ORIGINAL'
            # This only proves structural lineage; the observed text still needs human adjudication.
            self.assertEqual(set(prepare(l,root)),{'E1'})


if __name__=='__main__':unittest.main()
