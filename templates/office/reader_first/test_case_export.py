import copy, pathlib, tempfile, unittest
from docx import Document
import build_case, case_export as X, synthetic_export_case as S
from test_build_case import FONT, text

class Export(unittest.TestCase):
    def setUp(self): self.c = copy.deepcopy(S.C)
    def test_alert_rows_come_from_the_export(self):
        a = X.expand(self.c)["alerts"]; self.assertEqual([r[:6] for r in a], [("1", "02:25:10", "Mass File Copy", 80, "TP", "TP"), ("2", "02:10:00", "Off-hours Login", 60, "NONE", "INC")])
    def test_original_time_is_utc_although_columns_use_the_browser_zone(self):
        self.assertEqual([r[2] for r in X.expand(self.c)["ledger"]], ["2030-01-02 17:25:09", "2030-01-02 17:09:58"])
        self.assertEqual(X.original_utc({"Receive Time": "2030-01-03 02:00:00"}, 0), "2030-01-03 02:00:00"); self.assertEqual(X.original_utc({}), "not recorded")
    def test_network_record_time_is_marked_as_arrival(self):
        r = {"Original Index": "aella-adr-2030.01.03-x", "Receive Time": "2030-01-03 02:00:00"}; self.assertTrue(X.arrival(r)); self.assertFalse(X.arrival({**r, "Original Index": "aella-wineventlog-2030.01.03-x"})); self.assertFalse(X.arrival({**r, "Event Data Utctime": "2030-01-02 17:00:00.000"})); self.assertFalse(X.arrival({"Original Index": "aella-adr-2030.01.03-x"}))
        m = {"Original Index": "aella-maltrace-2030.01.03-x", "Receive Time": "2030-01-03 10:05:00", "File Timestamp": "2030-01-03 10:01:00"}; self.assertEqual(X.original_utc(m), "2030-01-03 01:01:00"); self.assertFalse(X.arrival(m)); self.assertEqual(X.original_utc({**m, "Original Index": "aella-adr-x"}), "2030-01-03 01:05:00")
    def test_correlated_signature_is_tied_to_its_own_event(self):
        r = {"Source IP": "10.0.0.1", "Destination IP": "192.0.2.9", "Destination Port": "443", "IDS Signature": "EXPLOIT Demo", "Ids Action": "blocked", "Correlation Info Original Event Ids Signature": "EXPLOIT Demo", "Correlation Info Original Event Ids Action": "blocked", "Correlation Info Original Event Srcip": "10.0.0.1, 192.0.2.9", "Correlation Info Original Event Dstip": "192.0.2.9, 10.0.0.1"}
        s = X.key_fields(r); self.assertIn("earlier event 192.0.2.9 > 10.0.0.1: EXPLOIT Demo (blocked)", s); self.assertNotIn("IDS action", s)
    def test_every_alert_in_exactly_one_group(self):
        for n in ([], [1, 2], [2, 3]):
            c = copy.deepcopy(self.c); c["groups"][1]["n"] = n
            with self.assertRaises(ValueError): X.expand(c)
    def test_group_needs_confidence(self):
        self.c["groups"][0].pop("conf")
        with self.assertRaises(ValueError): X.expand(self.c)
    def test_wrong_fact_stops_the_build(self):
        for change, word in ((lambda c: c["checks"].append((2, "Event ID", "4625")), "4625"), (lambda c: c["checks"].clear(), "checks"), (lambda c: c["confirmed"].append(S.L("203.0.113.9 접속", "Contact with 203.0.113.9")), "203.0.113.9"), (lambda c: c["confirmed"].append(S.L("17:25:10 실행", "Ran at 17:25:10")), "17:25:10")):
            c = copy.deepcopy(self.c); change(c)
            with tempfile.TemporaryDirectory() as t:
                o = pathlib.Path(t) / "x"
                with self.assertRaisesRegex(ValueError, word): build_case.build(X.expand(c), o)
                self.assertFalse(o.exists())
    def test_calculated_value_needs_a_reason(self):
        self.c["confirmed"].append(S.L("합계 1,234건", "1,234 in total")); self.assertTrue(X.verify(self.c)[1]); self.c["derived"] = {"1,234": "sum"}; self.assertEqual(X.verify(self.c)[1], [])
    def test_office_time_is_already_utc(self): self.assertEqual(X.original_utc({"Office365 Creationtime": "2030-04-26 01:02:12", "Receive Time": "2030-04-26 10:05:00"}), "2030-04-26 01:02:12")
    def test_account_id_is_not_masked(self): self.assertEqual(X.mask("S-1-5-21-1000000001-2000000002-3000000003-500"), "S-1-5-21-1000000001-2000000002-3000000003-500")
    def test_failed_logon_is_shown_as_failed(self):
        t = X.key_fields({"Event ID": "4625", "Event Data Status": "0xc000006d", "Event Data Targetusername": "kim", "Event Data Logontype": "3", "Event Data Ipaddress": "192.0.2.9", "Record Number": "7", "Description": "has had a successful login"}); self.assertIn("logon FAILED 0xc000006d", t); self.assertNotIn("successful", t)
    def test_replaced_address_and_shared_record_are_found(self):
        r = {"Source IP": "10.0.0.5", "Src Tuples": "null.0.192.0.2.7", "Destination IP": "10.0.0.6", "Dst Tuples": "null.0.10.0.0.6", "Record Number": "9", "Event ID": "4624", "Process Id": "4", "Thread Id": "8"}
        self.assertEqual(X.original_ips(r), [("10.0.0.5", "192.0.2.7")]); self.assertEqual(X.same_event([r, {"Record Number": "0"}, r]), [([1, 3], ["log record number"])])
    def test_clock_time_must_be_in_an_original(self):
        bad = X.grounded({"summary": {"KO": "23:59에 시작", "EN": "Started at 08:15"}}, "2030-01-01 08:15:10")[1]; self.assertEqual(len(bad), 1); self.assertIn("23:59", bad[0])
    def test_secrets_are_masked(self):
        s = X.mask("net user bob Pa55word! /add; mimikatz /user:bob /ntlm:abcdef0123; $password = 'x y'; card 4111 1111 1111 1111; 2030-01-02 17:25:09"); [self.assertNotIn(x, s) for x in ("Pa55word!", "abcdef0123", "x y", "4111")]; self.assertIn("17:25:09", s); self.assertIn("bob", s)
    def test_replay_with_new_id_host_and_address_is_still_one_event(self):
        a = {"Original ID": "A" * 20, "Event ID": "1", "Event Data Processguid": "{AB-1}", "Computer Name": "simulator", "Source IP": "192.0.2.1"}; b = {**a, "Original ID": "B" * 20, "Event Data Processguid": "{ab-1}", "Computer Name": "server1", "Source IP": "192.0.2.9"}
        self.assertEqual(X.same_event([a, b, {**a, "Original ID": "C" * 20, "Event Data Processguid": "{AB-2}"}]), [([1, 2], ["process GUID"])])
    def test_platform_totals_and_inferred_logons_are_marked(self):
        self.assertTrue(X.counted({"Number Failed": "1852"})); self.assertFalse(X.counted({"Actual": "1"}))
        r = {"Alert Type": "External Brute-Forced Successful User Login", "Login Result": "success_brute_forced"}; self.assertTrue(X.inferred_logon(r)); self.assertTrue(X.inferred_logon({**r, "Event ID": "4625"})); self.assertFalse(X.inferred_logon({**r, "Event ID": "4624"}))
    def test_cloud_and_directory_records_show_the_result_not_platform_text(self):
        t = X.key_fields({"Activitydisplayname": "Read BitLocker key", "Result": "success", "Initiatedby User Id": "aaaaaaaa-0000-0000-0000-123456789abc", "Description": "stolen"}); self.assertIn("Read BitLocker key \u00b7 success \u00b7 by actor ID 123456789abc", t); self.assertNotIn("stolen", t)
        self.assertIn("sign-in error code 0 (success) \u00b7 MFA completed", X.key_fields({"Azure Ad Status Errorcode": "0", "Azure Ad Status Failurereason": "Other.", "Azure Ad Status Additionaldetails": "MFA completed"})); self.assertIn("0x6 (no such account)", X.key_fields({"Event ID": "4768", "Event Data Status": "0x6", "Record Number": "3"}))
    def test_leftover_owner_and_shared_name_are_reported(self):
        a = {"Source Username": "kim@example.com", "Source User ID": "1", "Detected Values": "lee@other.org", "Objectid": "https://other-my.sharepoint.com/x"}; self.assertEqual(X.other_domains(a), ["other", "other.org"]); self.assertEqual(X.other_domains({"Source Username": "kim@example.com", "Objectid": "https://example-my.sharepoint.com/x"}), [])
        self.assertEqual(set(X.actor_ids([a, {**a, "Source User ID": "2"}])), {"kim@example.com"}); self.assertTrue(X.counted({"Login Failure Rate (Count/Min)": "6.70"}))
    def test_outside_names_are_masked_everywhere(self):
        r = X.load(self.c["export"])[0]; word = next(v for v in r.values() if "robocopy" in v.lower()).split()[0]; self.c["mask"] = [word]; self.c["checks"] = [(1, "Alert Type", "Mass File Copy")]
        self.assertNotIn(word, str(X.expand(self.c)["ledger"])); self.assertIn("[name masked]", str(X.expand(self.c)["ledger"]))
        with self.assertRaises(ValueError): X.hide([r], ["ab"])
    def test_event_store_record_replaces_a_time_the_replay_changed(self):
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t) / "s.csv"; p.write_text("Event Data Utctime,Host IP\n2030-01-02 03:04:05,198.51.100.77\n"); self.c["original"] = {1: ("2030-01-02 03:04:05", "host 198.51.100.77")}; self.assertTrue(any("original[1]" in b for b in X.verify(self.c)[1]))
            self.c["confirmed"].append(S.L("원본은 198.51.100.77", "The original is 198.51.100.77")); self.c["store"] = [str(p)]; self.assertEqual(X.verify(self.c)[1], []); self.assertEqual(X.expand(self.c)["ledger"][0], ("1", "host 198.51.100.77", "2030-01-02 03:04:05"))
    def test_shared_originals(self):
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t) / "b.csv"; p.write_text(pathlib.Path(self.c["export"]).read_text().replace("192.0.2.10", "198.51.100.7").split("\n2030-01-03 02:10")[0]); self.assertEqual([[x[1] for x in v] for v, _ in X.shared([self.c["export"], str(p)])], [[1, 1]])
    def test_span(self): self.assertEqual(X.span([5, 1, 2, 3, 9, 10]), "1\u20133, 5, 9, 10")
    def test_report_shows_groups_confidence_and_full_list(self):
        with tempfile.TemporaryDirectory() as t, FONT():
            o = pathlib.Path(t) / "x"; build_case.build(build_case.load(S.__file__), o); b, c = text(o / "SYN02_B_EN.docx"), text(o / "SYN02_C_EN.docx")
            for w in ("Mass file copy", "Medium", "The copy command is in the original."): self.assertIn(w, b); self.assertIn(w, text(o / "SYN02_B_EN.pptx"))
            for w in ("Mass File Copy", "robocopy", "T1005 Data from Local System", "2030-01-02 17:25:09"): self.assertIn(w, c)
            self.assertNotIn("robocopy", b)

if __name__ == "__main__": unittest.main()
