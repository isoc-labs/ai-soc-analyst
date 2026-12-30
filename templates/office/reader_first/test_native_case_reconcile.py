import csv, copy, hashlib, json, tempfile, unittest
from pathlib import Path
from native_case_reconcile import reconcile

class NativeReconcileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.csv=self.root/"case.csv";self.inv=self.root/"inventory.json";self.man=self.root/"manifest.json"
        self.tenant="fictional"
        self.rows=[{"Stellar Uuid":"a1","Stellar Index Id":"alert-index","Tenant ID":self.tenant,
                    "Original ID":"o1","Original Index":"original-index","Timestamp Utc":"2026-01-01 09:00:00",
                    "Source IP":"192.0.2.5","Destination IP":"192.0.2.20","Destination Port":"22","Login Result":"fail"}]
        self.inventory={"status":"OK","data":{"selected_tenant_id":self.tenant,"reported_alert_count":1,
            "pages":[{"associated_alerts":[{"id":"a1","index":"alert-index","tenantid":self.tenant}]}]}}
        self.doc={"format":"reach-native-soc-report-v1","operation":"internal.soc.selected_alert","parameters":{"id":"a1","index":"alert-index","selected_tenant_id":self.tenant,"include_source":True},
            "result":{"status":"OK","data":{"id":"a1","index":"alert-index","selected_tenant_id":self.tenant,
            "original_event":{"id":"o1","index":"original-index","tenantid":self.tenant,"state":"read",
            "source":{"tenantid":self.tenant,"timestamp":1767225600000,"srcip":"192.0.2.5","dstip":"192.0.2.20","dstport":22,"login_result":"fail"}}}}}
    def tearDown(self):self.tmp.cleanup()
    def fixture(self, docs=None):
        with self.csv.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(self.rows[0]));w.writeheader();w.writerows(self.rows)
        self.inv.write_text(json.dumps(self.inventory))
        receipts=[]
        for i,d in enumerate([self.doc] if docs is None else docs):
            p=self.root/f"receipt-{i}.json"; raw=json.dumps(d).encode();p.write_bytes(raw)
            receipts.append({"file":p.name,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)})
        self.man.write_text(json.dumps({"receipts":receipts}))
    def check(self):
        return reconcile(self.csv,self.inv,self.man,self.tenant)
    def test_field_match_not_independent_judgment(self):
        self.fixture();r=self.check();self.assertEqual(r["status"],"OBSERVED_FIELDS_MATCHED")
        self.assertEqual(r["distinct_originals"],1);self.assertEqual(r["field_checks"],5)
        self.assertEqual(r["upstream_completeness"],"unverified");self.assertFalse(r["independent_verdict_verified"])
    def test_distinct_originals_deduplicate(self):
        row=copy.deepcopy(self.rows[0]);row["Stellar Uuid"]="a2";self.rows.append(row)
        self.inventory["data"]["reported_alert_count"]=2
        self.inventory["data"]["pages"][0]["associated_alerts"].append({"id":"a2","index":"alert-index","tenantid":self.tenant})
        d=copy.deepcopy(self.doc);d["parameters"]["id"]="a2";d["result"]["data"]["id"]="a2"
        self.fixture([self.doc,d]);r=self.check();self.assertEqual(r["status"],"OBSERVED_FIELDS_MATCHED");self.assertEqual(r["distinct_originals"],1)
    def test_failed_login_not_matched_as_success(self):
        self.doc["result"]["data"]["original_event"]["source"]["login_result"]="success";self.fixture();r=self.check()
        self.assertEqual(r["status"],"PARTIAL");self.assertIn("Login Result",r["details"][0]["conflicts"])
    def test_missing_original_source(self):
        self.doc["result"]["data"]["original_event"]["state"]="unavailable";self.fixture();self.assertEqual(self.check()["counts"],{"source_unavailable":1})
    def test_receipt_digest(self):
        self.fixture();p=self.root/"receipt-0.json";p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"digest mismatch"):self.check()
    def test_wrong_original_tenant(self):
        self.doc["result"]["data"]["original_event"]["source"]["tenantid"]="different";self.fixture()
        with self.assertRaisesRegex(ValueError,"original tenant mismatch"):self.check()
    def test_inventory_count_mismatch(self):
        self.inventory["data"]["reported_alert_count"]=2;self.fixture();self.assertEqual(self.check()["status"],"PARTIAL")
    def test_missing_detail(self):
        self.fixture([]);self.assertEqual(self.check()["counts"],{"missing_detail":1})
    def test_exact_original_identity_conflict(self):
        self.doc["result"]["data"]["original_event"]["id"]="other";self.fixture();self.assertIn("original_identity",self.check()["details"][0]["conflicts"])
    def test_duplicate_inventory(self):
        self.inventory["data"]["pages"][0]["associated_alerts"]*=2;self.fixture()
        with self.assertRaisesRegex(ValueError,"duplicate inventory"):self.check()
    def test_exact_live_receipt_format(self):
        self.doc["operation"]="soc.case.inventory";self.fixture()
        with self.assertRaisesRegex(ValueError,"wrong operation"):self.check()
    def test_missing_source_request(self):
        self.doc["parameters"]["include_source"]=False;self.fixture()
        with self.assertRaisesRegex(ValueError,"did not request"):self.check()
    def test_unprojected_source_field_is_not_conflict(self):
        self.rows[0]["Login Result"]="";self.fixture();r=self.check()
        self.assertEqual(r["status"],"OBSERVED_FIELDS_MATCHED")
        self.assertIn("Login Result",r["details"][0]["unprojected_fields"])
    def test_vendor_specific_status_and_host_fields(self):
        self.rows[0].update({"Computer Name":"fictional-host","Sentinelone Threatinfo Mitigationstatus":"mitigated"})
        o=self.doc["result"]["data"]["original_event"]["source"]
        o.update({"computer_name":"fictional-host","sentinelone":{"threatInfo":{"mitigationStatus":"mitigated"}}})
        self.fixture();r=self.check()
        self.assertEqual(r["status"],"OBSERVED_FIELDS_MATCHED")
        self.assertIn("Sentinelone Threatinfo Mitigationstatus",r["details"][0]["fields_checked"])
        o["sentinelone"]["threatInfo"]["mitigationStatus"]="not_mitigated";self.fixture()
        self.assertIn("Sentinelone Threatinfo Mitigationstatus",self.check()["details"][0]["conflicts"])
    def test_timezone_conflict(self):
        self.rows[0]["Timestamp Utc"]="2026-01-01 00:00:00";self.fixture()
        self.assertIn("Timestamp Utc",self.check()["details"][0]["conflicts"])

if __name__=="__main__":unittest.main()
