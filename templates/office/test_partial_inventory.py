"""Unknown-denominator Case regression; fictional scoped evidence only."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from build_mixed_fixture import build
from test_mixed_office import ROOT, PACK, VALIDATOR, make_assets, content_text
from docx import Document
from pptx import Presentation
from render_evidence import CATALOG_AUDIENCES, scope_line
from render_branded_partial import validate

def partial_fixture():
    l=build(json.loads(PACK.read_text(encoding="utf-8")))
    s=l["scope"]
    s.update(inventory_basis="PARTIAL_INVENTORY", expected_total=None,
             inventory_gap_claim_id="C-INVENTORY", inventory_coverage_id="Q-INVENTORY")
    l["coverage"].append(dict(id="Q-INVENTORY",source="Fictional partial inventory",
        filters="Known IDs only, pagination incomplete",limitations="Overall alert total not supplied",
        zone="UTC",status="PERFORMED",start="2026-01-01T00:00:00Z",end=s["snapshot"],result_count=4))
    l["claims"].append(dict(id="C-INVENTORY",entity_id="CASE-SCOPE",statement="Total alert population unknown.",
        status="UNKNOWN",observation_ids=[],contrary_ids=[],missing=["Complete inventory and authoritative total"],negative=False))
    l["decisions"][0]["claim_ids"].append("C-INVENTORY")
    l["actions"][-1]["reason_claim_ids"].append("C-INVENTORY")
    for lang in ("KO","EN"):
        for v in l["views"][lang].values():
            v["claim_ids"].append("C-INVENTORY")
            v["claim_text"]["C-INVENTORY"]="전체 Alert 수 미확인. 확인된 ID만 조사 범위에 포함." if lang=="KO" else "Total alert population unknown. Scope limited to known IDs."
    return l

class PartialInventoryTests(unittest.TestCase):
    def test_partial_catalog(self):
        l=partial_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); ledger=root/"ledger.json"
            ledger.write_text(json.dumps(l,ensure_ascii=False),encoding="utf-8")
            self.assertEqual(validate(ledger,VALIDATOR)["alerts"],4)
            master,logos=make_assets(root)
            out=root/"catalog"
            cmd=[sys.executable,str(ROOT/"render_evidence.py"),str(ledger),"--validator",str(VALIDATOR),"--template",str(master),"--logos",str(logos),"--output",str(out),"--catalog"]
            subprocess.run(cmd,check=True)
            self.assertEqual(len(json.loads((out/"output_sha256.json").read_text())),12)
            for lang in ("KO","EN"):
                for aud in CATALOG_AUDIENCES.values():
                    for ext in ("docx","pptx"):
                        f=out/f"{l['scope']['case_id']}_{aud}_{lang}.{ext}"
                        t,_=content_text(f)
                        if ext=="docx":
                            first="\n".join(p.text for p in Document(f).paragraphs[:8])
                        else:
                            first="\n".join(sh.text for sh in Presentation(f).slides[0].shapes if sh.has_text_frame)
                        self.assertIn(scope_line(l,lang),first)
                        self.assertIn("전체 수 미확인" if lang=="KO" else "total unknown",first)
                        self.assertNotIn("4/4",first)
                        self.assertIn("일부 대상 침해 확인 / 전체 범위 미확인" if lang=="KO" else "Scoped compromise confirmed / wider impact unknown",first)
                        self.assertIn("C-INVENTORY",t)
                        for marker in ("AL1 / HOST-A","AL2 / WEB-A","AL3 / SCAN-TARGET-A","AL4 / UNASSESSED","TP / SUCCESS_CONFIRMED / HIGH","TP / BLOCKED_OBSERVED / HIGH"):
                            self.assertIn(marker,t)
            # Historical small pilot is intentionally not an alternate path.
            old=subprocess.run([sys.executable,str(ROOT/"render_branded_partial.py"),str(ledger),"--validator",str(VALIDATOR),"--template",str(master),"--logos",str(logos),"--output",str(root/"old")],capture_output=True)
            self.assertNotEqual(old.returncode,0)
            self.assertIn(b"bounded inventory accounting",old.stderr)
            self.assertFalse((root/"old").exists())

    def test_inconclusive_without_scoped_effect(self):
        l=json.loads((VALIDATOR.parent/"synthetic_ledger.json").read_text())
        s=l["scope"]
        s.update(inventory_basis="PARTIAL_INVENTORY",expected_total=None,
                 inventory_gap_claim_id="C-INVENTORY",inventory_coverage_id="Q-INVENTORY")
        l["coverage"].append(dict(id="Q-INVENTORY",source="Fictional partial list",
            filters="AL1 known, remaining list not obtained",limitations="Total unknown",
            zone="UTC",status="PERFORMED",start="2026-01-01T00:00:00Z",end=s["snapshot"],result_count=1))
        l["claims"].append(dict(id="C-INVENTORY",entity_id="H1",statement="Total unknown",
            status="UNKNOWN",observation_ids=[],contrary_ids=[],missing=["Complete inventory"],negative=False))
        l["decisions"][0]["claim_ids"].append("C-INVENTORY")
        l["actions"][0]["reason_claim_ids"].append("C-INVENTORY")
        for lang in ("KO","EN"):
            for v in l["views"][lang].values():
                v["claim_ids"].append("C-INVENTORY")
                v["claim_text"]["C-INVENTORY"]="전체 수 미확인" if lang=="KO" else "Total unknown"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"ledger.json";p.write_text(json.dumps(l),encoding="utf-8")
            self.assertEqual(validate(p,VALIDATOR)["alerts"],1)
            self.assertIn("total unknown",scope_line(l,"EN"))

    def test_zero_known_ids_are_unknown_not_zero_alerts(self):
        l=partial_fixture()
        l['scope'].update(accessible_alert_ids=[],unavailable_alert_ids=[])
        q=l['coverage'][-1];q.update(result_count=0,filters='No individual ID retrieved; denominator unknown')
        l['decisions']=[d for d in l['decisions'] if d['scope_type']=='CASE']
        l['decisions'][0].update(verdict='INCONCLUSIVE',outcome='UNKNOWN',local_effect_decision_ids=[])
        gap=next(c for c in l['claims'] if c['id']=='C-INVENTORY')
        gap['observation_ids']=['O-INVENTORY']
        l['observations'].append(dict(id='O-INVENTORY',record_id='SYN-LIST',entity_id=gap['entity_id'],
            field='inventory availability',value='List returned no individual IDs; true total unknown',
            unit='UI observation',coverage_id=q['id'],source_type='ANALYST_OBSERVATION',
            original_time=None,display_time=None,capture_time=None,evidence_id=None))
        for lang in ('KO','EN'):
            for v in l['views'][lang].values():v['decision_ids']=[l['decisions'][0]['id']]
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Path(tmp)/'ledger.json'
            ledger.write_text(json.dumps(l),encoding='utf-8')
            self.assertEqual(validate(ledger,VALIDATOR)['alerts'],0)
            self.assertIn('total unknown',scope_line(l,'EN'))
            self.assertNotIn('0/0',scope_line(l,'EN'))
            self.assertIn('개별 Alert ID 미확보',scope_line(l,'KO'))
            mutations=[
                lambda x:x.pop('scope_contract'),
                lambda x:x['decisions'][0].update(verdict='TP'),
                lambda x:x['decisions'][0].update(outcome='SUCCESS_CONFIRMED'),
                lambda x:next(c for c in x['claims'] if c['id']=='C-INVENTORY').update(observation_ids=[]),
                lambda x:x['observations'][-1].update(source_type='VENDOR_ASSERTION'),
                lambda x:x['coverage'][-1].update(result_count=1),
                lambda x:x['claims'].append(dict(id='C-FALSE-NEGATIVE',entity_id=gap['entity_id'],statement='No event',status='OBSERVED',observation_ids=['O-INVENTORY'],contrary_ids=[],missing=[],negative=True,coverage_id=q['id'])),
                lambda x:x['decisions'].append(dict(x['decisions'][0],id='D-LOCAL',scope_type='ENTITY_ACTION',scope_id=gap['entity_id'])),
            ]
            for i,mutate in enumerate(mutations):
                bad=copy.deepcopy(l);mutate(bad);ledger.write_text(json.dumps(bad),encoding='utf-8')
                with self.subTest(i=i),self.assertRaises(subprocess.CalledProcessError):validate(ledger,VALIDATOR)

    def test_mutations_rejected(self):
        mutations=[
            lambda l:l["scope"].update(expected_total=4),
            lambda l:l["scope"].update(status="COMPLETE"),
            lambda l:l["scope"].pop("inventory_basis"),
            lambda l:l["scope"].update(inventory_gap_claim_id="C-NOT-EXIST"),
            lambda l:l["scope"].update(inventory_coverage_id="Q-AL4"),
            lambda l:l["coverage"][-1].update(result_count=0),
            lambda l:l["decisions"][0].update(outcome="SUCCESS_CONFIRMED"),
            lambda l:l["decisions"][0].update(verdict="FP"),
            lambda l:l["decisions"][0].update(verdict="INCONCLUSIVE"),
            lambda l:l.pop("scope_contract"),
            lambda l:l["actions"][-1]["reason_claim_ids"].remove("C-INVENTORY"),
            lambda l:l["decisions"][0]["claim_ids"].remove("C-INVENTORY"),
            lambda l:l["scope"].update(expected_real_alert_count=None),
            lambda l:l["decisions"].pop(),
        ]
        def omit_gap(l):
            for lang in ("KO","EN"):
                v=l["views"][lang]["executive"]
                v["claim_ids"].remove("C-INVENTORY")
                del v["claim_text"]["C-INVENTORY"]
        def omit_known(l):
            for lang in ("KO","EN"):
                l["views"][lang]["executive"]["decision_ids"].remove("D-AL4")
        mutations.extend((omit_gap,omit_known))
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Path(tmp)/"ledger.json"
            for i,mutate in enumerate(mutations):
                l=partial_fixture();mutate(l);ledger.write_text(json.dumps(l),encoding="utf-8")
                with self.subTest(i=i),self.assertRaises(subprocess.CalledProcessError):
                    validate(ledger,VALIDATOR)

if __name__=="__main__":unittest.main()
