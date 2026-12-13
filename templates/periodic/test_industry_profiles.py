"""Office adapter integration tests for the canonical sector questions."""
import tempfile,unittest,zipfile
from pathlib import Path
from io import BytesIO
from PIL import Image
from docx import Document
from pptx import Presentation
from industry_profiles import load_profiles,select_industry,append_doc,append_ppt
from industry_overlay import PROFILE_IDS
from render_periodic import load_fixture,content,make_doc,make_ppt
ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/'ROLLUP_VALIDATED_RESULTS.json'
if not FIXTURE.exists():FIXTURE=ROOT.parents[1]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'
def slide_text(sl):
    return [x.text for x in sl.shapes if x.has_text_frame]
class ProfileOfficeTests(unittest.TestCase):
    def test_canonical_office_append(self):
        profiles=load_profiles(ROOT/'industry_profiles.json')
        data=load_fixture(FIXTURE)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);template=root/'test.pptx';p=Presentation();p.slide_width=12192000;p.slide_height=6858000
            next(l for l in p.slide_layouts if l.name=='Blank').name='SC Blank';p.save(template)
            b=BytesIO();Image.new('RGB',(300,80),'white').save(b,format='PNG');logo=b.getvalue()
            for profile_id in sorted(PROFILE_IDS):
                for lang in ('KO','EN'):
                    with self.subTest(profile=profile_id,lang=lang):
                        d=data['monthly'];v=select_industry(d,profiles,profile_id.lower(),lang);c=content('monthly',d,lang)
                        self.assertEqual(v['period_facts'],d)
                        w=root/f'{profile_id}_{lang}.docx';s=root/f'{profile_id}_{lang}.pptx'
                        make_doc(c,lang,logo,w);make_ppt(c,template,s)
                        old=Document(w);paragraphs=[x.text for x in old.paragraphs]
                        rows=[[cell.text for cell in row.cells] for t in old.tables for row in t.rows]
                        slides_before=[slide_text(sl) for sl in Presentation(s).slides]
                        append_doc(w,v,lang);append_ppt(s,v,lang)
                        new=Document(w);self.assertEqual([x.text for x in new.paragraphs][:len(paragraphs)],paragraphs)
                        self.assertEqual([[cell.text for cell in row.cells] for t in new.tables for row in t.rows],rows)
                        deck=Presentation(s);self.assertEqual(len(deck.slides),len(slides_before)+1)
                        self.assertEqual([slide_text(deck.slides[i]) for i in range(len(slides_before))],slides_before)
                        textw='\n'.join(x.text for x in new.paragraphs);texts='\n'.join(slide_text(deck.slides[-1]))
                        for q in v['questions']:
                            for k in ('id','role_id','label','required_evidence','review_request'):
                                self.assertIn(q[k],textw);self.assertIn(q[k],texts)
                        for txt in (textw,texts):
                            self.assertIn('EVIDENCE_NOT_SUPPLIED',txt);self.assertIn('RECOMMENDED_NOT_EXECUTED',txt)
                        for f in (w,s):
                            with zipfile.ZipFile(f) as z:self.assertIsNone(z.testzip())
if __name__=='__main__':unittest.main()
