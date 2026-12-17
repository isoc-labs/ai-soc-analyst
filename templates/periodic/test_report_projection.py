"""Validate facts in generated Office output, not visual or human acceptance."""
import copy
import subprocess, sys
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
from render_periodic import load_fixture, content, make_doc, make_ppt, dashboard_snapshot_content, report_title, reader_focus, is_snapshot, verified_dashboard_png, capture_note, queue_snapshot_content
from period_intake import load_dashboard_snapshot, DASHBOARD_STAGES, QUEUE_SEVERITIES, QUEUE_REVIEW_FAMILIES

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
                    if style=='A':
                        _,question=reader_focus(c,'A')
                        self.assertIn(question,first)
                        self.assertNotIn(c['decision'],first)
                        followup='\n'.join(sh.text for sh in deck.slides[1].shapes if sh.has_text_frame)
                        self.assertIn(c['decision'],followup)
                        word='\n'.join(x.text for x in doc.paragraphs)
                        self.assertLess(word.index(question),word.index(c['summary']))
                        self.assertGreater(word.index(c['decision']),word.index(c['summary']))
                    elif style=='B':
                        self.assertIn(c['decision'],first)

    def test_snapshot_review_scope_and_effect_cue(self):
        d={'kind':'POC_DASHBOARD_RECEIPT','cadence':'daily','coverage':'PARTIAL',
           'intake_status':'STRUCTURAL_ONLY','filter_application':'UNVERIFIED',
           'authorized_tenants':['EXAMPLE-D'],'ui_date':'2026-01-02',
           'visible_query':'synthetic','source_digest':'a'*64,
           'capture':{'sha256':'b'*64,'observed_at':'2026-01-02T01:00:00+09:00'},
           'metrics':{'cases':{'total':5,'critical':1,'closed':0},
                      'alerts':{'total':9,'critical':2},
                      'stages':[dict(name=k,total=n,critical=c) for k,n,c in zip(DASHBOARD_STAGES,[2,2,2,1,2],[0,0,0,1,1])]}}
        groups={g:{k:0 for k in QUEUE_SEVERITIES} for g in QUEUE_REVIEW_FAMILIES}
        groups['credential']['High']=1;groups['transfer']['Low']=3
        q={'kind':'POC_QUEUE_RECEIPT','cadence':'monthly','coverage':'PARTIAL','intake_status':'STRUCTURAL_ONLY',
           'source_digest':'c'*64,'authorized_tenants':['EXAMPLE-D'],'start':'2026-01-01','end':'2026-02-01',
           'metrics':{'observed_open_queue':4,'severity':{'Critical':0,'High':1,'Medium':0,'Low':3},
                      'blank_verdict_count':4,'review_groups':groups}}
        for lang in ('EN','KO'):
            c=dashboard_snapshot_content(d,lang)
            self.assertIn('Screen all displayed cases' if lang=='EN' else '표시 Case 전수 검토',c['decision'])
            self.assertIn('Exfiltration & Impact label: 2 (1 Critical)' if lang=='EN' else 'Exfiltration & Impact 표시 2건(Critical 1건)',c['summary'])
            self.assertIn('effect unverified' if lang=='EN' else '실제 결과 미확인',c['summary'])
            self.assertIn('original records' if lang=='EN' else '원본 전송·영향 기록',c['action'])
            self.assertIn('suspected material harm' if lang=='EN' else '피해 의심',c['closure'])
            self.assertEqual(c['values'],[5,1,0,9,2])
            zero=copy.deepcopy(d)
            zero['metrics']['stages'][-1].update(total=0,critical=0)
            zero['metrics']['alerts'].update(total=7,critical=1)
            z=dashboard_snapshot_content(zero,lang)
            self.assertIn('Exfiltration & Impact label: 0 (0 Critical)' if lang=='EN' else 'Exfiltration & Impact 표시 0건(Critical 0건)',z['summary'])
            self.assertIn('effect unverified' if lang=='EN' else '실제 결과 미확인',z['summary'])
            self.assertNotIn('transfer/impact' if lang=='EN' else '전송·영향',z['action'])
            m=queue_snapshot_content(q,lang)
            self.assertIn('Screen all 4 visible IDs' if lang=='EN' else '조회 ID 4건 전수 검토',m['decision'])
            self.assertIn('including lower severity' if lang=='EN' else '낮은 심각도를 포함',m['action'])
            self.assertEqual(m['values'],[0,1,0,3])
            self.assertEqual(sum(r[1] for r in m['review_rows']),4)
            # The two languages/reader decisions do not change observed queue facts.
            with tempfile.TemporaryDirectory() as td:
                root=Path(td);master=Presentation()
                master.slide_width=Inches(13.333);master.slide_height=Inches(7.5)
                next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
                template=root/'master.pptx';master.save(template)
                logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
                for style in 'ABC':
                    w=root/f'{style}.docx';p=root/f'{style}.pptx'
                    make_doc(m,lang,logo.getvalue(),w,style)
                    make_ppt(m,template,p,style)
                    doc=Document(w);deck=Presentation(p)
                    first='\n'.join(sh.text for sh in deck.slides[0].shapes if sh.has_text_frame)
                    followup='\n'.join(sh.text for sl in list(deck.slides)[1:] for sh in sl.shapes if sh.has_text_frame)
                    word='\n'.join(x.text for x in doc.paragraphs)
                    self.assertIn(m['summary'],first)
                    self.assertEqual([int(row.cells[1].text) for row in doc.tables[0].rows[1:]],m['values'])
                    if style=='A':
                        _,question=reader_focus(m,'A')
                        self.assertIn(question,first)
                        self.assertNotIn(m['decision'],first)
                        self.assertIn(m['decision'],followup)
                        self.assertLess(word.index(question),word.index(m['summary']))
                        self.assertGreater(word.index(m['decision']),word.index(m['summary']))
                    elif style=='B':self.assertIn(m['decision'],first)
                    else:
                        _,question=reader_focus(m,'C')
                        self.assertIn(question,first)
                        self.assertLess(word.index(m['decision']),word.index(m['summary']))
                        self.assertLess(word.index(m['owner']),word.index(m['summary']))
                        dp=next(p for p in doc.paragraphs if p.text==m['decision'])
                        self.assertTrue(dp.paragraph_format.keep_with_next)
                    source_shapes=[sh for sl in deck.slides for sh in sl.shapes if sh.has_text_frame and sh.text==m['source']]
                    self.assertTrue(any(r.font.size.pt>=12 for sh in source_shapes for p in sh.text_frame.paragraphs for r in p.runs if r.font.size))

    def test_queue_cadence_specific_followup_preserves_counts(self):
        from render_periodic import methodology
        groups={g:{k:0 for k in QUEUE_SEVERITIES} for g in QUEUE_REVIEW_FAMILIES}
        groups['credential']['High']=1
        base={'kind':'POC_QUEUE_RECEIPT','coverage':'PARTIAL','intake_status':'STRUCTURAL_ONLY',
              'source_digest':'c'*64,'authorized_tenants':['EXAMPLE-D'],
              'metrics':{'observed_open_queue':1,'severity':{'Critical':0,'High':1,'Medium':0,'Low':0},
                         'blank_verdict_count':1,'review_groups':groups}}
        for cadence,start,end,phrases in (
                ('daily','2026-01-01','2026-01-02',('next-shift','다음 교대')),
                ('weekly','2026-01-05','2026-01-12',('before staffing changes','인력 조정 전')),
                ('monthly','2026-01-01','2026-02-01',('creation/closure clocks','생성/종결 시각'))):
            d=dict(base,cadence=cadence,start=start,end=end)
            for lang,phrase in zip(('EN','KO'),phrases):
                c=queue_snapshot_content(d,lang)
                self.assertIn(phrase,c['action'])
                self.assertEqual(c['values'],[0,1,0,0])
                self.assertIn('Created At',methodology(c)[1])
                self.assertIn('unverified' if lang=='EN' else '미검증',c['limits'])
        d=dict(base,cadence='monthly',start='2026-01-01',end='2026-02-01',
               recheck={'source_digest':'d'*64,'displayed_total':0,'status':'DISPLAY_COUNT_CHANGED'})
        for lang in ('EN','KO'):
            c=queue_snapshot_content(d,lang)
            self.assertIn('Created At',c['action'])
            self.assertEqual(c['values'],[0,1,0,0])
            self.assertIn('trend' if lang=='EN' else '추세',c['decision'])

    def test_dashboard_capture_original_bytes_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); png=root/'original.png'
            Image.new('RGB',(1600,900),'white').save(png)
            raw=png.read_bytes();sha=hashlib.sha256(raw).hexdigest()
            d={'kind':'POC_DASHBOARD_RECEIPT','capture':{'sha256':sha}}
            self.assertEqual(verified_dashboard_png(png,d),(raw,(1600,900)))
            for bad in ({'kind':'OTHER','capture':{'sha256':sha}},
                        {'kind':'POC_DASHBOARD_RECEIPT','capture':{'sha256':'0'*64}}):
                with self.assertRaises(ValueError):verified_dashboard_png(png,bad)
            jpeg=root/'not.png';Image.new('RGB',(100,100),'white').save(jpeg,format='JPEG')
            with self.assertRaises(ValueError):
                verified_dashboard_png(jpeg,{'kind':d['kind'],'capture':{'sha256':hashlib.sha256(jpeg.read_bytes()).hexdigest()}})
            broken=root/'broken.png';broken.write_bytes(raw[:40])
            with self.assertRaises((ValueError,OSError,SyntaxError)):
                verified_dashboard_png(broken,{'kind':d['kind'],'capture':{'sha256':hashlib.sha256(broken.read_bytes()).hexdigest()}})
            receipt={'version':'1.0','site':'poc-apac.stellarcyber.cloud',
              'scope':{'tenant':'EXAMPLE-D','ui_date':'2026-01-02','time_type':'daily','timezone':'Asia/Seoul','visible_query':'synthetic query','filter_application':'UNVERIFIED'},
              'capture':{'sha256':sha,'observed_at':'2026-01-03T01:00:00+09:00','verification':'AUTHOR_RETAINED_PNG_HASH'},
              'metrics':{'cases':{'total':1,'critical':1,'closed':0},'alerts':{'total':1,'critical':1},'users':{'total':0,'risky':0},'assets':{'total':0,'risky':0},
              'stages':[dict(name=k,total=int(i==0),critical=int(i==0)) for i,k in enumerate(DASHBOARD_STAGES)]}}
            source=root/'receipt.json';source.write_text(json.dumps(receipt))
            master=Presentation();master.slide_width=Inches(13.333);master.slide_height=Inches(7.5)
            next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
            template=root/'neutral.pptx';master.save(template)
            logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
            logos=root/'logos.zip'
            with zipfile.ZipFile(logos,'w') as z:z.writestr('SC_Horizontal_full-color-black.png',logo.getvalue())
            def run(out,*flags):
                return subprocess.run([sys.executable,str(ROOT/'render_periodic.py'),str(source),str(template),str(logos),str(out),*flags],capture_output=True)
            flags=['--dashboard-snapshot-sha256',hashlib.sha256(source.read_bytes()).hexdigest(),'--tenant','EXAMPLE-D']
            for style in ('A','B','C'):
                out=root/style
                result=run(out,*flags,'--style',style,'--dashboard-capture',str(png))
                self.assertEqual(result.returncode,0,result.stderr.decode())
                for lang in ('KO','EN'):
                    w=out/f'daily_{lang}.docx';q=out/f'daily_{lang}.pptx'
                    for f in (w,q):
                        with zipfile.ZipFile(f) as z:
                            self.assertEqual(any(z.read(n)==raw for n in z.namelist() if '/media/' in n),style!='A')
                    deck=Presentation(q)
                    for sl in deck.slides:
                        for sh in sl.shapes:
                            self.assertGreaterEqual(sh.left,0);self.assertGreaterEqual(sh.top,0)
                            self.assertLessEqual(sh.left+sh.width,deck.slide_width+100)
                            self.assertLessEqual(sh.top+sh.height,int(7.041*914400))
                    self.assertEqual([int(row.cells[1].text) for row in Document(w).tables[0].rows[1:]],[1,1,0,1,1])
            missing=root/'missing'
            self.assertEqual(run(missing,*flags).returncode,0)
            for lang in ('KO','EN'):
                c=dashboard_snapshot_content(load_dashboard_snapshot(source,flags[1],'EXAMPLE-D'),lang)
                note=capture_note(c,'B')
                self.assertIn(note,' '.join(x.text for x in Document(missing/f'daily_{lang}.docx').paragraphs))
                self.assertIn(note,' '.join(sh.text for sl in Presentation(missing/f'daily_{lang}.pptx').slides for sh in sl.shapes if sh.has_text_frame))
            for i,badflags in enumerate([['--dashboard-capture',str(png)],flags+['--dashboard-capture',str(jpeg)],flags+['--dashboard-capture',str(root/'absent.png')]]):
                out=root/f'bad{i}';self.assertNotEqual(run(out,*badflags).returncode,0);self.assertFalse(out.exists())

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
