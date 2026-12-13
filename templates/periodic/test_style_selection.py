"""Explicit A/B/C styles retain one validated periodic fact set."""
import copy
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from docx import Document
from pptx import Presentation
from pptx.util import Inches
from render_periodic import load_fixture, content, make_doc, make_ppt, style_label, FIXTURE_SHA256

FIXTURE=Path(__file__).resolve().parents[2]/'examples/periodic/ROLLUP_VALIDATED_RESULTS.json'

class PeriodStyleSelection(unittest.TestCase):
    def test_all_cadences_and_styles(self):
        data=load_fixture(FIXTURE);original=copy.deepcopy(data)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);master=Presentation();master.slide_width=Inches(13.333);master.slide_height=Inches(7.5)
            next(x for x in master.slide_layouts if x.name=='Blank').name='SC Blank'
            template=root/'neutral.pptx';master.save(template)
            logo=io.BytesIO();Image.new('RGB',(400,100),'white').save(logo,format='PNG')
            for cadence,d in data.items():
                for lang in ('KO','EN'):
                    c=content(cadence,d,lang)
                    for style in ('A','B','C'):
                        with self.subTest(cadence=cadence,lang=lang,style=style):
                            doc=root/'report.docx';ppt=root/'report.pptx'
                            make_doc(c,lang,logo.getvalue(),doc,style=style)
                            make_ppt(c,template,ppt,style=style)
                            w=Document(doc);p=Presentation(ppt)
                            txt='\n'.join(x.text for x in w.paragraphs)
                            txt+='\n'+'\n'.join(cell.text for t in w.tables for r in t.rows for cell in r.cells)
                            ptxt='\n'.join(x.text for sl in p.slides for x in sl.shapes if x.has_text_frame)
                            for key in ('scope','status','decision','owner','action','closure','reasoning','limits','source'):
                                self.assertIn(c[key],txt)
                                self.assertIn(c[key],ptxt)
                            for key in ('summary','sla','headline'):
                                self.assertIn(c[key],txt);self.assertIn(c[key],ptxt)
                            tables=[x.table for sl in p.slides for x in sl.shapes if x.has_table]
                            self.assertEqual([int(tables[0].cell(i,1).text) for i in range(1,6)],c['values'])
                            self.assertEqual([tables[1].cell(i,1).text for i in range(1,len(c['sla_rows'])+1)],[str(v) for _,v in c['sla_rows']])
                            if style=='A':
                                self.assertEqual(len(w.tables),0);self.assertEqual(len(p.slides),2)
                                for k,v in c['sla_rows']:self.assertIn(f'{k}: {v}',txt)
                            else:
                                self.assertEqual(len(w.tables),2)
                                self.assertEqual([int(r.cells[1].text) for r in w.tables[0].rows[1:]],c['values'])
                                self.assertEqual([r.cells[1].text for r in w.tables[1].rows[1:]],[str(v) for _,v in c['sla_rows']])
                                self.assertEqual(len(p.slides),4 if style=='C' else 3)
                            if style!='B':
                                self.assertIn(style_label(style,lang),txt)
                                self.assertIn(style_label(style,lang),ptxt)
                            if style=='C':
                                self.assertIn(FIXTURE_SHA256,txt);self.assertIn(FIXTURE_SHA256,ptxt)
                            for f in (doc,ppt):
                                with zipfile.ZipFile(f) as z:self.assertIsNone(z.testzip())
        self.assertEqual(data,original)
        with self.assertRaises(ValueError):style_label('D','EN')
if __name__=='__main__':unittest.main()
