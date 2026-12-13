"""Fictional projection regression; no real identities or source log rows."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from build_cloudtrail_comparison import read_group,enc
from test_audit_cloudtrail_deletegroup import row

class ProjectionTests(unittest.TestCase):
    def project(self,rows,typ='NO_ERROR_RECORDED',digest=None):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'synthetic.jsonl'
            b=b''.join(enc(r) for r in rows);p.write_bytes(b)
            return read_group(p,digest or hashlib.sha256(b).hexdigest(),len(b),'G-SYN',typ)
    def fixture(self):
        r=row();r['eventTime']='2026-01-01T00:00:00Z';return r
    def test_duplicate_lineage_and_neutral_aliases(self):
        r=self.fixture();r['sourceIPAddress']='fictional-sensitive-value'
        events,stats=self.project([r,copy.deepcopy(r)])
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['value']['source_lines'],[1,2])
        self.assertEqual(stats['duplicate_rows'],1)
        self.assertEqual(events[0]['source_type'],'EMBEDDED')
        self.assertEqual(events[0]['original_time'],r['eventTime'])
        self.assertNotIn('fictional-sensitive-value',str(events))
        for key in ('eventID','requestID','recipientAccountId'):
            self.assertNotIn(r[key],str(events))
    def test_explicit_failure_missing_target(self):
        r=self.fixture();r['requestParameters']=None;r['errorCode']='AccessDenied'
        events,stats=self.project([r],'REJECTED_OR_FAILED')
        self.assertIsNone(events[0]['value']['target_alias'])
        self.assertEqual(stats['missing_target_records'],1)
        self.assertEqual(events[0]['value']['error_code'],'AccessDenied')
    def test_reject_mixed_outcome_conflicting_identity_hash(self):
        r=self.fixture()
        for rows,typ,digest in [([r],'REJECTED_OR_FAILED',None),([r,{**r,'requestParameters':{'groupName':'different'}}],'NO_ERROR_RECORDED',None),([r],'NO_ERROR_RECORDED','0'*64)]:
            with self.subTest(typ=typ),self.assertRaises(ValueError):self.project(rows,typ,digest)
if __name__=='__main__':unittest.main()
