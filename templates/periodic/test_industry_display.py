"""Display-state and translation coverage regression for the industry appendix."""
import copy
import unittest
from pathlib import Path
from industry_profiles import load_profiles, select_industry, display, role_text, audit_text, PROFILE_LABELS, ROLE_LABELS
from render_periodic import load_fixture
ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/'ROLLUP_VALIDATED_RESULTS.json'
if not FIXTURE.exists():FIXTURE=ROOT.parents[1]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'

class IndustryDisplayTests(unittest.TestCase):
    def setUp(self):
        self.profiles=load_profiles(ROOT/'industry_profiles.json')
        self.data=load_fixture(FIXTURE)['monthly']

    def test_bilingual_roles_and_status(self):
        self.assertEqual(set(PROFILE_LABELS),{p['id'] for p in self.profiles['profiles']})
        self.assertEqual(set(ROLE_LABELS),{q['role_id'] for p in self.profiles['profiles'] for q in p['items']})
        for profile in self.profiles['profiles']:
            for lang in ('KO','EN'):
                v=select_industry(self.data,self.profiles,profile['id'],lang)
                old=copy.deepcopy(v)
                title,status=display(v,lang)
                self.assertIn(PROFILE_LABELS[profile['id']][lang=='EN'],title)
                self.assertIn('근거 미제공' if lang=='KO' else 'evidence not supplied',status)
                self.assertIn('권고 미실행' if lang=='KO' else 'recommendations not executed',status)
                audit=audit_text(v,lang)
                for q in v['questions']:
                    self.assertIn(ROLE_LABELS[q['role_id']][lang=='EN'],role_text(q,lang))
                    self.assertIn(q['id']+'='+q['role_id'],audit)
                    self.assertNotIn(q['role_id'],role_text(q,lang))
                self.assertIn('EVIDENCE_NOT_SUPPLIED / RECOMMENDED_NOT_EXECUTED',audit)
                self.assertEqual(v,old)

    def test_invalid_display_state(self):
        base=select_industry(self.data,self.profiles,'HEALTHCARE','KO')
        for key,value in [('language','EN'),('review','APPROVED'),('compliance_assessment','COMPLIANT'),('contract_target_override',0.95)]:
            with self.subTest(key=key):
                v=copy.deepcopy(base);v[key]=value
                with self.assertRaises(ValueError):display(v,'KO')
        for key,value in [('status','VERIFIED'),('observed_value',1),('action_state','EXECUTED'),('role_id','UNKNOWN')]:
            with self.subTest(key=key):
                v=copy.deepcopy(base);v['questions'][0][key]=value
                with self.assertRaises(ValueError):display(v,'KO')

if __name__=='__main__':unittest.main()
