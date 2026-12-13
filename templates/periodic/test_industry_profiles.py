"""Fictional industry overlay regression; no live data or corporate binary."""
import copy,json,tempfile,unittest
from pathlib import Path
from industry_profiles import load_profiles,overlay,append_doc,append_ppt
from render_periodic import load_fixture,content,make_doc,make_ppt
from docx import Document
from pptx import Presentation
from PIL import Image
from io import BytesIO

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/'ROLLUP_VALIDATED_RESULTS.json'
if not FIXTURE.exists():FIXTURE=ROOT.parents[1]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'

class ProfileTests(unittest.TestCase):
 def setUp(self):
    self.profiles=load_profiles(ROOT/'INDUSTRY_PROFILES.json')
    self.data=load_fixture(FIXTURE)
 def test_all_projections(self):
    for p in self.profiles.values():
     for k,d in self.data.items():
      for lang in ('KO','EN'):
       with self.subTest(profile=p['id'],cadence=k,lang=lang):
        before=copy.deepcopy(d);v=overlay(d,p,lang)
        self.assertEqual(v['facts'],before);self.assertEqual(d,before)
        self.assertEqual(v['industry']['owner_id'],p['owner'])
        self.assertEqual(v['industry']['assessment_status'],'NOT_ASSESSED')
        self.assertIsNone(v['industry']['legal_requirement'])
        self.assertIsNone(v['industry']['deadline'])
        self.assertIsNone(v['industry']['completion_evidence'])
 def test_pack_mutations(self):
    src=json.loads((ROOT/'INDUSTRY_PROFILES.json').read_text())
    changes=[lambda x:x['profiles'].pop(),lambda x:x['profiles'][0].update(metrics={}),lambda x:x['profiles'][0].update(verdict='TP'),lambda x:x['profiles'][0].update(owner='bad owner'),lambda x:x['profiles'][0]['action'].pop('KO'),lambda x:x['profiles'][0].update(source=''),lambda x:x.update(status='APPROVED')]
    with tempfile.TemporaryDirectory() as td:
     for change in changes:
      x=copy.deepcopy(src);change(x);p=Path(td)/'pack.json';p.write_text(json.dumps(x))
      with self.assertRaises(ValueError):load_profiles(p)
 def test_scope_mutations(self):
    p=self.profiles['finance'];d=self.data['daily']
    for value in ({**d,'kind':'LIVE'},{**d,'coverage':'COMPLETE'},{**d,'review':'APPROVED'}):
     with self.assertRaises(ValueError):overlay(value,p,'KO')
    with self.assertRaises(ValueError):overlay(d,p,'FR')
 def test_office_append(self):
    with tempfile.TemporaryDirectory() as td:
     root=Path(td);template=root/'test.pptx';p=Presentation();p.slide_width=12192000;p.slide_height=6858000
     next(l for l in p.slide_layouts if l.name=='Blank').name='SC Blank';p.save(template)
     b=BytesIO();Image.new('RGB',(300,80),'white').save(b,format='PNG');logo=b.getvalue()
     for id,p in self.profiles.items():
      for lang in ('KO','EN'):
       d=self.data['monthly'];v=overlay(d,p,lang)['industry'];c=content('monthly',d,lang)
       w=root/f'{id}_{lang}.docx';s=root/f'{id}_{lang}.pptx'
       make_doc(c,lang,logo,w);make_ppt(c,template,s)
       old=Document(w);old_text=[x.text for x in old.paragraphs];old_rows=[[cell.text for cell in row.cells] for t in old.tables for row in t.rows]
       append_doc(w,v,lang);append_ppt(s,v,lang)
       new=Document(w);self.assertEqual([x.text for x in new.paragraphs][:len(old_text)],old_text)
       self.assertEqual([[cell.text for cell in row.cells] for t in new.tables for row in t.rows],old_rows)
       self.assertIn(v['owner_id'],'\n'.join(x.text for x in new.paragraphs))
       slides=Presentation(s).slides;self.assertEqual(len(slides),3)
       text='\n'.join(sh.text for sh in slides[-1].shapes if sh.has_text_frame)
       for field in ('question','evidence','action','completion','escalation','owner_id','notice'):self.assertIn(v[field],text)
if __name__=='__main__':unittest.main()
