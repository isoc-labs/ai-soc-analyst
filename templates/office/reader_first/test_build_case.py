import copy, pathlib, tempfile, unittest, zipfile
from docx import Document
from pptx import Presentation
from unittest import mock
import render_deck, build_case, flow, synthetic_case
FONT = lambda: mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",))  # structure test only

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
            if "_A_" not in n:
                for k in (3, 4): self.assertIn(synthetic_case.C["actions"][0][k]["KO" if "_KO" in n else "EN"], t, n)  # proof and escalation
    def test_finding_table_column_count_matches_content(self):
        c = copy.deepcopy(synthetic_case.C)
        f = c["findings"][0]; f.pop("cap", None); f.pop("tw", None)
        f["table"] = [("Metric2", "Count2"), ("Request", "3")]
        g = copy.deepcopy(f); g["title"] = {"KO": "세 열", "EN": "Three columns"}
        g["table"] = [("Metric3", "Count3", "Meaning3"), ("Source", "5", "Observed")]
        c["findings"] = [f, g]
        with tempfile.TemporaryDirectory() as t, FONT():
            o = pathlib.Path(t) / "o"; build_case.build(c, o)
            for ext in ("docx", "pptx"):
                file = o / ("SYN01_B_EN." + ext)
                if ext == "docx":
                    tables = list(Document(file).tables)
                    first = lambda tb: tb.cell(0, 0).text
                else:
                    tables = [h.table for sl in Presentation(file).slides for h in sl.shapes if h.has_table]
                    first = lambda tb: tb.cell(0, 0).text
                for header, count in (("Metric2", 2), ("Metric3", 3)):
                    hit = [tb for tb in tables if first(tb) == header]
                    self.assertEqual(len(hit), 1, ext)
                    self.assertEqual(len(hit[0].columns), count, (ext, header))
    def test_rejects_mismatched_finding_widths(self):
        def change(c):
            f = next(x for x in c["findings"] if "table" in x)
            f["tw"] = [1] * (len(f["table"][0])+1)
        self.bad(change)
    def test_rejects_action_without_escalation(self): self.bad(lambda c: c["actions"].__setitem__(0, c["actions"][0][:4]))
    def test_rejects_text_too_long_for_page_one(self): self.bad(lambda c: c["headline"].update(EN="long " * 40))
    def test_no_empty_paragraph_after_a_table(self):
        from docx.oxml.ns import qn  # LibreOffice leaves headings alone at a page end when one is there
        for p in self.o.glob("*.docx"):
            for q in Document(p).paragraphs:
                x = q._p.getprevious()
                if x is not None and x.tag == qn("w:tbl"): self.assertTrue(q.text.strip(), p.name)
    def test_footer_names_this_case(self):
        for p in self.o.glob("*.docx"):
            l = "KO" if "_KO" in p.name else "EN"; self.assertIn(synthetic_case.C["footer"][l], Document(p).sections[0].footer.paragraphs[0].text)
    def test_false_positive_is_not_shown_as_alarm_colour(self):
        import render_word; self.assertEqual(render_word.verdict_color("TP"), render_word.RED); self.assertNotIn(render_word.verdict_color("FP"), (render_word.RED, render_word.AMB))
    def test_label_can_be_overridden(self):
        c = copy.deepcopy(synthetic_case.C); c["labels"] = {"first": {"KO": "먼저 할 일", "EN": "Do first"}}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",)):
            o = pathlib.Path(t) / "x"; build_case.build(c, o); self.assertIn("Do first", text(o / "SYN01_B_EN.docx"))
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
    def test_platform_verdict_may_be_absent_but_not_ours(self):
        c = copy.deepcopy(synthetic_case.C); a = c["alerts"][0]; c["alerts"][0] = a[:4] + ("NONE",) + a[5:]; build_case.check(c); self.bad(lambda c: c["alerts"].__setitem__(0, c["alerts"][0][:5] + ("NONE",) + c["alerts"][0][6:]))
    def test_long_alert_list_stays_on_the_slide(self):
        c = copy.deepcopy(synthetic_case.C); a, r = c["alerts"][0], c["ledger"][0]; n = [str(i) for i in range(1, 15)]
        c["alerts"] = [(i,) + a[1:] for i in n]; c["ledger"] = [(i,) + r[1:] for i in n]
        with tempfile.TemporaryDirectory() as t, mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",)):
            o = pathlib.Path(t) / "x"; c["verdict_note"] = {"KO": "가상 판정입니다.", "EN": "Fictional verdicts."}; build_case.build(c, o); p = Presentation(o / "SYN01_C_EN.pptx"); seen = 0
            for sl in p.slides:
                for h in sl.shapes:
                    if h.has_table: self.assertLessEqual(h.top + sum(x.height for x in h.table.rows), 7.0 * 914400); seen += sum(a[2] == x.cells[2].text for x in h.table.rows if len(x.cells) > 6)
            self.assertEqual(seen, 14)
    def test_arrow_to_the_left_starts_and_ends_on_the_boxes(self):
        self.assertEqual(flow.anchors((50, 5, 20, 10), (2, 5, 20, 10)), ((50, 10), (22, 10)))
    def test_rejects_verdict_count_that_no_longer_fits(self): self.bad(lambda c: c.update(alert_title={"KO": "Alert 중 9건은 오탐입니다", "EN": "Nine false positives"}))
    def test_rejects_unknown_verdict(self): self.bad(lambda c: c["alerts"].__setitem__(0, c["alerts"][0][:5] + ("MAYBE",) + c["alerts"][0][6:]))
    def test_rejects_diagram_outside_area(self): self.bad(lambda c: c["nodes"].__setitem__(0, c["nodes"][0][:2] + (30, 20, 11) + c["nodes"][0][5:]))
    def test_rejects_missing_capture(self): self.bad(lambda c: c["findings"][0].update(cap=("none.png", (0, 0, 0, 0), c["headline"])))

