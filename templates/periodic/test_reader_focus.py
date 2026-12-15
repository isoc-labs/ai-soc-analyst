"""Regression for reader-first projection and compact Word flow."""
import io, tempfile, unittest
from pathlib import Path
from PIL import Image
from docx import Document
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches
from render_periodic import load_fixture, content, reader_focus, report_title, make_doc, make_ppt

FIXTURE=Path(__file__).resolve().parents[2]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'

class ReaderFocusTests(unittest.TestCase):
    def test_role_order_and_flow(self):
        data=load_fixture(FIXTURE)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); logo=io.BytesIO(); Image.new('RGB',(400,100),'white').save(logo,format='PNG')
            deck=Presentation();deck.slide_width=Inches(13.333);deck.slide_height=Inches(7.5)
            next(x for x in deck.slide_layouts if x.name=='Blank').name='SC Blank'
            master=p/'master.pptx';deck.save(master)
            for lang in ('KO','EN'):
                c=content('weekly',data['weekly'],lang)
                for style in ('A','B','C'):
                    with self.subTest(lang=lang,style=style):
                        w=p/'out.docx'; q=p/'out.pptx'
                        make_doc(c,lang,logo.getvalue(),w,style);make_ppt(c,master,q,style)
                        doc=Document(w); txt='\n'.join(x.text for x in doc.paragraphs)
                        role,question=reader_focus(c,style)
                        self.assertIn(role,txt);self.assertIn(question,txt)
                        self.assertIn(report_title(c,style),txt)
                        if style=='B':self.assertLess(txt.index(c['action']),txt.index('SLA assessment' if lang=='EN' else 'SLA 평가'))
                        self.assertLess(txt.index(role),txt.index(c['summary']))
                        self.assertLess(txt.index(c['reasoning'] if style=='C' else c['decision']),txt.index(c['summary']))
                        self.assertEqual(txt.count(c['action']),1)
                        self.assertEqual(txt.count(c['sla']),1)
                        self.assertEqual(len([x for x in doc.element.body.iter(qn('w:br')) if x.get(qn('w:type'))=='page']),0)
                        for t in doc.tables:
                            for row in t.rows:self.assertIsNotNone(row._tr.trPr.find(qn('w:cantSplit')))
                        first='\n'.join(sh.text for sh in Presentation(q).slides[0].shapes if sh.has_text_frame)
                        self.assertIn(role,first)
                        self.assertIn(report_title(c,style),first)
                        if style=='B':self.assertIn(c['action'],first)
                        self.assertLess(first.index(question if style=='C' else c['decision']),first.index(c['summary']))
    def test_focus_all_cadences_and_invalid_style(self):
        for k,d in load_fixture(FIXTURE).items():
            for lang in ('KO','EN'):
                c=content(k,d,lang)
                self.assertEqual(len({reader_focus(c,style) for style in 'ABC'}),3)
                self.assertEqual(len({report_title(c,style) for style in 'ABC'}),3)
                self.assertIn('12개월' if lang=='KO' else '12 months',report_title(c,'A')) if k=='annualRolling' else None
                with self.assertRaises(ValueError):reader_focus(c,'D')

if __name__=='__main__':unittest.main()
