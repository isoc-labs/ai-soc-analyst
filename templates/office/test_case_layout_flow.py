"""Lossless pagination regression for the evidence-aware Case renderer."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

from build_layout_fixture import build
from render_evidence import (
    CATALOG_AUDIENCES, bounded_segments, doc, group_layout, prepare, wrapped_rows,
    decision_word_widths, editorial_table,
)
from test_mixed_office import make_assets


class CaseLayoutFlowTests(unittest.TestCase):
    def test_long_alert_id_width_and_lossless_table(self):
        short=[["ID1","35","—","INCONCLUSIVE / UNKNOWN / LOW"]]
        long=[["synthetic-"+"0123456789abcdef"*4,"35","—","INCONCLUSIVE / UNKNOWN / LOW"]]
        self.assertEqual(decision_word_widths({},short),[1.45,.75,1.65,2.82])
        self.assertEqual(decision_word_widths({},long),[2.45,.65,1.15,2.42])
        self.assertEqual(decision_word_widths({"event_profile":"O365_FILE_ACTIVITY"},long),[2.8,1.2,1.35,1.32])
        self.assertEqual(decision_word_widths({"inventory_basis":"LAB_EVENT_EXPORT"},long),[1.15,.65,2.08,2.89])
        for lang in ("KO","EN"):
            d=Document()
            widths=decision_word_widths({},long)
            self.assertAlmostEqual(sum(widths),6.67)
            t=editorial_table(d,["ID","Score","Platform","Disposition"],long,lang,widths)
            self.assertEqual([c.text for c in t.rows[1].cells],long[0])
            self.assertAlmostEqual(t.rows[1].cells[0].width.inches,2.45,places=2)
            self.assertAlmostEqual(t.rows[1].cells[3].width.inches,2.42,places=2)

    def test_continuations_preserve_text_and_fit_vertical_budget(self):
        for body in (
            "\n".join(f"{i:02d} Source record / original text" for i in range(40)),
            "한글 원본 기록 및 증거 연결\n" * 60,
            "ID_" * 1000,
            "\n" * 80,
            "word " * 300,
        ):
            with self.subTest(length=len(body)):
                pages = group_layout([("C1", body)])
                self.assertEqual("".join(part for page in pages for _, part, _ in page), body)
                for page in pages:
                    self.assertLessEqual(sum(h for _, _, h in page), 4.90 + 1e-9)
                    for _, part, h in page:
                        self.assertLessEqual(len(part), 680)
                        self.assertLessEqual(wrapped_rows(part), 12)
                        self.assertAlmostEqual(h, .52 + .32 * wrapped_rows(part))
        label = "Long source title " * 30
        body = "unmodified content"
        self.assertEqual("".join(p for page in group_layout([(label, body)]) for _, p, _ in page),
                         label + "\n" + body)
        self.assertEqual(wrapped_rows("a\nb\nc"), 3)
        self.assertEqual("".join(bounded_segments("a\nb\nc " * 500)), "a\nb\nc " * 500)

    def test_short_evidence_block_natural_word_flow(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ledger_path = build(root / "fixture")
            ledger = json.loads(ledger_path.read_text())
            ev = prepare(ledger, ledger_path.parent)
            _, logos = make_assets(root)
            with zipfile.ZipFile(logos) as z:
                logo = z.read("SC_Horizontal_full-color-black.png")
            original = (ledger_path.parent / "synthetic.png").read_bytes()
            for lang in ("KO", "EN"):
                for style, aud in CATALOG_AUDIENCES.items():
                    with self.subTest(lang=lang, style=style):
                        doc(ledger, lang, aud, logo, ev, root, style)
                        f = root / f"{ledger['scope']['case_id']}_{aud}_{lang}.docx"
                        d = Document(f)
                        self.assertFalse(any(x.get(qn("w:type")) == "page" for x in d.element.body.iter(qn("w:br"))))
                        p = d.paragraphs
                        images = [i for i, x in enumerate(p) if list(x._p.iter(qn("w:drawing")))]
                        self.assertEqual(len(images), 1)
                        i = images[0]
                        self.assertTrue(p[i-1].paragraph_format.keep_with_next)
                        self.assertTrue(p[i].paragraph_format.keep_with_next)
                        self.assertIn("END-METADATA", p[i+1].text)
                        text = "\n".join(x.text for x in p)
                        self.assertIn("END-OF-LONG-CLAIM", text)
                        self.assertIn("Unresolved test discrepancy", text)
                        with zipfile.ZipFile(f) as z:
                            self.assertEqual(sum(z.read(n) == original for n in z.namelist() if n.startswith("word/media/")), 1)


if __name__ == "__main__":
    unittest.main()