class PlainText(unittest.TestCase):
    def test_long_arrow_label_shrinks_and_an_impossible_one_stops(self):
        import render_deck as D
        def deck(label):
            c = copy.deepcopy(synthetic_case.C); a, b, _, ok = c["edges"][0]; c["edges"][0] = (a, b, label, ok); c["nodes"] = [(*n[:1], 33, *n[2:]) if n[0] == b else n for n in c["nodes"]]
            with tempfile.TemporaryDirectory() as t, FONT(): build_case.build(c, pathlib.Path(t) / "o"); f = next((pathlib.Path(t) / "o").glob("*_B_EN.pptx")); return [(s.text_frame.text, s.width / 914400, s.text_frame.paragraphs[0].runs[0].font.size.pt) for x in Presentation(f).slides for s in x.shapes if s.shape_type == 1 and s.text_frame.word_wrap is False][0]
        text, width, size = deck("1·2·4"); self.assertGreaterEqual(width + .001, D.label_width(text, size))
        with self.assertRaisesRegex(ValueError, "Arrow label"): deck("a label that is far too long for any arrow")
    def test_diagram_labels_in_two_languages_never_show_the_raw_value(self):
        import flow, matplotlib.axes as A
        c = copy.deepcopy(synthetic_case.C); a, b, _, ok = c["edges"][0]; c["edges"][0] = (a, b, {"KO": "저장소", "EN": "Store"}, ok); seen = []; text = A.Axes.text
        with tempfile.TemporaryDirectory() as t, FONT(), mock.patch.object(A.Axes, "text", lambda s, x, y, v, *p, **k: (seen.append(v), text(s, x, y, v, *p, **k))[1]): flow.png(c, "KO", str(pathlib.Path(t) / "f.png"))
        self.assertIn("저장소", seen); self.assertTrue(all(isinstance(v, str) and "{" not in v for v in seen))
    def test_finding_with_table_and_capture_is_refused(self):
        c = copy.deepcopy(synthetic_case.C); f = next(x for x in c["findings"] if "table" in x); f["cap"] = ("x.png", (0, 0, 0, 0), "x")
        with tempfile.TemporaryDirectory() as t, FONT(), self.assertRaisesRegex(ValueError, "one table or one capture"): build_case.build(c, pathlib.Path(t) / "o")
    def test_plain_strings_are_allowed_where_both_languages_are_equal(self):
        c = copy.deepcopy(synthetic_case.C); c["nodes"][0] = (*c["nodes"][0][:5], "PC-1", "192.0.2.10", *c["nodes"][0][7:]); c["findings"][0]["title"] = "PC-1"; c["strip"][0] = (c["strip"][0][0], c["strip"][0][1], "7 / 7", *c["strip"][0][3:])
        with tempfile.TemporaryDirectory() as t, FONT(): build_case.build(c, pathlib.Path(t) / "o")

