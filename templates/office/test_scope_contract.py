"""Exercise strict scoped contract and legacy compatibility using fictional fixtures."""
import copy
import json
import unittest
from pathlib import Path
from scope_contract import validate_scope_contract, scoped_title, scoped_rows, scoped_action_lines

from build_mixed_fixture import build

ROOT = Path(__file__).resolve().parent
PACK = ROOT / 'WORKED_FEW_SHOT_CASES_01.json'
if not PACK.exists():
    PACK = ROOT.parents[1] / 'examples' / 'WORKED_FEW_SHOT_CASES_01.json'

class ScopeContractTests(unittest.TestCase):
    def setUp(self):
        self.l = build(json.loads(PACK.read_text(encoding='utf-8')))

    def test_positive(self):
        self.assertTrue(validate_scope_contract(self.l))
        l = self.l
        self.assertEqual(l['scope']['expected_total'],4)
        self.assertEqual(len(l['actions']),4)
        self.assertIn('Scoped compromise confirmed',scoped_title(l,'EN','fallback'))
        self.assertIn('일부 대상 침해 확인',scoped_title(l,'KO','fallback'))
        labels = {'completion':'Closure','escalation':'Escalate','ref':'Basis'}
        for lang in ('KO','EN'):
            for v in l['views'][lang].values():
                rows = scoped_rows(l,v,lambda *_: None)
                self.assertEqual(len(rows),4)
                self.assertIn('AL1 / HOST-A',rows[0])
                self.assertEqual(rows[0][3],'TP / SUCCESS_CONFIRMED / HIGH | F1-C1')
                self.assertIn('AL4 / UNASSESSED',rows[-1])
                for a in l['actions']:
                    lines=scoped_action_lines(l,v,a,lang,labels,lambda *_: None)
                    for key in ('id','role_id','target_id','priority'):
                        self.assertIn(a[key],lines[0])
                    self.assertIn(a['completion_id'],lines[2])
                    self.assertIn(a['escalation_id'],lines[3])
                    self.assertEqual(lines[1],a['localized'][lang]['instruction'])

    def test_legacy(self):
        l=copy.deepcopy(self.l)
        del l['scope_contract']
        self.assertFalse(validate_scope_contract(l))
        self.assertEqual(scoped_title(l,'KO','legacy'),'legacy')
        self.assertEqual(scoped_rows(l,{},lambda *_: 'legacy'),'legacy')
        self.assertEqual(scoped_action_lines(l,{}, {},'KO',{},lambda *_:'legacy'),'legacy')

    def test_mutations(self):
        def change_case_outcome(l):l['decisions'][0]['outcome']='SUCCESS_CONFIRMED'
        def change_case_verdict(l):l['decisions'][0]['verdict']='INCONCLUSIVE'
        def hide_effect(l):l['decisions'][0]['local_effect_decision_ids'].pop()
        def wrong_operation(l):l['decisions'][1]['operation_id']='WRONG-OP'
        def wrong_kind(l):l['claims'][0]['effect_kind']='BLOCKED_OBSERVED'
        def wrong_entity(l):l['observations'][1]['entity_id']='WEB-A'
        def fake_original(l):l['observations'][1]['source_type']='VENDOR_ASSERTION'
        def omit_claim(l):l['views']['KO']['customer']['claim_ids'].remove('F1-C1')
        def omit_rationale(l):l['views']['KO']['customer']['claim_ids'].remove('F3-C3')
        def omit_decision(l):l['views']['EN']['executive']['decision_ids'].remove('D-AL4')
        def wrong_priority(l):l['views']['KO']['customer']['priority_action_ids'].reverse()
        def override_role(l):l['views']['KO']['customer']['action_display']={'A-IR':{'owner':'OTHER'}}
        def wrong_instruction(l):l['views']['EN']['analyst']['action_text']['A-IR']='Different action'
        def wrong_criterion(l):l['actions'][0]['localized']['EN']['completion']='Different criterion'
        def duplicate_criterion(l):l['actions'][0]['completion_id']=l['actions'][1]['completion_id']
        def wrong_role(l):l['actions'][0]['role_id']='not a canonical ID'
        def wrong_target(l):l['actions'][0]['target_id']='MISSING'
        def omitted_action(l):l['views']['KO']['customer']['action_ids'].pop()
        def executed_action(l):l['actions'][0]['state']='EXECUTED'
        def wrong_contract(l):l['scope_contract']='2.0'
        def false_complete(l):l['scope']['status']='COMPLETE'
        mutations=[false_complete,change_case_outcome,change_case_verdict,hide_effect,wrong_operation,wrong_kind,wrong_entity,fake_original,omit_claim,omit_rationale,omit_decision,wrong_priority,override_role,wrong_instruction,wrong_criterion,duplicate_criterion,wrong_role,wrong_target,omitted_action,executed_action,wrong_contract]
        for mutate in mutations:
            with self.subTest(mutation=mutate.__name__):
                l=copy.deepcopy(self.l);mutate(l)
                with self.assertRaises(ValueError):validate_scope_contract(l)
        print(f'Mutation tests: {len(mutations)}/{len(mutations)} rejected')

if __name__=='__main__':unittest.main()
