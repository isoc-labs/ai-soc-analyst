"""All three canonical report styles share the same authorized facts."""
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from test_mixed_office import ROOT, PACK, VALIDATOR, make_assets, content_text
from build_mixed_fixture import build
from render_evidence import prepare, report_rows, brief_links, detail_claims, style_label

class StyleSelection(unittest.TestCase):
    def test_styles_preserve_scope_and_references(self):
        l=build(json.loads(PACK.read_text(encoding='utf-8')))
        original=copy.deepcopy(l)
        for lang in ('KO','EN'):
            for v in l['views'][lang].values():
                expected=report_rows(l,v)
                for style in ('A','B','C'):
                    self.assertEqual(report_rows(l,v,style),expected)
                b=dict(brief_links(l,v,lang));c=dict(detail_claims(l,v,lang))
                self.assertEqual(set(b),set(v['claim_ids']));self.assertEqual(set(c),set(v['claim_ids']))
                for claim in l['claims']:
                    if claim['id'] not in b:continue
                    for i in claim['observation_ids']+claim['contrary_ids']:
                        self.assertIn(i,b[claim['id']]);self.assertIn(i,c[claim['id']])
                    for item in claim.get('missing',[]):self.assertIn(item,c[claim['id']])
        self.assertEqual(l,original)
        with self.assertRaises(ValueError):style_label('D','EN')
    def test_explicit_cli_all_styles(self):
        l=build(json.loads(PACK.read_text(encoding='utf-8')))
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);master,logos=make_assets(root);path=root/'ledger.json'
            path.write_text(json.dumps(l,ensure_ascii=False),encoding='utf-8')
            for style in ('A','B','C'):
                out=root/style
                subprocess.run([sys.executable,str(ROOT/'render_evidence.py'),str(path),'--validator',str(VALIDATOR),'--template',str(master),'--logos',str(logos),'--output',str(out),'--style',style],check=True)
                files=[*out.glob('*.docx'),*out.glob('*.pptx')]
                self.assertEqual(len(files),6)
                for f in files:
                    lang='KO' if '_KO.' in f.name else 'EN'
                    txt,_=content_text(f)
                    for marker in ('AL1 / HOST-A','AL2 / WEB-A','AL3 / SCAN-TARGET-A','AL4 / UNASSESSED','TP / SUCCESS_CONFIRMED / HIGH','TP / BLOCKED_OBSERVED / HIGH','INCONCLUSIVE / UNKNOWN / UNKNOWN'):
                        self.assertIn(marker,txt,f.name)
                    for a in l['actions']:
                        for key in ('id','role_id','target_id','completion_id','escalation_id'):
                            self.assertIn(a[key],txt,f.name)
                    if style!='B':self.assertIn(style_label(style,lang),txt)
                    if style=='C':self.assertIn('Missing discriminators' if lang=='EN' else '미확보 근거',txt)
                self.assertEqual(json.loads(path.read_text()),l)
            bad=subprocess.run([sys.executable,str(ROOT/'render_evidence.py'),str(path),'--validator',str(VALIDATOR),'--template',str(master),'--logos',str(logos),'--output',str(root/'D'),'--style','D'],capture_output=True)
            self.assertNotEqual(bad.returncode,0);self.assertFalse((root/'D').exists())
if __name__=='__main__':unittest.main()
