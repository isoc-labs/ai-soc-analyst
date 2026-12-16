"""Synthetic intake regressions, not actual tenant evidence."""
import copy, hashlib, json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from docx import Document
from pptx import Presentation
from pptx.util import Inches
from PIL import Image
import io
from period_intake import load_intake, strict_json, load_open_queue_snapshot
from render_periodic import intake_content, queue_snapshot_content

class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.evidence=self.root/'evidence';self.evidence.mkdir()
        self.src=self.root/'input.json'
        self.tenant='SYNTHETIC-TEST'
        start='2026-06-30T15:00:00.000Z';end='2026-07-01T15:00:00.000Z'
        refs=[]
        for id in ('B','C','Q','OPEN','TRANS','END'):
            name=id+'.txt';b=('Fictional evidence '+id).encode();(self.evidence/name).write_bytes(b)
            refs.append({'id':id,'file':name,'sha256':hashlib.sha256(b).hexdigest()})
        row=lambda id,state,ref:{'case_id':id,'tenant':self.tenant,'source_ref':ref,**({'state':state} if state else {})}
        def tr(e,c,t,op):return {**row(c,None,'TRANS'),'event_id':e,'at':t,'operation':op}
        def inv(name,ref,rows):
            return {'receipt_ref':ref,'tenant':self.tenant,'start':start,'end':end,'basis':name,'expected_count':len(rows),'records':rows}
        self.pkg={'version':'1.0','site':'poc-apac.stellarcyber.cloud','kind':'DEMO',
                  'receipt':{'tenant':self.tenant,'appliedTenant':self.tenant,'authorizationVerified':True,'mode':'absolute','renderState':'READY',
                             'boundarySemantics':'START_INCLUSIVE_END_EXCLUSIVE','boundaryEvidenceRef':'B','clockBasis':'lifecycle_transition',
                             'clockEvidenceRef':'C','queryReceiptRef':'Q','cadence':'daily','timezone':'Asia/Seoul',
                             'start':start,'end':end,'appliedStart':start,'appliedEnd':end,'asOf':end,'observedAt':'2026-07-01T15:01:00.000Z'},
                  'sources':refs,
                  'opening':inv('STATE_IMMEDIATELY_BEFORE_START','OPEN',[row('A','OPEN','OPEN'),row('B','CLOSED','OPEN')]),
                  'transitions':inv('START_INCLUSIVE_END_EXCLUSIVE','TRANS',[tr('T1','A',start,'CLOSE'),tr('T2','B','2026-07-01T00:00:00.000Z','REOPEN'),tr('T3','C','2026-07-01T01:00:00.000Z','CREATE'),tr('T4','B','2026-07-01T02:00:00.000Z','CLOSE')]),
                  'ending':inv('STATE_IMMEDIATELY_BEFORE_END','END',[row('C',None,'END')])}
    def save(self,p):
        b=json.dumps(p).encode();self.src.write_bytes(b);return hashlib.sha256(b).hexdigest()
    def check(self,p=None):
        p=self.pkg if p is None else p
        return load_intake(self.src,self.save(p),self.tenant,self.evidence)
    def test_replay_and_no_sla_inference(self):
        d=self.check();self.assertEqual(d['metrics'],{'opening_open':1,'new_cases':1,'reopen_transitions':1,'close_transitions':2,'ending_open':1,'sla':None})
        self.assertEqual(d['coverage'],'PARTIAL');self.assertFalse(d['case_inventory_verified'])
        for lang in ('KO','EN'):
            c=intake_content(d,lang);self.assertEqual(c['values'],[1,1,1,2,1]);self.assertTrue(all(v==('미제공 / 평가하지 않음' if lang=='KO' else 'Not supplied / not assessed') for _,v in c['sla_rows']))
    def test_mutations(self):
        changes=[
            lambda p:p.update(site='aio.isoc.ooo'),
            lambda p:p['receipt'].update(mode='relative'),
            lambda p:p['receipt'].update(renderState='LOADING'),
            lambda p:p['receipt'].update(clockBasis='case_created'),
            lambda p:p['receipt'].update(authorizationVerified=False),
            lambda p:p['receipt'].update(appliedTenant='OTHER'),
            lambda p:p['receipt'].update(queryReceiptRef='UNAVAILABLE'),
            lambda p:p['opening'].update(expected_count=9),
            lambda p:p['opening'].update(basis='AFTER_START'),
            lambda p:p['ending'].update(end='2026-07-01T00:00:00.000Z'),
            lambda p:p['opening']['records'][0].update(tenant='OTHER'),
            lambda p:p['transitions']['records'][1].update(event_id='T1'),
            lambda p:p['transitions']['records'][1].update(case_id='UNKNOWN'),
            lambda p:p['transitions']['records'][0].update(operation='REOPEN'),
            lambda p:p['transitions']['records'][0].update(at=p['receipt']['end']),
            lambda p:p['transitions']['records'][1].update(at='2026-06-30T14:00:00.000Z'),
            lambda p:p['transitions']['records'].reverse(),
            lambda p:p['ending']['records'][0].update(case_id='WRONG'),
            lambda p:p['sources'][0].update(file='../input.json'),
            lambda p:p['sources'][0].update(sha256='0'*64),
            lambda p:p['transitions']['records'][0].update(source_ref='ABSENT'),
            lambda p:p.update(sla={'due':0}),
        ]
        for i,change in enumerate(changes):
            p=copy.deepcopy(self.pkg);change(p)
            with self.subTest(i=i),self.assertRaises(ValueError):self.check(p)
    def rolling_package(self):
        p=copy.deepcopy(self.pkg)
        start,end='2025-11-30T15:00:00.000Z','2026-11-30T15:00:00.000Z'
        p['receipt'].update(cadence='annualRolling',windowBasis='ROLLING_12_COMPLETE_MONTHS',start=start,end=end,appliedStart=start,appliedEnd=end,asOf=end,observedAt='2026-12-01T00:00:00.000Z')
        for key in ('opening','transitions','ending'):p[key].update(start=start,end=end)
        p['transitions']['records'][0]['at']=start
        return p
    def test_rolling_annual_intake(self):
        p=self.rolling_package()
        d=self.check(p)
        self.assertEqual(d['metrics'],{'opening_open':1,'new_cases':1,'reopen_transitions':1,'close_transitions':2,'ending_open':1,'sla':None})
        self.assertEqual(d['window_basis'],'ROLLING_12_COMPLETE_MONTHS')
        for lang in ('KO','EN'):
            c=intake_content(d,lang)
            self.assertEqual(c['cadence'],'annualRolling')
            self.assertIn('완결된 현지 12개월' if lang=='KO' else '12 complete local months',c['scope'])
            self.assertEqual(c['values'],[1,1,1,2,1])
            self.assertTrue(all(v==('미제공 / 평가하지 않음' if lang=='KO' else 'Not supplied / not assessed') for _,v in c['sla_rows']))
        for change in (lambda q:q['receipt'].pop('windowBasis'),lambda q:q['receipt'].update(cadence='annual',windowBasis='CALENDAR'),lambda q:q['receipt'].update(windowBasis='CALENDAR'),lambda q:q['ending'].update(start='2025-12-31T15:00:00.000Z')):
            bad=copy.deepcopy(p);change(bad)
            with self.assertRaises(ValueError):self.check(bad)
        with self.assertRaises(ValueError):intake_content({**d,'window_basis':'CALENDAR'},'EN')

    def test_input_integrity(self):
        self.save(self.pkg)
        with self.assertRaises(ValueError):load_intake(self.src,'0'*64,self.tenant,self.evidence)
        with self.assertRaises(ValueError):strict_json('{"x":1,"x":2}')
        (self.evidence/'B.txt').write_text('changed')
        with self.assertRaises(ValueError):self.check()
    def test_existing_cli_all_styles(self):
        self.check_cli_all_styles(self.pkg)
    def test_rolling_annual_cli_all_styles(self):
        self.check_cli_all_styles(self.rolling_package())
    def check_cli_all_styles(self,pkg):
        digest=self.save(pkg);master=Presentation();master.slide_width=Inches(13.333);master.slide_height=Inches(7.5);next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
        tpl=self.root/'master.pptx';master.save(tpl);logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
        z=self.root/'logos.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('SC_Horizontal_full-color-black.png',logo.getvalue())
        cli=Path(__file__).with_name('render_periodic.py')
        for style in ('A','B','C'):
            out=self.root/style
            subprocess.run([sys.executable,str(cli),str(self.src),str(tpl),str(z),str(out),'--style',style,'--intake-sha256',digest,'--tenant',self.tenant,'--evidence-root',str(self.evidence)],check=True)
            files=[*out.glob('*.docx'),*out.glob('*.pptx')];self.assertEqual(len(files),4)
            self.assertEqual(out.stat().st_mode & 0o077,0)
            self.assertTrue(all(f.stat().st_mode & 0o077==0 for f in files))
            for f in files:
                if f.suffix=='.docx':
                    w=Document(f);txt='\n'.join(x.text for x in w.paragraphs)+'\n'+'\n'.join(c.text for t in w.tables for r in t.rows for c in r.cells)
                else:
                    p=Presentation(f);txt='\n'.join(x.text for s in p.slides for x in s.shapes if x.has_text_frame)+'\n'+'\n'.join(c.text for s in p.slides for x in s.shapes if x.has_table for r in x.table.rows for c in r.cells)
                self.assertIn(digest,txt);self.assertIn(self.tenant,txt);self.assertIn('Asia/Seoul',txt)
                self.assertIn('미제공 / 평가하지 않음' if '_KO.' in f.name else 'Not supplied / not assessed',txt)
                self.assertNotIn('EXAMPLE-B',txt);self.assertNotIn('ROLLUP_VALIDATED_RESULTS.json',txt)
                self.assertIn('내부 검토' if '_KO.' in f.name else 'INTERNAL REVIEW',txt)
                if pkg['receipt']['cadence']=='annualRolling':
                    self.assertTrue(f.name.startswith('annualRolling_'))
                    self.assertIn('완결된 현지 12개월' if '_KO.' in f.name else '12 complete local months',txt)
        bad=self.root/'bad'
        proc=subprocess.run([sys.executable,str(cli),str(self.src),str(tpl),str(z),str(bad),'--intake-sha256','0'*64,'--tenant',self.tenant,'--evidence-root',str(self.evidence)],capture_output=True)
        self.assertNotEqual(proc.returncode,0);self.assertFalse(bad.exists())

class QueueSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'snapshot.json';self.tenant='SYNTHETIC-TEST'
        self.pkg={'scope':{'tenant':self.tenant,'start':'2026-01-01T00:00:00+09:00','end':'2026-02-01T00:00:00+09:00','queue':'All Open Cases','time_basis':'UI filter, field and endpoint semantics unverified'},
                  'reported_total':2,'unique_ids':2,'overlap':0,'conflicts':0,'blank_verdict':2,
                  'severity':{'Critical':1,'Low':1},
                  'rows':[['',self.tenant,'1001','x','','x','Critical','x'],['',self.tenant,'1002','x','','x','Low','x']]}
    def save(self,p):
        b=json.dumps(p).encode();self.src.write_bytes(b);return hashlib.sha256(b).hexdigest()
    def check(self,p=None):
        p=self.pkg if p is None else p
        return load_open_queue_snapshot(self.src,self.save(p),self.tenant)
    def test_scope_and_projection(self):
        d=self.check()
        self.assertEqual(d['metrics']['observed_open_queue'],2)
        self.assertEqual(d['metrics']['severity'],{'Critical':1,'High':0,'Medium':0,'Low':1})
        self.assertEqual(d['metrics']['blank_verdict_count'],2)
        self.assertEqual(d['metrics']['review_groups']['unmapped'],d['metrics']['severity'])
        self.assertEqual(d['coverage'],'PARTIAL');self.assertFalse(d['case_inventory_verified'])
        for lang in ('KO','EN'):
            c=queue_snapshot_content(d,lang);self.assertEqual(c['values'],[1,0,0,1]);self.assertEqual(c['sla_rows'],[])
            self.assertTrue(c['queue_snapshot'])
        with self.assertRaises(ValueError):intake_content(d,'EN')
        with self.assertRaises(ValueError):queue_snapshot_content({**d,'metrics':{**d['metrics'],'new_cases':0}},'EN')
    def test_same_scope_recheck_keeps_retained_facts(self):
        from period_intake import attach_queue_recheck
        from render_periodic import reader_focus
        old=self.check()
        q=copy.deepcopy(self.pkg);q.update(reported_total=0,unique_ids=0,blank_verdict=0,severity={},rows=[])
        new=self.check(q)
        r=attach_queue_recheck(old,new)
        self.assertEqual(r['metrics'],old['metrics'])
        self.assertEqual(r['recheck']['displayed_total'],0)
        self.assertEqual(r['recheck']['status'],'DISPLAY_COUNT_CHANGED')
        for lang in ('KO','EN'):
            c=queue_snapshot_content(r,lang)
            self.assertEqual(c['values'],[1,0,0,1])
            self.assertIn('0',c['headline'])
            self.assertIn('2',c['headline'])
            self.assertIn(new['source_digest'],c['source'])
            self.assertIn(old['source_digest'],c['source'])
            self.assertIn('discrepancy' if lang=='EN' else '불일치',c['decision'])
            self.assertIn('reconciliation' if lang=='EN' else '대조',reader_focus(c,'A')[1])
        with self.assertRaises(ValueError):attach_queue_recheck(old,{**new,'start':'2026-03-01'})
        with self.assertRaises(ValueError):attach_queue_recheck(old,old)
        with self.assertRaises(ValueError):queue_snapshot_content({**r,'recheck':{**r['recheck'],'status':'PASS'}},'EN')

    def test_explicit_daily_weekly_windows(self):
        from render_periodic import report_title, reader_focus, methodology
        for cadence,start,end in [('daily','2026-12-16','2026-12-17'),('weekly','2026-12-07','2026-12-14')]:
            q=copy.deepcopy(self.pkg)
            q['scope'].update(cadence=cadence,start=start+'T00:00:00+09:00',end=end+'T00:00:00+09:00')
            d=self.check(q)
            self.assertEqual(d['cadence'],cadence)
            self.assertEqual(d['coverage'],'PARTIAL')
            self.assertFalse(d['case_inventory_verified'])
            for lang in ('KO','EN'):
                c=queue_snapshot_content(d,lang)
                self.assertEqual(c['values'],[1,0,0,1])
                self.assertNotIn('Monthly',report_title(c,'A'))
                self.assertNotIn('월간',report_title(c,'A'))
                self.assertNotIn('month-end',c['limits'])
                self.assertNotIn('월말',c['limits'])
                self.assertNotIn('monthly',reader_focus(c,'A')[1])
                self.assertNotIn('월간',reader_focus(c,'A')[1])
                self.assertNotIn('local month',' '.join(methodology(c)))
                self.assertNotIn('현지 월',' '.join(methodology(c)))
        for cadence,start,end in [('daily','2026-12-16','2026-12-18'),('weekly','2026-12-08','2026-12-15'),('weekly','2026-12-07','2026-12-08'),('halfYear','2026-01-01','2026-07-01'),('annualRolling','2025-12-01','2026-12-01')]:
            q=copy.deepcopy(self.pkg)
            q['scope'].update(cadence=cadence,start=start+'T00:00:00+09:00',end=end+'T00:00:00+09:00')
            with self.subTest(cadence=cadence,start=start,end=end),self.assertRaises(ValueError):self.check(q)

    def test_invalid_inputs(self):
        changes=[
            lambda p:p['scope'].update(tenant='OTHER'),
            lambda p:p['scope'].update(queue='All Closed Cases'),
            lambda p:p['scope'].update(time_basis='lifecycle_transition'),
            lambda p:p['scope'].update(start='2026-01-02T00:00:00+09:00'),
            lambda p:p['scope'].update(start='2026-01-01T00:00:00+00:00'),
            lambda p:p['scope'].update(end='2026-03-01T00:00:00+09:00'),
            lambda p:p.update(reported_total=3),
            lambda p:p.update(unique_ids=3),
            lambda p:p.update(conflicts=1),
            lambda p:p.update(overlap=True),
            lambda p:p.update(blank_verdict=3),
            lambda p:p.update(blank_verdict=1),
            lambda p:p['rows'][1].__setitem__(1,'OTHER'),
            lambda p:p['rows'][1].__setitem__(2,'1001'),
            lambda p:p['rows'][1].__setitem__(6,'Unknown'),
            lambda p:p['rows'][0].pop(),
            lambda p:p['severity'].update(Critical=2),
            lambda p:p['severity'].update(High=False),
            lambda p:p.update(sla={'due':0}),
        ]
        for i,change in enumerate(changes):
            q=copy.deepcopy(self.pkg);change(q)
            with self.subTest(i=i),self.assertRaises(ValueError):self.check(q)
        self.save(self.pkg)
        with self.assertRaises(ValueError):load_open_queue_snapshot(self.src,'0'*64,self.tenant)
    def test_review_routing_title_cues(self):
        from period_intake import queue_review_family
        for title,expected in (
            ('Credential Dump and 4 others','credential'),('Process Creation','endpoint'),
            ('DNS Tunneling','dns'),('Exploit Anomaly','exploit'),
            ('Exfiltration Over Web Service','transfer'),('Credential Dump and Malware','unmapped'),
            ('Unrecognized title','unmapped'),('','unmapped')):
            with self.subTest(title=title):self.assertEqual(queue_review_family(title),expected)
        q=copy.deepcopy(self.pkg);q['rows'][0][3]='Credential Dump and 400 others';q['rows'][1][3]='DNS Tunneling';q['rows'][1][4]='Platform label';q['blank_verdict']=1
        d=self.check(q)
        for lang in ('KO','EN'):
            c=queue_snapshot_content(d,lang)
            self.assertEqual([(r[1],r[2]) for r in c['review_rows']],[(1,1),(1,0)])
            self.assertIn('1/2',c['summary']);self.assertNotIn('400',str(c['review_rows']))
        d['metrics']['review_groups']['credential']['High']=1
        with self.assertRaises(ValueError):queue_snapshot_content(d,'EN')

    def test_cli_all_styles(self):
        digest=self.save(self.pkg);master=Presentation();master.slide_width=Inches(13.333);master.slide_height=Inches(7.5);next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
        tpl=self.root/'master.pptx';master.save(tpl);logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
        z=self.root/'logos.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('SC_Horizontal_full-color-black.png',logo.getvalue())
        cli=Path(__file__).with_name('render_periodic.py')
        base=[sys.executable,str(cli),str(self.src),str(tpl),str(z)]
        opts=['--queue-snapshot-sha256',digest,'--tenant',self.tenant]
        for style in ('A','B','C'):
            out=self.root/style
            subprocess.run([*base,str(out),'--style',style,*opts],check=True)
            files=[*out.glob('*.docx'),*out.glob('*.pptx')];self.assertEqual(len(files),4)
            self.assertEqual(out.stat().st_mode & 0o077,0)
            self.assertTrue(all(f.stat().st_mode & 0o077==0 for f in files))
            for f in files:
                if f.suffix=='.docx':
                    w=Document(f);txt=' '.join(x.text for x in w.paragraphs)+' '+' '.join(c.text for t in w.tables for r in t.rows for c in r.cells)
                else:
                    p=Presentation(f);txt=' '.join(x.text for s in p.slides for x in s.shapes if x.has_text_frame)+' '+' '.join(c.text for s in p.slides for x in s.shapes if x.has_table for r in x.table.rows for c in r.cells)
                    self.assertFalse(any(x.has_chart for s in p.slides for x in s.shapes))
                self.assertIn(digest,txt);self.assertIn(self.tenant,txt)
                self.assertIn('Critical',txt)
                self.assertNotIn('1001',txt);self.assertNotIn('1002',txt)
                self.assertIn('부분 검증' if '_KO.' in f.name else 'PARTIAL',txt)
                self.assertIn('내부 검토' if '_KO.' in f.name else 'INTERNAL REVIEW',txt)
                self.assertIn('PoC',txt)
                self.assertIn('2/2',txt)
                if style!='A':self.assertIn('조사 업무 배정안' if '_KO.' in f.name else 'Proposed review routing',txt)
                self.assertNotIn('Opening open',txt);self.assertNotIn('Close transitions',txt)
        bad=self.root/'bad'
        proc=subprocess.run([*base,str(bad),*opts,'--intake-sha256',digest],capture_output=True)
        self.assertNotEqual(proc.returncode,0);self.assertFalse(bad.exists())

if __name__=='__main__':unittest.main()
