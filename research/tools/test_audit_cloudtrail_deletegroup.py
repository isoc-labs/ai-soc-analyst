"""Fictional regression: no publisher raw rows or IDs."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from audit_cloudtrail_deletegroup import outcome,scan

def row():
    return {'eventID':'synthetic-1','eventSource':'iam.amazonaws.com','eventName':'DeleteGroup','requestID':'fictional-request','requestParameters':{'groupName':'fictional-group'},'recipientAccountId':'fictional-account','userIdentity':{'accountId':'fictional-account','principalId':'fictional-principal'},'responseElements':None}

class AuditTests(unittest.TestCase):
    def test_result_not_response_null(self):
        r=row();self.assertEqual(outcome(r),'NO_ERROR_RECORDED')
        for code in ('AccessDenied','DeleteConflictException','NoSuchEntityException'):
            self.assertEqual(outcome({**r,'errorCode':code}),'REJECTED_OR_FAILED')
        for changed in ({'errorMessage':'unexpected'},{'responseElements':{}},{'requestParameters':None},{'requestID':None},{'errorCode':''}):
            self.assertEqual(outcome({**r,**changed}),'UNRESOLVED')
        with self.assertRaises(ValueError):outcome({**r,'eventName':'Other'})
    def audit(self,rows):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.jsonl';b=('\n'.join(json.dumps(x) for x in rows)+'\n').encode();p.write_bytes(b)
            return scan(p,hashlib.sha256(b).hexdigest(),len(b))
    def test_exact_duplicate(self):
        r=row();s,ids=self.audit([r,copy.deepcopy(r)])
        self.assertEqual((s['rows'],s['unique_event_ids'],s['duplicate_rows']),(2,1,1))
        self.assertFalse(s['independent_resource_state_verified'])
        self.assertEqual(s['incident_verdict'],'INCONCLUSIVE')
        self.assertEqual(s['distinct_scoped_targets'],1)
    def test_conflicting_event_id(self):
        r=row()
        with self.assertRaises(ValueError):self.audit([r,{**r,'errorCode':'AccessDenied'}])
    def test_missing_target(self):
        s,_=self.audit([{**row(),'requestParameters':None,'errorCode':'AccessDenied'}])
        self.assertEqual(s['missing_target_records'],1);self.assertEqual(s['distinct_scoped_targets'],0)
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.jsonl';p.write_bytes(b'{}')
            with self.assertRaises(ValueError):scan(p,'0'*64,2)
if __name__=='__main__':unittest.main()
