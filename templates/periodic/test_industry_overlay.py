import copy
import json
import tempfile
import unittest
from pathlib import Path
from industry_overlay import overlay, validate_profiles, load_fictional_periods, PROFILE_IDS, CADENCES

ROOT=Path(__file__).resolve().parent
FIX=ROOT/'ROLLUP_VALIDATED_RESULTS.json'
if not FIX.exists():FIX=ROOT.parents[1]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/'industry_profiles.json').read_text())
        self.f=load_fictional_periods(FIX)

    def test_all_sixty_views(self):
        n=0
        for cadence in CADENCES:
            for profile in PROFILE_IDS:
                a=overlay(self.f[cadence],self.p,profile,'KO',authorized_tenant='EXAMPLE-B')
                b=overlay(self.f[cadence],self.p,profile,'EN',authorized_tenant='EXAMPLE-B')
                for x in (a,b):
                    self.assertEqual(x['period_facts'],self.f[cadence])
                    self.assertIsNone(x['compliance_assessment'])
                    self.assertIsNone(x['contract_target_override'])
                    self.assertTrue(all(q['observed_value'] is None and q['status']=='EVIDENCE_NOT_SUPPLIED' and q['action_state']=='RECOMMENDED_NOT_EXECUTED' for q in x['questions']))
                    n+=1
                for i,j in zip(a['questions'],b['questions']):
                    for k in ('id','metric_question','role_id','status','action_state'):self.assertEqual(i[k],j[k])
                a['period_facts']['metrics']['new_cases']=999
                self.assertNotEqual(self.f[cadence]['metrics']['new_cases'],999)
        self.assertEqual(n,60)

    def test_profile_mutations(self):
        def duplicate(p):p['profiles'][0]['items'][1]['id']=p['profiles'][0]['items'][0]['id']
        def missing(p):del p['profiles'][0]['items'][0]['label']['KO']
        def source(p):p['profiles'][0]['sources']=['INVENTED']
        def field(p):p['profiles'][0]['items'][0]['observed_value']=10
        def role(p):p['profiles'][0]['items'][0]['role_id']='unsafe role'
        def status(p):p['status']='HUMAN_APPROVED'
        def count(p):p['profiles'].pop()
        for change in (duplicate,missing,source,field,role,status,count):
            with self.subTest(change=change.__name__):
                p=copy.deepcopy(self.p);change(p)
                with self.assertRaises(ValueError):validate_profiles(p)

    def test_scope_mutations(self):
        f=self.f['monthly']
        for period,profile,lang,tenant in [
            (f,'OTHER','KO','EXAMPLE-B'),(f,'FINANCE','FR','EXAMPLE-B'),
            (f,'FINANCE','EN','OTHER'),({**f,'kind':'LIVE'},'FINANCE','EN','EXAMPLE-B'),
            ({**f,'coverage':'COMPLETE'},'FINANCE','EN','EXAMPLE-B'),
            ({**f,'review':'HUMAN_APPROVED'},'FINANCE','EN','EXAMPLE-B'),
            ({**f,'authorized_tenants':['EXAMPLE-B','OTHER']},'FINANCE','EN','EXAMPLE-B'),
            ({**f,'cadence':'hourly'},'FINANCE','EN','EXAMPLE-B')]:
            with self.assertRaises(ValueError):overlay(period,self.p,profile,lang,authorized_tenant=tenant)

    def test_changed_source(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'fixture.json';f.write_bytes(FIX.read_bytes()+b' ')
            with self.assertRaises(ValueError):load_fictional_periods(f)


if __name__=='__main__':unittest.main()
