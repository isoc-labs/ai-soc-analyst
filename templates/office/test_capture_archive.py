"""Synthetic-only archive checks; never embed tenant captures in Git."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from capture_archive import check, pack, verify


class CaptureArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.png = self.root / 'capture.png'
        Image.new('RGB', (24, 16), 'white').save(self.png)
        self.data = self.png.read_bytes()
        self.meta = dict(id='fictional-capture', site_id='fictional-site',
                         source_url='https://example.invalid/', captured_at='2026-01-01T00:00:00Z',
                         sha256=hashlib.sha256(self.data).hexdigest(), bytes=len(self.data),
                         mime_type='image/png', width=24, height=16)
        self.receipt = self.root / 'receipt.json'
        self.receipt.write_text(json.dumps(self.meta), encoding='utf-8')
        self.archive = self.root / 'capture.zip'

    def test_exact_round_trip_and_no_overwrite(self):
        self.assertEqual(pack(self.png, self.receipt, self.archive), self.meta['sha256'])
        self.assertEqual(verify(self.archive), self.meta['sha256'])
        with zipfile.ZipFile(self.archive) as z:
            self.assertEqual(z.read('original.png'), self.data)
            self.assertEqual(z.read('capture_receipt.json'), self.receipt.read_bytes())
        self.assertEqual(self.archive.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            pack(self.png, self.receipt, self.archive)

    def test_metadata_and_bytes_rejected(self):
        changes = [dict(sha256='0'*64), dict(bytes=0), dict(width=25),
                   dict(mime_type='image/jpeg'), dict(captured_at='2026-01-01T00:00:00'),
                   dict(source_url=''), dict(id='')]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(self.data, {**self.meta, **change})
        with self.assertRaises(ValueError):
            check(self.data + b'altered', self.meta)
        bad = b'not a PNG'
        with self.assertRaises(OSError):
            check(bad, {**self.meta, 'bytes':len(bad), 'sha256':hashlib.sha256(bad).hexdigest()})

    def test_archive_rejects_extra_member(self):
        pack(self.png, self.receipt, self.archive)
        with zipfile.ZipFile(self.archive, 'a') as z:
            z.writestr('../unrelated.txt', 'fictional')
        with self.assertRaises(ValueError):
            verify(self.archive)


if __name__ == '__main__':
    unittest.main()
