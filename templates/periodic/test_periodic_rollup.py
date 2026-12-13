"""Standalone regression for the fictional periodic rollup contract."""
import copy
import json
from pathlib import Path
import unittest
from periodic_rollup import decode_fixture, metrics, rollup, view, PERSONAS, CADENCES, FIELDS

ROOT=Path(__file__).resolve().parent
F=ROOT/'ROLLUP_FIXTURE.json'
if not F.exists():
    F=ROOT.parents[1]/'examples/periodic/ROLLUP_FIXTURE.json'


class PeriodicTests(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads(F.read_text())
        self.periods=decode_fixture(self.fixture)
        self.a=self.periods['monthly']
        self.b=copy.deepcopy(self.a)
        self.b['tenant']='EXAMPLE-C'
        self.b['counts']={'opening':5,'new':4,'reopened':0,'closeTransitions':2,'ending':7,'evaluable':2,'met':1,'unknown':3}

    def test_six_periods_all_personas(self):
        for cadence in CADENCES:
            for persona in PERSONAS:
                with self.subTest(cadence=cadence,persona=persona):
                    x=view([self.periods[cadence]],['EXAMPLE-B'],persona,cadence)
                    self.assertEqual(x['metrics']['new_cases'],self.fixture['periods'][cadence]['new'])
                    self.assertEqual(x['metrics']['ending_open'],8)
                    self.assertEqual(x['coverage'],'PARTIAL')
                    self.assertIsNone(x['metrics']['confirmed_compromise'])
                    self.assertIsNone(x['metrics']['distinct_closed_cases'])
                    self.assertIsNone(x['metrics']['sla']['target'])

    def test_authorized_tenant_projection(self):
        x=view([self.a,self.b],['EXAMPLE-B'],'mssp_customer','monthly')
        self.assertEqual(x['metrics']['new_cases'],22)
        self.assertNotIn('EXAMPLE-C',json.dumps(x))
        y=view([self.a,self.b],['EXAMPLE-B','EXAMPLE-C'],'mssp_operations','monthly')
        self.assertEqual(y['metrics']['new_cases'],26)
        self.assertEqual(y['metrics']['ending_open'],15)
        self.assertEqual(y['metrics']['sla']['met'],10)
        self.assertEqual(y['metrics']['sla']['evaluable'],12)
        self.assertEqual(y['metrics']['sla']['unknown'],4)
        self.assertAlmostEqual(y['metrics']['sla']['ratio'],10/12)
        self.assertNotAlmostEqual(y['metrics']['sla']['ratio'],(.9+.5)/2)

    def test_null_denominator(self):
        z={k:0 for k in FIELDS}
        self.assertIsNone(metrics(z)['sla']['ratio'])
        self.assertIsNone(metrics(z)['sla']['evaluation_coverage'])
        z['unknown']=3
        self.assertIsNone(metrics(z)['sla']['ratio'])
        self.assertEqual(metrics(z)['sla']['evaluation_coverage'],0)

    def test_fixture_mutations(self):
        mutations=[
            ('negative',lambda f:f['monthly'][0].__setitem__(2,-1)),
            ('boolean',lambda f:f['monthly'][0].__setitem__(3,False)),
            ('stock mismatch',lambda f:f['monthly'][0].__setitem__(5,99)),
            ('sla excess',lambda f:f['monthly'][0].__setitem__(7,99)),
            ('missing month',lambda f:f['monthly'].pop(4)),
            ('overlap month',lambda f:f['monthly'][1].__setitem__(0,'2025-07')),
            ('missing segment',lambda f:f['segments'].pop()),
            ('nested mismatch',lambda f:(f['segments'][0].__setitem__(6,8),f['segments'][0].__setitem__(7,7))),
            ('expected total',lambda f:f['periods']['daily'].__setitem__('new',9)),
            ('untrusted tenant',lambda f:f.__setitem__('tenant','OTHER')),
            ('unknown timezone',lambda f:f.__setitem__('timezone','local')),
            ('nonfictional',lambda f:f.__setitem__('kind','LIVE')),
        ]
        for name,change in mutations:
            with self.subTest(name=name):
                f=copy.deepcopy(self.fixture);change(f)
                with self.assertRaises(ValueError):decode_fixture(f)

    def test_scope_mutations(self):
        a,b=self.a,self.b
        cases=[
            ([a,b],['EXAMPLE-B','EXAMPLE-C'],'mssp_customer','monthly'),
            ([a,b],['EXAMPLE-B','EXAMPLE-C'],'board','monthly'),
            ([a],['OTHER'],'mssp_customer','monthly'),
            ([a,a],['EXAMPLE-B'],'mssp_customer','monthly'),
            ([a],[],'mssp_customer','monthly'),
            ([a],['EXAMPLE-B','EXAMPLE-B'],'mssp_operations','monthly'),
            ([a],['EXAMPLE-B'],'invalid','monthly'),
            ([a],['EXAMPLE-B'],'analyst','hourly'),
            ([a],['EXAMPLE-B'],'analyst','daily'),
            ([a,{**b,'cadence':'weekly'}],['EXAMPLE-B','EXAMPLE-C'],'mssp_operations','monthly'),
            ([a,{**b,'start':'2026-06-02T00:00:00Z'}],['EXAMPLE-B','EXAMPLE-C'],'mssp_operations','monthly'),
            ([{**a,'coverage':'COMPLETE'}],['EXAMPLE-B'],'analyst','monthly'),
            ([{**a,'case_inventory_verified':True}],['EXAMPLE-B'],'analyst','monthly'),
            ([{**a,'source_receipt':'LIVE'}],['EXAMPLE-B'],'analyst','monthly'),
        ]
        for i,args in enumerate(cases):
            with self.subTest(i=i):
                with self.assertRaises(ValueError):view(*args)

    def test_rollup_boundary_mutations(self):
        a=copy.deepcopy(self.a)
        a['end']='2026-06-30T00:00:00Z'
        with self.assertRaises(ValueError):rollup([a],a['tenant'],a['start'],'2026-07-01T00:00:00Z')
        with self.assertRaises(ValueError):rollup([self.a],self.b['tenant'],self.a['start'],self.a['end'])
        with self.assertRaises(ValueError):rollup([self.a,self.a],self.a['tenant'],self.a['start'],self.a['end'])


if __name__=='__main__':unittest.main()
