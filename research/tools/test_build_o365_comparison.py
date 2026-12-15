"""Synthetic conflict, accounting and canonical validator regression."""
import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from build_o365_comparison import build, enc, project

class O365Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.source=self.root/'source.jsonl'
        self.validator=Path(__file__).resolve().parents[2]/'templates/ledger/validate_ledger.mjs'
        self.row=dict(Id='fictional-id',OrganizationId='fictional-tenant',UserId='fictional-user',ObjectId='fictional-file',CreationTime='2026-01-01T00:00:00',Operation='FileDownloaded',Workload='SharePoint',RecordType=6,ClientIP='fictional-client')
    def source_bytes(self,rows):
        raw=b''.join(enc(r) for r in rows);self.source.write_bytes(raw);return hashlib.sha256(raw).hexdigest(),len(raw)
    def ledger(self,rows):
        digest,size=self.source_bytes(rows);return build(self.source,'2026-01-02T00:00:00Z',digest,size)
    def validate(self,l,ok=True):
        f=self.root/'ledger.json';f.write_bytes(enc(l))
        code='import fs from "node:fs";import {pathToFileURL} from "node:url";const {validateLedger}=await import(pathToFileURL(process.argv[1]));validateLedger(JSON.parse(fs.readFileSync(process.argv[2])));'
        r=subprocess.run(['node','--input-type=module','-e',code,str(self.validator),str(f)],capture_output=True)
        self.assertEqual(r.returncode==0,ok,r.stderr.decode()[:500])
    def test_conflicting_variants_and_exact_duplicates(self):
        r=self.row;l=self.ledger([r,{**r,'UserId':'fictional-second-user'},r,{**r,'Id':'other-id','Operation':'FileAccessed'}])
        self.assertEqual(l['scope']['event_inventory'],dict(source_rows=4,id_groups=2,conflicting_groups=1,exact_duplicate_rows=1,actor_conflict_groups=1))
        group=l['observations'][0]['value'];self.assertEqual([v['line'] for v in group['variants']],[1,2,3])
        self.assertEqual(len({v['actor_alias'] for v in group['variants']}),2);self.assertNotIn('fictional-user',str(l))
        self.assertTrue(all(o['original_time'] is None for o in l['observations']))
        self.validate(l)
    def test_mixed_operation_and_input_scope(self):
        r=self.row;l=self.ledger([r,{**r,'Operation':'FileAccessed'}]);self.assertEqual(l['observations'][0]['value']['operation_consensus'],'MIXED');self.validate(l)
        for change in ({'OrganizationId':'other-org'},{'RecordType':40},{'Operation':'other'},{'ResultStatus':'Success'},{'CreationTime':'bad'},{'TargetUserOrGroupName':'x'}):
            with self.subTest(change=change),self.assertRaises(ValueError):self.ledger([r,{**r,**change}])
        digest,size=self.source_bytes([r])
        with self.assertRaises(ValueError):project(self.source,'0'*64,size)
    def test_comparison_and_hypothesis_limits(self):
        l=self.ledger([self.row])
        claims={c['id']:c for c in l['claims']}
        for k in ('C-COMPARE','C-ALTERNATIVES'):
            self.assertEqual(claims[k]['status'],'UNKNOWN')
            self.assertTrue(claims[k]['missing'])
            self.assertIn(k,l['decisions'][0]['claim_ids'])
            for lang in ('KO','EN'):
                for aud in ('customer','analyst','executive'):
                    self.assertIn(k,l['views'][lang][aud]['claim_ids'])
        self.assertIn('No comparable prior update',claims['C-COMPARE']['statement'])
        self.assertIn('Neither hypothesis is established',claims['C-ALTERNATIVES']['statement'])
        self.assertEqual(l['decisions'][0]['outcome'],'UNKNOWN')
        self.validate(l)

    def test_canonical_rejection(self):
        r=self.row;l=self.ledger([r,{**r,'UserId':'another'},{**r,'Id':'other-id'}])
        changes=[
            lambda x:x['scope']['event_inventory'].update(source_rows=4),
            lambda x:x['scope']['event_inventory'].update(conflicting_groups=0),
            lambda x:x['observations'][0]['value']['variants'][1].update(line=1),
            lambda x:x['observations'][0]['value'].update(conflict=False),
            lambda x:x['observations'][0]['value']['variants'][1].update(payload_sha256=x['observations'][0]['value']['variants'][0]['payload_sha256']),
            lambda x:x['observations'][-1]['derived_from'].pop(),
            lambda x:x['observations'][-1]['value']['operations']['FileDownloaded'].update(rows=4),
            lambda x:x['decisions'][0].update(verdict='TP'),
            lambda x:x['observations'][0].update(source_type='ORIGINAL'),
            lambda x:x['observations'][0].update(original_time='2026-01-01T00:00:00Z'),
        ]
        for i,mutate in enumerate(changes):
            q=copy.deepcopy(l);mutate(q)
            with self.subTest(i=i):self.validate(q,False)
if __name__=='__main__':unittest.main()
