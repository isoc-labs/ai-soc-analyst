"""Synthetic tests of assertion-only ledger integration, no source corpus required."""
import copy
import unittest
from test_guide_case_batches import fixture,review
from guide_case_batches import sha,encode
from guide_review_ledger import build_ledger

def sample():
    p,h,plan,chunks=fixture()
    loc=lambda en,ko:{'EN':en,'KO':ko}
    def assess(refs):
        return {'statement':loc('Publisher assertion','제공자 주장'),'rationale':loc('Outcome unknown','결과 미확인'),
                'missing':['Original event'],'support_record_ids':refs,'gap_support_record_ids':refs[:1],'contrary_record_ids':[],
                'verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'LOW'}
    rows=p['initial_alert']['records']
    r={'case_id':plan['case_id'],'plan_sha256':sha(encode(plan)),'review_receipts':[review(plan,c) for c in chunks],
       'alert_assessments':{aid:assess([x['record_alias'] for x in rows if x['alert_alias']==aid]) for aid in plan['alert_chunks']},
       'case_assessment':assess([x['record_alias'] for x in rows]),'action':{'instruction':loc('Collect original evidence','원본 확보'),'completion':loc('Evidence recorded','증거 기록'),'escalation':loc('Unauthorized activity verified','비인가 활동 확인')}}
    return p,h,plan,chunks,r

class GuideLedgerTests(unittest.TestCase):
    def test_exact_review_and_shared_scope(self):
        p,h,plan,chunks,r=sample()
        l,c=build_ledger(p,h,plan,chunks,r,'2026-01-01T00:00:00Z')
        self.assertEqual(len(l['observations']),4)
        self.assertEqual(len(l['decisions']),3)
        self.assertEqual(l['scope']['expected_total'],2)
        self.assertIsNone(l['scope']['expected_real_alert_count'])
        self.assertEqual(l['scope']['status'],'PARTIAL')
        self.assertTrue(all(x['source_type']=='VENDOR_ASSERTION' and x['original_time'] is None for x in l['observations']))
        self.assertEqual(c['fully_reviewed_export_alerts'],2)
        for aud in ('customer','executive','analyst'):
            self.assertEqual(l['views']['EN'][aud]['decision_ids'],l['views']['KO'][aud]['decision_ids'])
    def test_scoped_original_query_plan(self):
        p,h,plan,chunks,r=sample()
        q={'source':'Identity audit','role_id':'IAM','question':'Verify actual session result','alert_ids':['AL001']}
        q2={'source':'Endpoint audit','role_id':'SOC','question':'Verify operation','alert_ids':['AL002']}
        r['original_queries']=[q,q2]
        l,_=build_ledger(p,h,plan,chunks,r,'2026-01-01T00:00:00Z')
        self.assertEqual([x['source'] for x in l['coverage'][1:]],['Identity audit','Endpoint audit'])
        self.assertTrue(all(x['status']=='NOT_PERFORMED' and x['result_count'] is None and x['zone']=='UNKNOWN' for x in l['coverage'][1:]))
        self.assertIn('Owner: IAM',l['coverage'][1]['filters'])
        for change in (lambda v:v.pop(),lambda v:v.append(copy.deepcopy(v[0])),lambda v:v[0].update(alert_ids=['AL404']),lambda v:v[0].update(role_id='bad role'),lambda v:v[0].update(result_count=0),lambda v:v[0].update(question=' ')):
            a=copy.deepcopy(r);change(a['original_queries'])
            with self.assertRaises(ValueError):build_ledger(p,h,plan,chunks,a,'2026-01-01T00:00:00Z')
    def test_reject_missing_or_unsupported_assessment(self):
        p,h,plan,chunks,r=sample()
        mutations=[lambda a:a['alert_assessments'].pop('AL001'),
                   lambda a:a['alert_assessments']['AL001'].update(verdict='TP'),
                   lambda a:a['alert_assessments']['AL001'].update(outcome='SUCCESS_CONFIRMED'),
                   lambda a:a['alert_assessments']['AL001'].update(support_record_ids=['R0002']),
                   lambda a:a['case_assessment'].update(missing=[]),
                   lambda a:a['case_assessment'].update(gap_support_record_ids=['R9999']),
                   lambda a:a['review_receipts'].pop(),
                   lambda a:a['review_receipts'][0]['record_reviews'][0].update(status='UNREVIEWED')]
        for i,change in enumerate(mutations):
            v=copy.deepcopy(r);change(v)
            with self.subTest(i=i),self.assertRaises(ValueError):build_ledger(p,h,plan,chunks,v,'2026-01-01T00:00:00Z')
if __name__=='__main__':unittest.main()
