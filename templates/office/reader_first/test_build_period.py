import copy, datetime as D, pathlib, tempfile, unittest
from unittest import mock
from docx import Document
from pptx import Presentation
import audit_reports, build_period, flow, render_deck, synthetic_period
from test_build_case import text
FONT = lambda: mock.patch.object(flow, "KOREAN", flow.KOREAN + ("DejaVu Sans",))  # structure test only

class BuildPeriod(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); cls.o = pathlib.Path(cls.t.name) / "o"
        with FONT(): build_period.build(synthetic_period.C, cls.o)
        cls.f = {p.name: text(p) for p in cls.o.iterdir()}
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    def bad(self, change):
        c = copy.deepcopy(synthetic_period.C); change(c)
        with tempfile.TemporaryDirectory() as t:
            o = pathlib.Path(t) / "x"
            with self.assertRaises(ValueError): build_period.build(c, o)
            self.assertFalse(o.exists())
    def test_twelve_files_with_headline_and_missing_measures(self):
        self.assertEqual(len(self.f), 12)
        for n, t in self.f.items():
            l = "KO" if "_KO" in n else "EN"; self.assertIn(synthetic_period.C["headline"][l], t, n)
            if n.endswith("docx"): self.assertIn(synthetic_period.C["unmeasured"][0][1][l], t, n)
    def test_analyst_list_only_in_c(self):
        for n, t in self.f.items(): (self.assertIn if "_C_" in n else self.assertNotIn)(synthetic_period.C["sections"][1]["title"]["KO" if "_KO" in n else "EN"], t, n)
    def test_deck_chart_is_native_and_matches_source(self):
        ch = [h.chart for s in Presentation(self.o / "SYNW01_B_EN.pptx").slides for h in s.shapes if h.has_chart]
        self.assertEqual([tuple(int(v) for v in s.values) for s in ch[0].plots[0].series], [(0, 1), (1, 0), (1, 2)])
        self.assertIn("(3)", list(ch[0].plots[0].categories)[1])
    def test_long_table_is_split_without_losing_rows(self):
        c = copy.deepcopy(synthetic_period.C); s = c["sections"][1]; s["table"] = s["table"][:1] + [(f"R{i}", "M") for i in range(20)]
        with tempfile.TemporaryDirectory() as t, FONT():
            o = pathlib.Path(t) / "x"; build_period.build(c, o); got = []
            for sl in Presentation(o / "SYNW01_C_EN.pptx").slides:
                for h in sl.shapes:
                    if h.has_table: self.assertLessEqual(h.top + sum(r.height for r in h.table.rows), 7.0 * 914400); got += [r.cells[0].text for r in h.table.rows if r.cells[0].text.startswith("R")]
        self.assertEqual(got, [f"R{i}" for i in range(20)])
    def test_thin_chart_segment_shows_no_cut_number(self):
        c = {**copy.deepcopy(synthetic_period.C), "logo": None}
        s = render_deck.Deck(c, "EN"); f = build_period.chart_native(s, s.p.slides.add_slide(s.p.slide_layouts[6]), {"kind": "stack", "cats": ["A", "B"], "series": [("x", "C", [98, 40]), ("y", "L", [2, 60])], "note": "n"}, 1, 1, 6, 4)
        self.assertEqual({q.data_labels.number_format for q in f.plots[0].series}, {'[>=6]#,##0;""'})
    def test_word_footer(self): self.assertIn("Weekly", Document(self.o / "SYNW01_B_EN.docx").sections[0].footer.paragraphs[0].text)
    def test_stops_on_number_mismatch(self): self.bad(lambda c: c["checks"].append(("total", 7, 8)))
    def test_stops_without_number_checks(self): self.bad(lambda c: c["checks"].clear())
    def test_stops_when_missing_measures_are_not_stated(self): self.bad(lambda c: c["unmeasured"].clear())
    def test_stops_on_uneven_table(self): self.bad(lambda c: c["sections"][1]["table"].append(("only one",)))
    def test_stops_on_chart_length(self): self.bad(lambda c: c["sections"][0]["chart"]["cats"].pop())
    def test_stops_on_missing_translation(self): self.bad(lambda c: c["headline"].update(EN=""))
    def test_split_table_is_numbered_from_the_first_slide(self):
        c = copy.deepcopy(synthetic_period.C); s = c["sections"][1]; s["table"] = s["table"][:1] + [(f"R{i}", "M") for i in range(20)]
        with tempfile.TemporaryDirectory() as t, FONT(): o = pathlib.Path(t) / "x"; build_period.build(c, o); body = text(o / "SYNW01_C_EN.pptx")
        for n in (1, 2, 3): self.assertIn(f"New case list ({n}/3)", body)
    def test_unequal_periods_need_an_explanation(self):
        d = lambda m, x: D.datetime(2030, m, x); rec = [D.datetime(2030, 7, 16) + D.timedelta(n) for n in range(47)]; cmp = dict(previous=(d(7, 1), d(8, 1)), current=(d(8, 1), d(9, 1)), records=rec)
        self.assertEqual(build_period.compare_gaps(**cmp), ["previous period starts before the first record (2030-07-16)"])
        self.assertEqual(build_period.compare_gaps((d(7, 16), d(8, 1)), (d(8, 16), d(9, 1)), rec), [])
        self.assertIn("days in a row without a record", build_period.compare_gaps((d(8, 1), d(8, 8)), (d(8, 8), d(8, 15)), [x for x in rec if x.day not in (9, 10, 11, 12, 13)])[0])
        self.assertIn("lengths differ", build_period.compare_gaps((d(7, 16), d(8, 1)), (d(8, 1), d(9, 1)), rec)[0])
        self.bad(lambda c: c.update(compare=cmp)); c = copy.deepcopy(synthetic_period.C); c["compare"] = {**cmp, "note": synthetic_period.L("기간이 다릅니다.", "The periods differ.")}
        with tempfile.TemporaryDirectory() as t, FONT(): o = pathlib.Path(t) / "x"; build_period.build(c, o); self.assertIn("The periods differ.", text(o / "SYNW01_B_EN.docx"))
    def test_section_for_one_format_only(self):
        c = copy.deepcopy(synthetic_period.C); c["sections"][1]["only"] = "docx"; title = c["sections"][1]["title"]["EN"]
        with tempfile.TemporaryDirectory() as t, FONT(): o = pathlib.Path(t) / "x"; build_period.build(c, o); self.assertIn(title, text(o / "SYNW01_C_EN.docx")); self.assertNotIn(title, text(o / "SYNW01_C_EN.pptx"))
        self.bad(lambda c: c["sections"][1].update(only="pdf"))
    def test_section_without_table_or_chart_keeps_its_text(self):
        c = copy.deepcopy(synthetic_period.C); c["sections"].append(dict(aud="C", title=synthetic_period.L("본문만", "Text only"), text=synthetic_period.L("이 문장은 보여야 합니다.", "This sentence must be visible.")))
        with tempfile.TemporaryDirectory() as t, FONT(): o = pathlib.Path(t) / "x"; build_period.build(c, o); self.assertIn("This sentence must be visible.", text(o / "SYNW01_C_EN.pptx"))
    def test_long_text_pushes_the_table_down(self):
        c = copy.deepcopy(synthetic_period.C); c["sections"][1]["text"] = synthetic_period.L("가나다라마바사 " * 45, "A long explanation of the list. " * 22)
        with tempfile.TemporaryDirectory() as t, FONT(): o = pathlib.Path(t) / "x"; build_period.build(c, o); self.assertEqual(audit_reports.overlaps(o / "SYNW01_C_EN.pptx") + audit_reports.overlaps(o / "SYNW01_C_KO.pptx"), [])
    def test_stops_on_a_first_page_that_is_too_long(self): self.bad(lambda c: c["headline"].update(EN="word " * 60))
    def test_replace_keeps_other_files_safe(self):
        with tempfile.TemporaryDirectory() as t, FONT():
            o = pathlib.Path(t) / "x"; build_period.build(synthetic_period.C, o)
            with self.assertRaises(FileExistsError): build_period.build(synthetic_period.C, o)
            build_period.build(synthetic_period.C, o, replace=True); (o / "notes.txt").write_text("keep")
            with self.assertRaises(FileExistsError): build_period.build(synthetic_period.C, o, replace=True)
            self.assertEqual((o / "notes.txt").read_text(), "keep"); self.assertEqual([p.name for p in o.parent.iterdir()], ["x"])
    def test_stops_on_unknown_period(self): self.bad(lambda c: c.update(period="fortnight"))
    def test_korean_table_rows_leave_room_for_taller_type(self):
        import render_deck as d
        ko, en = d.row_height(["가" * 60], [3], 12, .1), d.row_height(["a" * 120], [3], 12, .1); self.assertGreater(ko / d.lines("가" * 60, 12, 2.84), en / d.lines("a" * 120, 12, 2.84))

if __name__ == "__main__": unittest.main()
