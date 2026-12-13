"""End-to-end renderer smoke on a neutral synthetic template; not visual QA."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches
from lxml import etree
from build_mixed_fixture import build

ROOT = Path(__file__).resolve().parent
PACK = ROOT / 'WORKED_FEW_SHOT_CASES_01.json'
VALIDATOR = ROOT / 'validate_ledger.mjs'
if not PACK.exists():
    PACK = ROOT.parents[1] / 'examples' / 'WORKED_FEW_SHOT_CASES_01.json'
if not VALIDATOR.exists():
    VALIDATOR = ROOT.parent / 'ledger' / 'validate_ledger.mjs'


def make_assets(root):
    p=Presentation()
    p.slide_width=Inches(13.333)
    p.slide_height=Inches(7.5)
    next(x for x in p.slide_layouts if x.name=='Blank').name='SC Blank'
    template=root/'synthetic_template.pptx'
    p.save(template)
    image=Image.new('RGB',(480,110),'white')
    ImageDraw.Draw(image).text((15,25),'SYNTHETIC QA - NOT CUSTOMER BRAND',fill='black')
    data=io.BytesIO();image.save(data,format='PNG')
    logos=root/'synthetic_logos.zip'
    with zipfile.ZipFile(logos,'w') as z:
        z.writestr('SC_Horizontal_full-color-black.png',data.getvalue())
    return template,logos


def content_text(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise AssertionError('Invalid Office ZIP')
        parts=['word/document.xml'] if path.suffix=='.docx' else sorted(n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml'))
        return '\n'.join(''.join(etree.fromstring(z.read(n)).itertext()) for n in parts),len(parts)


class MixedOfficeTests(unittest.TestCase):
    def test_all_views_and_long_followup(self):
        l=build(json.loads(PACK.read_text(encoding='utf-8')))
        # Long non-priority completion text and a long non-summary heading:
        # neither may disappear from a report or alter canonical references.
        a=next(a for a in l['actions'] if a['id']=='A-SCAN')
        tail=' END-LONG-ACTION'
        a['completion']+=' ' + ('Retain exact bounded change evidence and review result. ' * 12) + tail
        a['localized']['EN']['completion']=a['completion']
        a['localized']['KO']['completion']+=' ' + ('승인 범위 및 검토 결과를 기록합니다. ' * 12) + tail
        for lang in ('KO','EN'):
            for view in l['views'][lang].values():
                view['claim_titles']={'F3-C1':('Authorized scan detail ' if lang=='EN' else '승인 점검 확인 내용 ')*12}
        with tempfile.TemporaryDirectory(prefix='mixed-office-') as td:
            root=Path(td);template,logos=make_assets(root)
            ledger=root/'ledger.json';ledger.write_text(json.dumps(l,ensure_ascii=False),encoding='utf-8')
            out=root/'out'
            subprocess.run([sys.executable,str(ROOT/'render_evidence.py'),str(ledger),'--validator',str(VALIDATOR),'--template',str(template),'--logos',str(logos),'--output',str(out)],check=True)
            files=sorted([*out.glob('*.docx'),*out.glob('*.pptx')])
            self.assertEqual(len(files),6)
            hashes=json.loads((out/'output_sha256.json').read_text())
            self.assertEqual(set(hashes),{p.name for p in files})
            details=[]
            for path in files:
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),hashes[path.name])
                txt,n=content_text(path)
                lang='KO' if '_KO.' in path.name else 'EN'
                # Check canonical role, target and closure/escalation refs in both languages.
                for a in l['actions']:
                    for field in ('id','role_id','target_id','completion_id','escalation_id'):
                        self.assertIn(a[field],txt,path.name+': '+field)
                for marker in ('AL1 / HOST-A','AL2 / WEB-A','AL3 / SCAN-TARGET-A','AL4 / UNASSESSED','TP / SUCCESS_CONFIRMED / HIGH','TP / BLOCKED_OBSERVED / HIGH','INCONCLUSIVE / UNKNOWN / UNKNOWN','END-LONG-ACTION'):
                    self.assertIn(marker,txt,path.name)
                self.assertIn('일부 대상 침해 확인' if lang=='KO' else 'Scoped compromise confirmed',txt)
                self.assertIn('전체 범위 미확인' if lang=='KO' else 'wider impact unknown',txt)
                details.append({'file':path.name,'xml_parts':n,'sha256':hashes[path.name]})
            print(json.dumps(details,ensure_ascii=False,indent=2))


if __name__=='__main__':
    unittest.main()
