"""Synthetic regressions for range/row boundaries; no dataset identifiers."""
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from resume_guide_inventory import parse, range_check, get_chunk, digest, TOTAL, ETAG
from verify_guide_full_inventory import physical_lines, tail

def fixture():
    h=['OrgId','IncidentId','AlertId']+[f'F{i}' for i in range(43)]
    b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h)
    for pair,aid in [(('1','2'),'a'),(('1','2'),'a'),(('1','2'),'b'),(('9','9'),'c')]:
        w.writerow([*pair,aid,'한글, comma']+['']*42)
    return h,b.getvalue().encode('utf-8').rstrip(b'\n')

class ResumeTests(unittest.TestCase):
    def test_split_utf8_and_final_row(self):
        h,data=fixture();cut=data.index('한'.encode())+1
        sets={('1','2'):set()}
        header,carry,n,m=parse(data[:cut],sets)
        self.assertEqual(header,h);self.assertEqual((n,m),(0,0))
        header,carry,n,m=parse(carry+data[cut:],sets,h,final=True)
        self.assertEqual((n,m,carry),(4,3,b''));self.assertEqual(sets[('1','2')],{'a','b'})
    def test_bad_width_and_empty_alert_rejected(self):
        h,_=fixture()
        for row in (b'1,2,a\n',(','.join(['1','2','']+['']*43)+'\n').encode()):
            with self.subTest(row=row),self.assertRaises(ValueError):
                parse(row,{('1','2'):set()},h,final=True)
    def test_range_contract(self):
        good={'Content-Range':f'bytes 10-19/{TOTAL}','ETag':f'"{ETAG}"'}
        range_check(206,good,10,19)
        for status,headers in [(200,good),(206,{**good,'ETag':'other'}),(206,{**good,'Content-Range':f'bytes 9-19/{TOTAL}'}),(206,{**good,'Content-Encoding':'gzip'})]:
            with self.subTest(status=status,headers=headers),self.assertRaises(ValueError):
                range_check(status,headers,10,19)
    def test_receipt_resume_tamper_and_orphan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with patch('resume_guide_inventory.fetch',return_value=b'abcd') as f:
                self.assertEqual(get_chunk(p,10,13)[1]['sha256'],digest(b'abcd'))
                self.assertEqual(get_chunk(p,10,13)[0],b'abcd')
                f.assert_called_once()
            (p/'10-13.bin').write_bytes(b'abce')
            with self.assertRaises(ValueError):get_chunk(p,10,13)
            (p/'20-23.bin').write_bytes(b'abcd')
            with self.assertRaises(ValueError):get_chunk(p,20,23)
    def test_independent_partition_boundary(self):
        h,data=fixture();cut=data.index('한'.encode())+1
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a';b=Path(tmp)/'b';a.write_bytes(data[:cut]);b.write_bytes(data[cut:])
            self.assertEqual(list(csv.reader(physical_lines([a,b],b'',True),strict=True)),list(csv.reader(io.StringIO(data.decode()),strict=True)))
            self.assertEqual(list(csv.reader(physical_lines([b],tail(a),True),strict=True)),list(csv.reader(io.StringIO(data.decode()),strict=True))[1:])
if __name__=='__main__':unittest.main()
