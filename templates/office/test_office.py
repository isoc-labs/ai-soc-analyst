import copy, hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
from PIL import Image
from render_office import validate, make_doc, make_deck

FIXTURE=Path(__file__).with_name('synthetic_bundle.json')
class OfficeValidation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'bundle'; self.root.mkdir()
        self.b=json.loads(FIXTURE.read_text())
        self.p=self.root/'sample.png'; Image.new('RGB',(320,180),'white').save(self.p)
        self.e={'id':'E1','file':'sample.png','sha256':hashlib.sha256(self.p.read_bytes()).hexdigest(),'caption':'Synthetic fixture only','source':'Synthetic test image','verification':'LOCAL_HASH_ONLY'}
        self.b['evidence']=[self.e]
        for v in self.b['languages'].values(): v['featured_evidence']=['E1']
    def reject(self, mutate):
        mutate(self.b)
        with self.assertRaises((ValueError, OSError)): validate(self.b,self.root)
    def test_valid(self): self.assertEqual(validate(self.b,self.root)['E1'],self.p)
    def test_hash_mismatch(self): self.reject(lambda b:b['evidence'][0].update(sha256='0'*64))
    def test_path_escape(self):
        outside=self.root.parent/'outside.png'; outside.write_bytes(self.p.read_bytes())
        self.reject(lambda b:b['evidence'][0].update(file='../outside.png'))
    def test_symlink_escape(self):
        outside=self.root.parent/'outside.png'; outside.write_bytes(self.p.read_bytes()); (self.root/'link.png').symlink_to(outside)
        self.reject(lambda b:b['evidence'][0].update(file='link.png'))
    def test_unknown_ref(self): self.reject(lambda b:b['languages']['KO'].update(featured_evidence=['E999']))
    def test_duplicate_evidence(self): self.reject(lambda b:b['evidence'].append(copy.deepcopy(self.e)))
    def test_alert_count(self): self.reject(lambda b:b.update(alert_total=2))
    def test_duplicate_alert(self): self.reject(lambda b:(b['alerts'].append(copy.deepcopy(b['alerts'][0])),b.update(alert_total=2)))
    def test_executed_response(self): self.reject(lambda b:b.update(response_state='EXECUTED'))
    def test_language_alert_missing(self): self.reject(lambda b:b['languages']['EN'].update(alert_text={}))
    def test_missing_owner(self): self.reject(lambda b:b['languages']['KO']['actions'][0].update(owner=''))
    def test_unknown_language(self): self.reject(lambda b:b['languages'].update(OTHER=copy.deepcopy(b['languages']['EN'])))
    def test_empty_actions(self): self.reject(lambda b:b['languages']['EN'].update(actions=[]))
    def test_space_owner(self): self.reject(lambda b:b['languages']['KO']['actions'][0].update(owner='  '))
    def test_absolute_evidence_path(self): self.reject(lambda b:b['evidence'][0].update(file=str(self.p)))
    def test_fake_png(self):
        self.p.write_bytes(b'not a PNG'); self.e['sha256']=hashlib.sha256(self.p.read_bytes()).hexdigest()
        self.reject(lambda b:None)
    def test_unsubstantiated_mcp_verification(self): self.reject(lambda b:b['evidence'][0].update(verification='MCP_HASH_MATCH'))
    def test_action_count_parity(self): self.reject(lambda b:b['languages']['EN']['actions'].append(copy.deepcopy(b['languages']['EN']['actions'][0])))
    def test_office_media_integrity(self):
        ev=validate(self.b,self.root); out=self.root/'out';out.mkdir()
        for lang,v in self.b['languages'].items():
            for aud in ('customer','analyst'): make_doc(self.b,v,lang,aud,ev,out)
            make_deck(self.b,v,lang,out)
        files=list(out.iterdir());self.assertEqual(len(files),6)
        for f in files:
            with zipfile.ZipFile(f) as z:
                self.assertIsNone(z.testzip())
                if f.suffix=='.docx':
                    images=[z.read(n) for n in z.namelist() if n.startswith('word/media/')]
                    self.assertIn(self.p.read_bytes(),images)
if __name__=='__main__': unittest.main()
