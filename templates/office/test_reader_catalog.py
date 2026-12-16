"""Role-matched catalog regression: no source or evidence fabrication."""
import copy, hashlib, json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from test_mixed_office import ROOT, PACK, VALIDATOR, make_assets, content_text
from build_mixed_fixture import build
from build_layout_fixture import build as layout_fixture
from render_evidence import CATALOG_AUDIENCES, reader_heading, catalog_reference_rows, catalog_missing_claims, group_layout, reader_meta, scope_line, action_register_blocks, report_action_lines, LABELS, catalog_observation_rows, write_action_block, missing_discriminators, detail_claims
from docx import Document
from pptx import Presentation

class ReaderCatalogTests(unittest.TestCase):
    def run_catalog(self, root, ledger):
        master,logos=make_assets(root)
        out=root/'catalog'
        cmd=[sys.executable,str(ROOT/'render_evidence.py'),str(ledger),'--validator',str(VALIDATOR),'--template',str(master),'--logos',str(logos),'--output',str(out)]
        subprocess.run(cmd+['--catalog'],check=True)
        bad=subprocess.run(cmd+['--catalog','--style','A'],capture_output=True)
        self.assertNotEqual(bad.returncode,0)
        self.assertIn(b'do not combine',bad.stderr)
        return out

    def test_compact_reference_projection_retains_relations_and_long_ids(self):
        support=[f'O-SUPPORT-{i:03d}' for i in range(80)]
        contrary=['O-CONTRARY-001','O-CONTRARY-002']
        l={'claims':[{'id':'C-TEST','status':'UNKNOWN','observation_ids':support,
                      'contrary_ids':contrary,'missing':['Unresolved test discrepancy']},
                     {'id':'C-EMPTY','status':'UNKNOWN','observation_ids':[],
                      'contrary_ids':[],'missing':[]}]}
        before=copy.deepcopy(l)
        v={'claim_ids':['C-TEST','C-EMPTY']}
        rows=list(catalog_reference_rows(l,v))
        self.assertEqual(rows,[['C-TEST',', '.join(support),', '.join(contrary)],
                               ['C-EMPTY','—','—']])
        body='Support: '+rows[0][1]+' | Contrary: '+rows[0][2]
        pages=group_layout([(rows[0][0],body)])
        self.assertEqual(''.join(x[1] for page in pages for x in page),body)
        for lang in ('KO','EN'):
            missing=dict(catalog_missing_claims(l,v,lang))
            self.assertIn('UNKNOWN',missing['C-TEST'])
            self.assertIn('Unresolved test discrepancy',missing['C-TEST'])
        self.assertEqual(l,before)

    def test_missing_discriminator_localization_is_bound_and_lossless(self):
        c={'id':'C1','status':'UNKNOWN','observation_ids':[],'contrary_ids':[],
           'missing':['approval record','actual effect record']}
        l={'claims':[c]};v={'claim_ids':['C1']}
        self.assertEqual(missing_discriminators(c,'KO'),['[번역 미제공] '+x for x in c['missing']])
        c['missing_localized']={'EN':list(c['missing']),'KO':['승인 기록','실제 결과 기록']}
        before=copy.deepcopy(l)
        for lang in ('KO','EN'):
            for fn in (catalog_missing_claims,detail_claims):
                body=dict(fn(l,v,lang))['C1']
                self.assertTrue(all(x in body for x in c['missing_localized'][lang]))
                self.assertIn('UNKNOWN',body)
        self.assertEqual(l,before)
        for bad in (None,{'KO':['승인 기록']},
                    {'EN':['stale'],'KO':['승인 기록','실제 결과 기록']},
                    {'EN':c['missing'],'KO':['승인 기록']},
                    {'EN':c['missing'],'KO':['승인 기록',' ']}):
            broken=copy.deepcopy(c);broken['missing_localized']=bad
            with self.assertRaises(ValueError):missing_discriminators(broken,'KO')

    def test_reader_metadata_is_localized_without_changing_canonical_scope(self):
        l={'scope':{'case_id':'FIXTURE','data_kind':'UNKNOWN','status':'PARTIAL'},
           'decisions':[{'scope_type':'CASE','verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'LOW'}]}
        original=copy.deepcopy(l)
        self.assertEqual(reader_meta(l,'EN'),'FIXTURE | UNKNOWN / PARTIAL | INCONCLUSIVE / UNKNOWN / LOW')
        self.assertEqual(reader_meta(l,'KO'),'FIXTURE | 자료: 미확인 · 부분 조사 | 판정 미확정 · 결과 미확인 · 확신도 낮음')
        self.assertEqual(l,original)
        categories=[('scope','data_kind',{'LIVE':'실운영','DEMO':'데모','REPLAY':'재생','UNKNOWN':'미확인','SYNTHETIC':'합성'}),
                    ('scope','status',{'PARTIAL':'부분 조사','COMPLETE':'조사 완료'}),
                    ('decision','verdict',{'TP':'정탐','BP':'정상 행위','FP':'오탐','INCONCLUSIVE':'판정 미확정'}),
                    ('decision','outcome',{'NOT_APPLICABLE':'결과 해당 없음','ATTEMPT_OBSERVED':'시도 관측','BLOCKED_OBSERVED':'차단 관측','SUCCESS_CONFIRMED':'성공 확인','UNKNOWN':'결과 미확인'}),
                    ('decision','confidence',{'HIGH':'높음','MEDIUM':'중간','LOW':'낮음','UNKNOWN':'미확인'})]
        for target,key,values in categories:
            for code,label in values.items():
                x=copy.deepcopy(original)
                (x['scope'] if target=='scope' else x['decisions'][0])[key]=code
                self.assertIn(label,reader_meta(x,'KO'))
                self.assertIn(code,reader_meta(x,'EN'))

    def test_event_only_published_export_never_displays_zero_over_zero(self):
        l={'scope':{'inventory_basis':'PUBLISHED_EXPORT','expected_total':0,
                    'accessible_alert_ids':[],'unavailable_alert_ids':[]}}
        for lang,phrase in [('KO','실제 전체 수 미확인'),('EN','actual total unknown')]:
            self.assertIn(phrase,scope_line(l,lang))
            self.assertNotIn('0/0',scope_line(l,lang))
        l['scope'].update(expected_total=1,accessible_alert_ids=['FIXTURE-1'])
        self.assertIn('1/1',scope_line(l,'EN'))
        self.assertIn('1/1',scope_line(l,'KO'))

    def test_manager_register_preserves_full_ordered_actions(self):
        l=build(json.loads(PACK.read_text(encoding='utf-8')))
        before=copy.deepcopy(l)
        for lang in ('KO','EN'):
            v=l['views'][lang]['customer']
            aids=v['action_ids']
            aa={a['id']:a for a in l['actions']}
            blocks=action_register_blocks(l,v,lang,aids)
            self.assertEqual(len(blocks),len(aids))
            for aid,(title,body) in zip(aids,blocks):
                lines=report_action_lines(l,v,aa[aid],lang)
                self.assertEqual(title,lines[0])
                self.assertEqual(body,LABELS[lang]['action']+': '+lines[1]+'\n'+'\n'.join(lines[2:]))
            short=[('A1 / SOC','Review source.\nCompletion: record identity.\nEscalation: verified harm.'),
                   ('A2 / IAM','Review account.\nCompletion: record result.\nEscalation: unauthorized change.')]
            pages=group_layout(short)
            self.assertEqual(len(pages),1)
            self.assertEqual([(x[0],x[1]) for x in pages[0]],short)
        self.assertEqual(l,before)

    def test_grouped_source_register_preserves_every_edge(self):
        l={'claims':[{'id':'C1','observation_ids':['O1','O2'],'contrary_ids':['O3']},
                     {'id':'C2','observation_ids':['O3'],'contrary_ids':['O1']},
                     {'id':'C3','observation_ids':[],'contrary_ids':[]}],
           'observations':[{'id':i,'record_id':'LONG-EXACT-SOURCE-'+i,
                            'source_type':'ORIGINAL','original_time':'2026-01-01T00:00:00Z'} for i in ('O1','O2','O3')]}
        v={'claim_ids':['C1','C2','C3']}
        before=copy.deepcopy(l)
        self.assertEqual(list(catalog_reference_rows(l,v)),[['C1','O1, O2','O3'],['C2','O3','O1'],['C3','—','—']])
        for lang in ('KO','EN'):
            rows=list(catalog_observation_rows(l,v,lang))
            self.assertEqual([r[0] for r in rows],['O1','O2','O3'])
            for row,o in zip(rows,l['observations']):
                self.assertEqual(row,[o['id'],o['record_id'],o['source_type'],o['original_time']])
        self.assertEqual(l,before)

    def test_short_action_keeps_group_long_action_can_flow(self):
        for lang in ('KO','EN'):
            d=Document()
            short=['Owner A1','Investigate','Completion','Escalation']
            write_action_block(d,short,lang)
            self.assertEqual([p.text for p in d.paragraphs],short)
            self.assertEqual([p.paragraph_format.keep_with_next for p in d.paragraphs],[True,True,True,False])
            self.assertTrue(all(p.paragraph_format.keep_together for p in d.paragraphs))
            d=Document();long=['Owner A2','long instruction '*300,'Completion','Escalation']
            write_action_block(d,long,lang)
            self.assertEqual([p.text for p in d.paragraphs],long)
            self.assertFalse(d.paragraphs[1].paragraph_format.keep_with_next)
            self.assertIsNone(d.paragraphs[1].paragraph_format.keep_together)

    def test_mixed_role_matched_views(self):
        l=build(json.loads(PACK.read_text(encoding='utf-8')))
        for lang in ('KO','EN'):
            for aud,v in l['views'][lang].items():
                v['decision_request']=f'QA-{aud.upper()}-{lang}: '+v['decision_request']
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); ledger=root/'ledger.json'
            ledger.write_text(json.dumps(l,ensure_ascii=False),encoding='utf-8')
            out=self.run_catalog(root,ledger)
            hashes=json.loads((out/'output_sha256.json').read_text())
            self.assertEqual(len(hashes),12)
            for style,aud in CATALOG_AUDIENCES.items():
                for lang in ('KO','EN'):
                    v=l['views'][lang][aud]
                    for ext in ('docx','pptx'):
                        f=out/f"{l['scope']['case_id']}_{aud}_{lang}.{ext}"
                        self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),hashes[f.name])
                        t,_=content_text(f)
                        self.assertIn(reader_heading(style,lang),t)
                        self.assertIn(v['decision_request'],t)
                        for other in CATALOG_AUDIENCES.values():
                            if other!=aud:self.assertNotIn(f'QA-{other.upper()}-{lang}:',t)
                        for marker in ('AL1 / HOST-A','AL2 / WEB-A','AL3 / SCAN-TARGET-A','AL4 / UNASSESSED','TP / SUCCESS_CONFIRMED / HIGH','TP / BLOCKED_OBSERVED / HIGH','INCONCLUSIVE / UNKNOWN / UNKNOWN'):
                            self.assertIn(marker,t)
                        for a in l['actions']:
                            for k in ('id','role_id','target_id','completion_id','escalation_id'):
                                self.assertIn(a[k],t)
                        if style in ('A','B'):
                            appendix='부록 | ' if lang=='KO' else 'Appendix | '
                            if ext=='docx':
                                self.assertIn(appendix,t)
                                for a in l['actions']:
                                    self.assertLess(t.index(a['completion_id']),t.index(appendix))
                            else:
                                slides=Presentation(f).slides
                                titles=[x.shapes[0].text for x in slides]
                                first_appendix=next(i for i,title in enumerate(titles) if title.startswith(appendix))
                                lead='\n'.join(sh.text for sl in list(slides)[:first_appendix] for sh in sl.shapes if sh.has_text_frame)
                                for a in l['actions']:
                                    self.assertIn(a['completion_id'],lead)
                                    self.assertIn(a['escalation_id'],lead)
                        if ext=='docx':
                            body='\n'.join(p.text for p in Document(f).paragraphs)
                            for aid in v['priority_action_ids']:
                                self.assertEqual(body.count(v['action_text'][aid]),1)
                        else:
                            first='\n'.join(sh.text for sh in Presentation(f).slides[0].shapes if sh.has_text_frame)
                            self.assertIn(v['decision_request'],first)
                            self.assertIn(reader_heading(style,lang),first)
                            self.assertLess(first.index(v['decision_request'] if style!='C' else v['claim_text'][v['summary_claim_ids'][0]]),first.index(v['claim_text'][v['summary_claim_ids'][0]] if style!='C' else v['decision_request']))
                            if style=='C':self.assertIn(f"{l['scope']['case_id']}_{aud}_{lang}.docx",t)
            self.assertEqual(json.loads(ledger.read_text()),l)

    def test_original_fixture_image_retained_by_selected_role(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); ledger=layout_fixture(root/'fixture')
            l=json.loads(ledger.read_text())
            for lang in ('KO','EN'):
                for aud in ('executive','customer'):
                    l['views'][lang][aud]['evidence_ids']=[]
            ledger.write_text(json.dumps(l,ensure_ascii=False),encoding='utf-8')
            original=(ledger.parent/'synthetic.png').read_bytes()
            out=self.run_catalog(root,ledger)
            for style,aud in CATALOG_AUDIENCES.items():
                for lang in ('KO','EN'):
                    for ext in ('docx','pptx'):
                        f=out/f"{l['scope']['case_id']}_{aud}_{lang}.{ext}"
                        with zipfile.ZipFile(f) as z:
                            media=[z.read(n) for n in z.namelist() if n.startswith(('word/media/','ppt/media/'))]
                        self.assertEqual(sum(b==original for b in media),int(aud=='analyst'))
                        t,_=content_text(f)
                        self.assertIn('END-OF-LONG-CLAIM',t)
                        self.assertEqual('END-METADATA' in t,aud=='analyst')
                        if aud=='analyst' and ext=='docx':
                            self.assertIn('SYN1',t);self.assertIn('Q1',t)
            self.assertEqual(json.loads(ledger.read_text()),l)

if __name__=='__main__':unittest.main()
