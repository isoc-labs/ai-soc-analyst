"""Regression of portable package bytes, membership and archive safety.

Uses only committed authored resources in an isolated temporary directory.
Run from a checked-out repository: python skills/soc-analyst-report/test_skill_bundle.py
"""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

import build_skill_bundle as pack


class PortableBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="soc-skill-test-")
        cls.root = Path(cls.tmp.name)
        cls.commit = pack.git("rev-parse", "HEAD").decode().strip()
        cls.archive = cls.root / "skill.zip"
        cls.result = pack.build(cls.commit, cls.archive)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exact_reproducibility_and_manifest(self):
        second = self.root / "second.zip"
        self.assertEqual(pack.build(self.commit, second), self.result)
        self.assertEqual(second.read_bytes(), self.archive.read_bytes())
        self.assertEqual(pack.verify(self.archive), self.result)
        self.assertEqual(self.result["source_commit"], self.commit)
        self.assertEqual(self.result["files"], len(pack.FILES))
        self.assertEqual(self.result["archive_sha256"],
                         hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.assertEqual(self.result["status"], "STRUCTURAL_ONLY")
        self.assertFalse(self.result["release_eligible"])
        with self.assertRaises(FileExistsError):
            pack.build(self.commit, self.archive)

    def test_reject_bad_archives(self):
        with zipfile.ZipFile(self.archive) as original:
            for mutation in ("tamper", "missing", "unexpected", "duplicate", "symlink", "traversal"):
                with self.subTest(mutation=mutation):
                    path = self.root / (mutation + ".zip")
                    with warnings.catch_warnings(), zipfile.ZipFile(path, "x") as z:
                        warnings.simplefilter("ignore", UserWarning)
                        for original_info in original.infolist():
                            raw = original.read(original_info.filename)
                            info = copy.copy(original_info)
                            if info.filename == pack.PREFIX + "SKILL.md":
                                if mutation == "missing":
                                    continue
                                if mutation == "tamper":
                                    raw += b"\nmodified\n"
                                if mutation == "symlink":
                                    info.external_attr = 0o120777 << 16
                            z.writestr(info, raw)
                        additions = {"unexpected": "raw_data.json", "duplicate": "SKILL.md",
                                     "traversal": "../outside.md"}
                        if mutation in additions:
                            pack.write_member(z, additions[mutation], b"bad")
                    with self.assertRaises((ValueError, zipfile.BadZipFile)):
                        pack.verify(path)


if __name__ == "__main__":
    unittest.main()
