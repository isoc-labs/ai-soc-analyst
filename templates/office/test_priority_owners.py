"""Synthetic owner-display regressions; no tenant data."""
import unittest
from render_evidence import first_owner_line


class PriorityOwnerTests(unittest.TestCase):
    def test_multiple_and_duplicate_roles(self):
        ledger={'actions':[{'id':'A1','role_id':'SOC','priority':'P2'},
                           {'id':'A2','role_id':'DATA','priority':'P2'},
                           {'id':'A3','role_id':'SOC','priority':'P2'}]}
        view={'priority_action_ids':['A1','A2','A3']}
        self.assertEqual(first_owner_line(ledger,view,'EN'),'Priority action owners: SOC, DATA')
        self.assertEqual(first_owner_line(ledger,view,'KO'),'우선 권고 담당: SOC, DATA')
        view['priority_action_ids']=['A2']
        self.assertEqual(first_owner_line(ledger,view,'EN'),'Priority action owners: DATA')

    def test_long_roles_are_not_truncated(self):
        ledger={'actions':[{'id':'A1','role_id':'LONG_ROLE_'*20,'priority':'P1'}]}
        view={'priority_action_ids':['A1']}
        self.assertEqual(first_owner_line(ledger,view,'EN'),'Priority action owners: 1 role(s) (see action details)')
        self.assertEqual(first_owner_line(ledger,view,'KO'),'우선 권고 담당: 1개 역할 (조치 상세 참조)')


if __name__=='__main__':unittest.main()
