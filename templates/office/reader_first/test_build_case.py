import copy, pathlib, tempfile, unittest, zipfile
from docx import Document
from pptx import Presentation
from unittest import mock
import build_case, flow, synthetic_case

def text(p):
    if p.suffix == ".docx":
        d = Document(p); return "\n".join([x.text for x in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])
    out = []
    for s in Presentation(p).slides:
        for h in s.shapes:
            if h.has_text_frame: out.append(h.text_frame.text)
            if h.has_table: out += [c.text for r in h.table.rows for c in r.cells]
    return "\n".join(out)

class BuildCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); cls.o = pathlib.Path(cls.t.name) / "o"
        with mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",)): build_case.build(synthetic_case.C, cls.o)  # structure test only
        cls.f = {p.name: text(p) for p in cls.o.iterdir()}
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    def test_twelve_files_open(self):
        self.assertEqual(len(self.f), 12)
        for p in self.o.iterdir(): self.assertIsNone(zipfile.ZipFile(p).testzip())
    def test_headline_and_unknowns_in_every_file(self):
        for n, t in self.f.items():
            l = "KO" if "_KO" in n else "EN"; self.assertIn(synthetic_case.C["headline"][l], t, n)
            if n.endswith("docx") or "_A_" in n: self.assertIn(synthetic_case.C["unknown"][0][l], t, n)
    def test_all_alerts_in_b_and_c_and_none_in_a(self):
        for n, t in self.f.items():
            for a in synthetic_case.C["alerts"]: (self.assertNotIn if "_A_" in n else self.assertIn)(a[2], t, n)
    def test_completion_evidence_present(self):
        for n, t in self.f.items():
            if "_A_" not in n: self.assertIn(synthetic_case.C["actions"][0][3]["KO" if "_KO" in n else "EN"], t, n)
    def bad(self, change):
        c = copy.deepcopy(synthetic_case.C); change(c)
        with tempfile.TemporaryDirectory() as t:
            o = pathlib.Path(t) / "x"
            with self.assertRaises(ValueError): build_case.build(c, o)
            self.assertFalse(o.exists())
    def test_stops_without_korean_font(self):
        with mock.patch.object(flow, "KOREAN", ("No Such Font",)):
            with self.assertRaises(RuntimeError): flow.use_font("KO")
    def test_rejects_missing_translation(self): self.bad(lambda c: c["headline"].update(EN=" "))
    def test_rejects_alert_without_original_record(self): self.bad(lambda c: c["ledger"].pop())
    def test_rejects_unknown_verdict(self): self.bad(lambda c: c["alerts"].__setitem__(0, c["alerts"][0][:5] + ("MAYBE",) + c["alerts"][0][6:]))
    def test_rejects_missing_capture(self): self.bad(lambda c: c["findings"][0].update(cap=("none.png", (0, 0, 0, 0), c["headline"])))

if __name__ == "__main__": unittest.main()
