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
)
from test_mixed_office import make_assets


class CaseLayoutFlowTests(unittest.TestCase):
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