class CorporateTemplate(unittest.TestCase):
    """A made-up master stands in for the private corporate file, which is never stored here."""
    def make(self, folder, layout, width=13.333):
        from pptx import Presentation; from pptx.util import Inches; import matplotlib.pyplot as plt
        logo = pathlib.Path(folder) / "logo.png"; plt.imsave(logo, [[(.1, .4, .8)] * 60] * 16)
        p = Presentation(); p.slide_width, p.slide_height = Inches(width), Inches(7.5)
        keep = next(x for x in p.slide_layouts if x.name == "Blank"); keep.name = layout
        for x in list(p.slide_layouts):
            if x.name == "Title Only" and layout != "Title Only": x.name = "Unused"
        part, rid = p.slide_master.part.get_or_add_image_part(str(logo)); pic = p.slide_master.shapes._spTree; from pptx.oxml.shapes.picture import CT_Picture
        pic.append(CT_Picture.new_pic(99, "Logo", "Made-up logo", rid, Inches(11), Inches(.2), Inches(1.5), Inches(.4)))
        p.slides.add_slide(keep).shapes.add_textbox(0, 0, Inches(3), Inches(1)).text_frame.text = "SAMPLE SLIDE"; f = pathlib.Path(folder) / "master.pptx"; p.save(f); return f, logo
    def test_master_kept_samples_removed_and_logo_in_word(self):
        import hashlib, zipfile; from docx import Document; from pptx import Presentation
        with tempfile.TemporaryDirectory() as t, FONT():
            f, logo = self.make(t, "SC Blank"); o = pathlib.Path(t) / "o"; build_case.build(synthetic_case.C, o, str(f), str(logo)); sha = lambda b: hashlib.sha256(b).hexdigest()
            for q in o.glob("*.pptx"):
                p = Presentation(q); self.assertEqual({s.slide_layout.name for s in p.slides}, {"SC Blank"}); body = " ".join(h.text_frame.text for s in p.slides for h in s.shapes if h.has_text_frame); self.assertNotIn("SAMPLE", body); self.assertIn(synthetic_case.C["headline"]["KO" if "_KO" in q.name else "EN"], body)
                with zipfile.ZipFile(f) as a, zipfile.ZipFile(q) as b: self.assertEqual(sha(a.read("ppt/slideMasters/slideMaster1.xml")), sha(b.read("ppt/slideMasters/slideMaster1.xml"))); self.assertEqual(sha(a.read("ppt/theme/theme1.xml")), sha(b.read("ppt/theme/theme1.xml")))
            for q in o.glob("*.docx"): self.assertEqual([sha(r.target_part.blob) for r in Document(q).sections[0].header.part.rels.values() if "image" in r.reltype], [sha(logo.read_bytes())])
    def test_stellar_layouts_give_cover_title_colours_and_page_number(self):
        import copy as cp, re, zipfile; from pptx import Presentation; from pptx.util import Inches; from docx import Document
        with tempfile.TemporaryDirectory() as t, FONT():
            f, logo = self.make(t, "Spare"); p = Presentation(f); by = {x.name: x for x in p.slide_layouts}; body = by["Section Header"]; front = by["Two Content"]; body.name, front.name = "SC Title Only", "4_Title Dark"
            for x in list(front.placeholders)[2:]: x._element.getparent().remove(x._element)
            for x in list(body.placeholders)[1:]:
                if x.placeholder_format.type != render_deck.PP_PLACEHOLDER.SLIDE_NUMBER: x._element.getparent().remove(x._element)
            p.core_properties.last_modified_by = "Some Editor"; p.save(f); raw = zipfile.ZipFile(f); m = pathlib.Path(t) / "m.pptx"
            with zipfile.ZipFile(m, "w") as z:
                for n in raw.namelist():
                    b = raw.read(n)
                    if n == "ppt/theme/theme1.xml": s = b.decode(); s = re.sub(r"<a:dk1>.*?</a:dk1>", '<a:dk1><a:srgbClr val="0B1020"/></a:dk1>', s, flags=re.S); b = re.sub(r"<a:dk2>.*?</a:dk2>", '<a:dk2><a:srgbClr val="1040D0"/></a:dk2>', s, flags=re.S).encode()
                    z.writestr(n, b)
            self.assertEqual(render_deck.theme(Presentation(m)), ("0B1020", "1040D0")); o = pathlib.Path(t) / "o"; build_case.build(synthetic_case.C, o, str(m), str(logo))
            for q in o.glob("*.pptx"):
                s = list(Presentation(q).slides); self.assertEqual(s[0].slide_layout.name, "4_Title Dark"); self.assertEqual({x.slide_layout.name for x in s[1:]}, {"SC Title Only"}); xml = zipfile.ZipFile(q).read("ppt/slides/slide2.xml").decode(); self.assertIn('type="slidenum"', xml); self.assertIn("0B1020", xml)
                meta = " ".join(zipfile.ZipFile(q).read(n).decode() for n in ("docProps/core.xml", "docProps/app.xml")); self.assertNotIn("Some Editor", meta); self.assertNotIn("TitlesOfParts", meta); self.assertIn("<cp:lastModifiedBy>AI-SOC Analyst<", meta)
                self.assertFalse([h.name for x in s for h in x.placeholders if h.has_text_frame and not h.text_frame.text.strip()])  # no empty box left over
            self.assertIn("1040D0", zipfile.ZipFile(o / "SYN01_B_KO.docx").read("word/document.xml").decode() if (o / "SYN01_B_KO.docx").exists() else zipfile.ZipFile(next(o.glob("*_B_KO.docx"))).read("word/document.xml").decode())
            build_case.build(synthetic_case.C, pathlib.Path(t) / "plain"); self.assertNotIn("1040D0", zipfile.ZipFile(next((pathlib.Path(t) / "plain").glob("*_B_KO.docx"))).read("word/document.xml").decode())
    def test_wrong_template_or_logo_stops(self):
        with tempfile.TemporaryDirectory() as t, FONT():
            for n, (f, l) in enumerate([(self.make(t, "Other")[0], None), (self.make(t, "SC Blank", 10)[0], None), (None, "missing.png")]):
                with self.assertRaises(ValueError): build_case.build(synthetic_case.C, pathlib.Path(t) / f"x{n}", f and str(f), l)
                self.assertFalse((pathlib.Path(t) / f"x{n}").exists())

if __name__ == "__main__": unittest.main()
