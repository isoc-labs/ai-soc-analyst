"""Synthetic bounded delivery and author-reported review regressions."""
import copy
import unittest
from build_guide_full_candidates import project, COLUMNS
from guide_case_batches import make_plan, validate_delivery, transport_receipt, validate_receipts, reconcile_review_receipts, encode, sha
def fixture():
    old={'source_pair':['private-org','private-case'],'source_alert_ids':['z'],'publisher_selected_queue_rank':1}
    v=['synthetic']*len(COLUMNS)
    p,_=project('QA-001',[('z','TP',v),('a','BP',v),('z','TP',v),('z','TP',v)],old)
    digest=sha(encode(p))
    plan,chunks=make_plan(p,digest,max_rows=2)
    return p,digest,plan,chunks
def review(plan,c):
    r=transport_receipt(plan,c);r.pop('record_ids');r.pop('review_status')
    r['receipt_kind']='AUTHOR_REVIEW'
    r['record_reviews']=[{'record_id':x['record_alias'],'status':'REVIEWED_SOURCE_ASSERTION','note':'Synthetic review status only'} for x in c['records']]
    return r
class BatchTests(unittest.TestCase):
    def test_exact_partition_and_cross_chunk_alert(self):
        p,h,plan,chunks=fixture()
        self.assertEqual(len(chunks),2)
        self.assertEqual(plan['alert_chunks']['AL001'],['B0001','B0002'])
        self.assertEqual(validate_delivery(p,h,plan,list(reversed(chunks)))['delivered_records'],4)
        receipts=[transport_receipt(plan,c) for c in chunks]
        result=validate_receipts(plan,chunks,receipts)
        self.assertEqual(result['analysis_reviewed_records'],0)
        self.assertEqual(result['analysis_status'],'NOT_PERFORMED')
    def test_delivery_mutations(self):
        p,h,plan,chunks=fixture()
        for values in (chunks[:-1],chunks+[chunks[0]],list(reversed(chunks))+[chunks[0]]):
            with self.assertRaises(ValueError):validate_delivery(p,h,plan,values)
        changed=copy.deepcopy(chunks);changed[0]['records'][0]['source_assertions']['Timestamp']='changed'
        with self.assertRaises(ValueError):validate_delivery(p,h,plan,changed)
        changed=copy.deepcopy(plan);changed['export_alert_count']=1
        with self.assertRaises(ValueError):validate_delivery(p,h,changed,chunks)
        with self.assertRaises(ValueError):validate_delivery(p,'0'*64,plan,chunks)
    def test_transport_receipt_mutations(self):
        _,_,plan,chunks=fixture()
        base=[transport_receipt(plan,c) for c in chunks]
        for receipts in (base[:-1],base+[base[0]]):
            with self.assertRaises(ValueError):validate_receipts(plan,chunks,receipts)
        for key,val in [('review_status','REVIEWED'),('chunk_sha256','0'*64),('record_ids',[]),('plan_sha256','0'*64)]:
            r=copy.deepcopy(base);r[0][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):validate_receipts(plan,chunks,r)
    def test_byte_limits(self):
        p,h,_,_=fixture()
        # Two Unicode assertions make row count an inadequate byte-budget proxy.
        for r in p['initial_alert']['records']:r['source_assertions']['AlertTitle']='한글'*1000
        one=len(encode(make_plan(p,h,max_rows=1)[1][0]))
        plan,chunks=make_plan(p,h,max_bytes=one+8)
        self.assertEqual(len(chunks),4)
        self.assertTrue(all(len(encode(c))<=one+8 for c in chunks))
        with self.assertRaises(ValueError):make_plan(p,h,max_bytes=one-1)
    def test_review_cross_chunk_partial(self):
        p,h,plan,chunks=fixture()
        r=[review(plan,c) for c in chunks]
        r[1]['record_reviews'][0]['status']='UNREVIEWED'
        result=reconcile_review_receipts(p,h,plan,chunks,r)
        self.assertEqual(result['alert_review_status']['AL001'],'PARTIAL')
        self.assertEqual(result['alert_review_status']['AL002'],'FULLY_REVIEWED_SOURCE_ASSERTIONS')
        self.assertEqual(result['fully_reviewed_export_alerts'],1)
        self.assertEqual(result['author_reported_reviewed_records'],3)
        self.assertEqual(result['original_events_verified'],0)
        self.assertFalse(result['independent_review_verified'])
        self.assertEqual(result['real_investigation_scope'],'PARTIAL')
    def test_review_missing_duplicate_foreign_and_false_claim(self):
        p,h,plan,chunks=fixture()
        base=[review(plan,c) for c in chunks]
        for receipts in (base[:-1],base+[base[0]]):
            with self.assertRaises(ValueError):reconcile_review_receipts(p,h,plan,chunks,receipts)
        changes=[lambda r:r[0]['record_reviews'].pop(),
                 lambda r:r[0]['record_reviews'].append(copy.deepcopy(r[0]['record_reviews'][0])),
                 lambda r:r[0]['record_reviews'][0].update(record_id='R9999'),
                 lambda r:r[0]['record_reviews'][0].update(status='ORIGINAL_VERIFIED'),
                 lambda r:r[0]['record_reviews'][0].update(note=' '),
                 lambda r:r[0].update(verdict='TP'),
                 lambda r:r[0].update(chunk_sha256='0'*64)]
        for i,change in enumerate(changes):
            r=copy.deepcopy(base);change(r)
            with self.subTest(i=i),self.assertRaises(ValueError):reconcile_review_receipts(p,h,plan,chunks,r)
if __name__=='__main__':unittest.main()
