"""Synthetic regression: timestamp hit is not a row-level verdict."""
import copy, unittest
from pathlib import Path
from select_simbian_evidence import select,stamp
from evaluate_simbian_evidence import evaluate
def mock(hunt,flags):
    submitted=set(hunt['submitted_timestamps'])
    hits=sum(stamp(f['value']) in submitted for f in flags['flags'])
    return {'coverage_score_per_run':hits/len(flags['flags']), 'n_flags_detected':hits}
class EvaluationTests(unittest.TestCase):
    def fixture(self):
        a=stamp('2026-01-01T00:00:01Z');b=stamp('2026-01-01T00:00:02Z');c=stamp('2026-01-01T00:00:03Z')
        source={'seed':1,'row_count':4,'timestamp_counts':{a:2,b:1,c:1},'categories':{'process':[{'row':1,'time':a,'channel':'Security','event_id':'4688'}]}}
        flags={'seed':1,'flags':[{'value':a,'relevance':1},{'value':a,'relevance':2},{'value':b,'relevance':1}]}
        return source,flags
    def test_coverage_not_row_accuracy(self):
        s,f=self.fixture();v=evaluate(s,f,mock)
        self.assertEqual((v['flag_entries'],v['unique_flag_timestamps'],v['ambiguous_flag_timestamps'],v['source_rows_at_flag_timestamps']),(3,2,1,3))
        self.assertEqual(v['all_source_timestamps']['publisher_coverage'],1)
        self.assertAlmostEqual(v['all_source_timestamps']['flag_timestamp_yield'],2/3)
        self.assertEqual(v['combined']['flagged_timestamps'],1)
        self.assertEqual(v['combined']['matched_flag_entries'],2)
        self.assertEqual(v['combined']['source_rows_at_hit_timestamps'],2)
        self.assertEqual(v['combined']['selected_rows'],1)
        self.assertEqual(v['combined']['flag_timestamp_coverage'],.5)
        self.assertEqual(v['excess_flags_at_repeated_timestamps'],1)
    def test_reject_invalid_references(self):
        s,f=self.fixture()
        for mutate in (lambda x:x.update(seed=2),lambda x:x.update(row_count=9),
                       lambda x:x['categories']['process'][0].update(time='2027-01-01T00:00:00.000000Z'),
                       lambda x:x['categories']['process'][0].update(row=0),
                       lambda x:x['categories']['process'][0].update(event_id='4624'),
                       lambda x:x['categories']['process'].append(copy.deepcopy(x['categories']['process'][0]))):
            x=copy.deepcopy(s);mutate(x)
            with self.assertRaises(ValueError):evaluate(x,f,mock)
    def test_clock_strictness(self):
        self.assertEqual(stamp('2026-01-01T09:00:01+09:00'),stamp('2026-01-01T00:00:01Z'))
        with self.assertRaises(ValueError):stamp('2026-01-01T00:00:01')
if __name__=='__main__':unittest.main()
