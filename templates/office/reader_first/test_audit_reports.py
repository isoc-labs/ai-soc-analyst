import contextlib, copy, importlib.util, os, pathlib, shutil, tempfile, unittest
from unittest import mock
from docx import Document
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import audit_reports, build_case, flow, synthetic_case
FONT = lambda: mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",))  # structure test only

def pdf(path, items):
    with plt.rc_context({"pdf.fonttype": 42}):
        f = plt.figure(figsize=(8, 6))
        for x, y, t in items: f.text(x, y, t, fontsize=14)
        f.savefig(path); plt.close(f)

class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); r = pathlib.Path(cls.t.name); cls.o = r / "o"; cls.content = r / "content.py"
        shutil.copy(synthetic_case.__file__, cls.content)
        with FONT(): build_case.build(build_case.load(cls.content), cls.o)
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    def copy(self): d = pathlib.Path(tempfile.mkdtemp(dir=self.t.name)) / "o"; shutil.copytree(self.o, d); return d
    def failed(self, d): return {x["check"] for x in audit_reports.audit(d, self.content)["failed"]}
    def edit(self, change):
        d = self.copy(); p = next(d.glob("*_B_EN.docx")); x = Document(p); change(x); x.save(p); return self.failed(d)
    def test_clean_set_passes_and_says_what_it_did_not_measure(self):
        r = audit_reports.audit(self.o, self.content); self.assertEqual(r["failed"], []); self.assertIn("analyst agreement", r["not_measured"])
    def test_text_box_over_a_table_is_found(self):
        from pptx import Presentation
        d = self.copy(); p = next(d.glob("*_C_EN.pptx")); x = Presentation(p); s, h = next((s, h) for s in x.slides for h in s.shapes if h.has_table); b = s.shapes.add_textbox(h.left, h.top, h.width, h.height); b.text_frame.word_wrap = True; b.text_frame.text = "covers the table " * 30; x.save(p); self.assertIn("no text under a table or another box", self.failed(d))
    def test_missing_file(self): d = self.copy(); next(d.glob("*_A_KO.pptx")).unlink(); self.assertIn("12 files, one report", self.failed(d))
    def test_different_fact_in_one_language(self): self.assertIn("same addresses, times and file names in KO and EN", self.edit(lambda x: x.add_paragraph("Seen at 10.9.8.7")))
    def test_placeholder_and_internal_code(self): self.assertLessEqual({"no broken or placeholder text", "no internal codes for readers A and B"}, self.edit(lambda x: x.add_paragraph("TODO see \u00a7164")))
    def test_korean_left_in_english_file(self): self.assertIn("language", self.edit(lambda x: x.add_paragraph("\ud310\uc815")))
    def test_damaged_file(self): d = self.copy(); next(d.glob("*_C_EN.docx")).write_bytes(b"no"); self.assertIn("opens", self.failed(d))
    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext not installed")
    def test_layout(self):
        base = [(.1, .9 - .05 * i, "alpha beta gamma delta") for i in range(9)]; d = pathlib.Path(self.t.name) / "docx"; d.mkdir(exist_ok=True); f = d / "x.pdf"; see = lambda items, src="": " ".join(audit_reports.layout(f, src)[1]) if pdf(f, items) is None else ""
        self.assertEqual(see(base, "alpha beta gamma delta"), "")
        self.assertIn("text over text", see(base + [(.1, .9, "omega")])); self.assertIn("nearly empty", see(base[:2])); self.assertIn("cut word", see(base + [(.1, .4, "epsi")], "alpha beta gamma delta epsilon"))
        pdf(f, base + [(.1, .35, "Next steps")]); self.assertIn("heading alone", " ".join(audit_reports.layout(f, "", {"Nextsteps"})[1]))
        pdf(f, base + [(.1, .065, "Next steps"), (.1, .03, "page 2")]); self.assertIn("heading alone", " ".join(audit_reports.layout(f, "", {"Nextsteps"})[1]))
    def test_text_running_into_a_picture_is_found(self):
        import tempfile, audit_reports as A; from pptx import Presentation; from pptx.util import Inches as I; from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (60, 40)).save(t + "/a.png")
            for width, bad in ((6.1, 1), (5.75, 0)):
                p = Presentation(); p.slide_width = I(13.333); s = p.slides.add_slide(p.slide_layouts[6]); s.shapes.add_textbox(I(.6), I(1.6), I(width), I(3)).text_frame.text = "words " * 90; s.shapes.add_picture(t + "/a.png", I(6.6), I(1.6), I(6), I(3)); p.save(t + "/x.pptx"); self.assertEqual(len(A.overlaps(t + "/x.pptx")), bad)

if __name__ == "__main__": unittest.main()
