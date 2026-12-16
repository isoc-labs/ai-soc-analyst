"""Validate facts in generated Office output, not visual or human acceptance."""
import copy
import json,hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from docx import Document
from pptx import Presentation
from pptx.util import Inches
from render_periodic import load_fixture, content, make_doc, make_ppt, dashboard_snapshot_content, report_title, is_snapshot
from period_intake import load_dashboard_snapshot, DASHBOARD_STAGES

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT.parents[1]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'

class ReportProjectionTests(unittest.TestCase):
    def setUp(self):
        self.data=load_fixture(FIXTURE)
    def test_invalid_counts_scope_and_ratios(self):
        changes=[
            ('ending_open',9),('new_cases',True),('reopen_transitions',-1),
            ('distinct_closed_cases',23),('confirmed_compromise',0),
            ('sla.due',12),('sla.evaluable',12),('sla.met',11),
            ('sla.unknown',0),('sla.ratio',0.99),('sla.evaluation_coverage',1),
            ('sla.target',0.95),('sla.ratio',True),
        ]
        for key,value in changes:
            d=copy.deepcopy(self.data['monthly'])
            target=d['metrics']
            if key.startswith('sla.'):target=target['sla'];key=key[4:]
            target[key]=value
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                content('monthly',d,'EN')
        for key,value in [('kind','LIVE'),('coverage','COMPLETE'),('review','HUMAN_APPROVED'),('authorized_tenants',['OTHER']),('cadence','weekly'),('end','2026-05-01T00:00:00Z')]:
            d=copy.deepcopy(self.data['monthly']);d[key]=value
            with self.subTest(key=key), self.assertRaises(ValueError):
                content('monthly',d,'KO')
    def test_null_denominator(self):
        d=copy.deepcopy(self.data['monthly'])
        d['metrics']['sla'].update(due=0,evaluable=0,met=0,unknown=0,ratio=None,evaluation_coverage=None)
        for lang in ('KO','EN'):
            c=content('monthly',d,lang)
            self.assertEqual(c['sla_rows'][5][1],c['sla_rows'][6][1])
            self.assertIn('평가 불가' if lang=='KO' else 'Not assessable',c['sla'])
        d['metrics']['sla']['ratio']=0
        with self.assertRaises(ValueError):content('monthly',d,'EN')
    def test_monthly_decision_and_exception_distinction(self):
        d=self.data['monthly'];en=content('monthly',d,'EN');ko=content('monthly',d,'KO')
        self.assertIn('not met 1; unknown 1/11',en['sla'])
        self.assertIn('미충족 1건, 미평가 1/11건',ko['sla'])
        self.assertIn('unmet (1) and unevaluated (1)',en['action'])
        self.assertIn('미충족 1건과 미평가 1건',ko['action'])
        self.assertIn('defer contractual judgment',en['decision'])
        self.assertIn('계약 준수 판정은 유보',ko['decision'])
        self.assertIn('Proposed:',en['due'])
        self.assertIn('No action executed',en['closure'])
        self.assertIn('조치 미실행',ko['closure'])
        self.assertIn('not a measure of threat reduction',en['summary'])
        no_due=copy.deepcopy(d)
        no_due['metrics']['sla'].update(due=0,evaluable=0,met=0,unknown=0,ratio=None,evaluation_coverage=None)
        c=content('monthly',no_due,'EN')
        self.assertNotIn('exceptions need review',c['headline'])
        self.assertIn('Not assessable',c['sla'])
    def test_nonmonthly_decision_specificity_and_exception_accounting(self):
        expected={
            'daily':('next shift','교대','urgent harm','긴급 피해'),
            'weekly':('staffing','체류','age buckets','체류 구간'),
            'quarterly':('control evidence','통제 효과','residual risk','잔여 위험'),
            'halfYear':('capacity evidence','운영 용량','capacity approval','용량 승인'),
            'annualRolling':('investment conclusions','투자 판단','ROI claims','ROI 판단')}
        for k,(en_dec,ko_head,en_close,ko_close) in expected.items():
            d=self.data[k];s=d['metrics']['sla']
            en=content(k,d,'EN');ko=content(k,d,'KO')
            self.assertIn(en_dec,en['decision'])
            self.assertIn(ko_head,ko['headline']+' '+ko['decision'])
            self.assertIn(en_close,en['closure']);self.assertIn(ko_close,ko['closure'])
            self.assertIn(f"not met {s['evaluable']-s['met']}; unknown {s['unknown']}/{s['due']}",en['sla'])
            self.assertIn(f"미충족 {s['evaluable']-s['met']}건, 미평가 {s['unknown']}/{s['due']}건",ko['sla'])
            self.assertIn('not proof of reduced risk',en['summary'])
            self.assertIn('위험 감소의 증거가 아닙니다',ko['summary'])
            self.assertIn('Proposed:',en['due']);self.assertIn('제안:',ko['due'])
            self.assertIn('No action executed.',en['closure']);self.assertIn('조치 미실행.',ko['closure'])
            self.assertIn('Contract target not supplied.',en['sla'])
            zero=copy.deepcopy(d);zero['metrics']['sla'].update(due=0,evaluable=0,met=0,unknown=0,ratio=None,evaluation_coverage=None)
            for lang in ('KO','EN'):
                c=content(k,zero,lang)
                self.assertIn('Not assessable' if lang=='EN' else '평가 불가',c['sla'])
    def test_dashboard_snapshot_preserves_distinct_populations(self):
        p={'version':'1.0','site':'poc-apac.stellarcyber.cloud',
           'scope':{'tenant':'EXAMPLE-D','ui_date':'2026-01-02','time_type':'daily','timezone':'Asia/Seoul',
                    'visible_query':'synthetic scoped query','filter_application':'UNVERIFIED'},
           'capture':{'sha256':'a'*64,'observed_at':'2026-01-03T01:00:00+09:00','verification':'AUTHOR_RETAINED_PNG_HASH'},
           'metrics':{'cases':{'total':4,'critical':1,'closed':2},'alerts':{'total':11,'critical':2},
                      'users':{'total':0,'risky':0},'assets':{'total':0,'risky':0},
                      'stages':[dict(name=k,total=n,critical=c) for k,n,c in zip(DASHBOARD_STAGES,[1,2,3,4,1],[0,0,1,1,0])]}}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'receipt.json'
            def load(x,tenant='EXAMPLE-D'):
                raw=json.dumps(x).encode();source.write_bytes(raw)
                return load_dashboard_snapshot(source,hashlib.sha256(raw).hexdigest(),tenant)
            d=load(p)
            for lang in ('KO','EN'):
                c=dashboard_snapshot_content(d,lang)
                self.assertTrue(is_snapshot(c))
                self.assertEqual(c['values'],[4,1,2,11,2])
                self.assertEqual(c['sla_rows'],[])
                self.assertIn('snapshot' if lang=='EN' else '스냅샷',report_title(c,'B'))
                self.assertIn('not' if lang=='EN' else '아닙니다',c['limits'])
                self.assertIn(p['scope']['visible_query'],c['dashboard_method'][1])
                self.assertIn(p['capture']['sha256'],c['dashboard_method'][3])
            mutants=[
                lambda x:x['scope'].update(filter_application='VERIFIED'),
                lambda x:x['scope'].update(time_type='monthly'),
                lambda x:x['metrics']['alerts'].update(total=12),
                lambda x:x['metrics']['cases'].update(critical=5),
                lambda x:x['metrics']['users'].update(risky=1),
                lambda x:x['metrics']['stages'][0].update(critical=True),
                lambda x:x['metrics']['stages'][0].update(name='other'),
                lambda x:x['metrics'].update(new_cases=4),
                lambda x:x['capture'].update(sha256='no'),
            ]
            for f in mutants:
                bad=copy.deepcopy(p);f(bad)
                with self.assertRaises(ValueError):load(bad)
            with self.assertRaises(ValueError):load(p,'OTHER')
            load(p)
            with self.assertRaises(ValueError):load_dashboard_snapshot(source,'b'*64,'EXAMPLE-D')
            master=Presentation();master.slide_width=Inches(13.333);master.slide_height=Inches(7.5)
            next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
            template=root/'neutral.pptx';master.save(template)
            logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
            for lang in ('KO','EN'):
                c=dashboard_snapshot_content(d,lang)
                for style in ('A','B','C'):
                    w=root/f'{style}_{lang}.docx';q=root/f'{style}_{lang}.pptx'
                    make_doc(c,lang,logo.getvalue(),w,style);make_ppt(c,template,q,style)
                    doc=Document(w);deck=Presentation(q)
                    self.assertEqual(len(doc.tables),1)
                    self.assertEqual([int(row.cells[1].text) for row in doc.tables[0].rows[1:]],c['values'])
                    self.assertFalse(any(sh.has_chart for sl in deck.slides for sh in sl.shapes))
                    tables=[sh.table for sl in deck.slides for sh in sl.shapes if sh.has_table]
                    self.assertEqual(len(tables),1)
                    self.assertEqual([int(tables[0].cell(i,1).text) for i in range(1,6)],c['values'])
                    first='\n'.join(sh.text for sh in deck.slides[0].shapes if sh.has_text_frame)
                    self.assertIn(c['status'],first)

    def test_all_six_periods_exact_tables_and_chart(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=Presentation();p.slide_width=Inches(13.333);p.slide_height=Inches(7.5)
            next(x for x in p.slide_layouts if x.name=='Blank').name='SC Blank'
            template=root/'neutral.pptx';p.save(template)
            b=io.BytesIO();Image.new('RGB',(400,100),'white').save(b,format='PNG')
            for k,d in self.data.items():
                m=d['metrics'];s=m['sla']
                expected=[m[x] for x in ('opening_open','new_cases','reopen_transitions','close_transitions','ending_open')]
                expected_sla=[s['due'],s['evaluable'],s['met'],s['evaluable']-s['met'],s['unknown'],f"{s['ratio']:.1%}",f"{s['evaluation_coverage']:.1%}"]
                for lang in ('KO','EN'):
                    with self.subTest(cadence=k,language=lang):
                        c=content(k,d,lang);w=root/f'{k}_{lang}.docx';q=root/f'{k}_{lang}.pptx'
                        make_doc(c,lang,b.getvalue(),w);make_ppt(c,template,q)
                        doc=Document(w);deck=Presentation(q)
                        self.assertEqual(len(doc.tables),2);self.assertEqual(len(deck.slides),3)
                        self.assertEqual([int(row.cells[1].text) for row in doc.tables[0].rows[1:]],expected)
                        self.assertEqual([row.cells[1].text for row in doc.tables[1].rows[1:8]],list(map(str,expected_sla)))
                        chart=[x.chart for sl in deck.slides for x in sl.shapes if x.has_chart]
                        self.assertEqual(len(chart),1);self.assertEqual(list(chart[0].series[0].values),expected)
                        tables=[x.table for sl in deck.slides for x in sl.shapes if x.has_table]
                        self.assertEqual(len(tables),2)
                        self.assertEqual([int(tables[0].cell(i,1).text) for i in range(1,6)],expected)
                        self.assertEqual([tables[1].cell(i,1).text for i in range(1,8)],list(map(str,expected_sla)))
                        first='\n'.join(x.text for x in deck.slides[0].shapes if x.has_text_frame)
                        for token in (c['scope'],c['status'],c['owner'],c['decision']):
                            self.assertIn(token,first)
                        for file in (w,q):
                            with zipfile.ZipFile(file) as z:self.assertIsNone(z.testzip())
if __name__=='__main__':unittest.main()
