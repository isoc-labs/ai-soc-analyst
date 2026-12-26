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
    FAIL = {"Event ID": "4625", "Alert Type": "Login Failure", "Computer Name": "srv-1.example.com", "Source IP": "192.0.2.7", "Event Data Utctime": "2030-01-02 01:00:00"}
    def test_failed_logon_needs_a_search_for_what_came_after(self):
        rows = [self.FAIL, {"Event ID": "4776", "Event Data Status": "0xc0000064"}, {"Event ID": "4776", "Event Data Status": "0x0"}, {"Alert Type": "Port Scan", "Number Failed": "900"}, {"Login Result": "mfa_fail"}, {"Alert Type": "External Brute-Forced Successful User Login"}]; self.assertEqual(X.attempts(rows), [1, 2, 5, 6])
        o = dict(n=[1], query="tenant_name:demo AND event_id:4624", hits=0, success=False, control=4, found=S.L("없음", "None")); err = lambda **k: X.outcome_errors({**k.pop("c", {}), "outcomes": [{**o, **k}]}, rows[:1])
        self.assertIn("outcomes: alerts 1", X.outcome_errors({}, rows[:1])[0]); self.assertEqual(err(), []); self.assertIn("control", err(control=0)[0]); self.assertIn("tenant", err(query="event_id:4624")[0]); self.assertIn("hyphen", err(query="tenant_name:demo AND computer_name:srv-1*")[0])
        self.assertEqual(err(query='tenant_name:demo AND computer_name:"srv-1.example.com"'), [])
        t = lambda ko, en: {"headline": S.L("로그인 실패 뒤 성공", "Failed, then in"), "summary": S.L(ko, en)}
        self.assertTrue(err(c=t("로그인은 모두 실패했습니다.", "All logons failed."), hits=2, success=True)); self.assertEqual(err(c=t("두 번 실패한 뒤 성공했습니다.", "After two failures one succeeded."), hits=2, success=True), [])
        self.assertEqual(err(c=t("플랫폼 요약은 성공 기록이 없다고 합니다. 성공이 있습니다.", "The platform found no successful logon. There is one."), hits=2, success=True), [])
    def test_a_sequence_must_hold_in_the_originals(self):
        a = {**self.FAIL}; b = {**a, "Event ID": "4624", "Event Data Utctime": "2030-01-02 01:00:40"}; tell = {"summary": S.L("40초 뒤 성공했습니다.", "Then one succeeded.")}; err = lambda rows, **k: X.chain_errors({"chains": [dict(steps=[1, 2], **k)]}, rows)
        self.assertIn("tells a sequence", X.chain_errors(tell, [a, b])[0]); self.assertEqual(X.chain_errors({**tell, "chains": []}, [a, b]), []); self.assertEqual(err([a, b]), []); self.assertIn("before", err([b, a])[0])
        self.assertIn("not one sequence", err([a, {**b, "Event Data Utctime": "2030-01-05 01:00:00"}])[0]); far = {**b, "Computer Name": "other", "Source IP": "192.0.2.99"}; self.assertIn("share no host", err([a, far])[0]); self.assertEqual(err([a, far], why="same parent process"), [])
        late = {"Original Index": "aella-adr-x", "Receive Time": "2030-01-02 10:00:40", "Source IP": "192.0.2.7"}; self.assertIn("arrival", err([a, late])[0]); self.assertIn("no original time", err([a, {"Source IP": "192.0.2.7"}])[0])
        self.assertEqual(X.chain_errors({"chains": [dict(steps=[1, (2, "2030-01-02 01:00:30", "start in the flow record")])]}, [a, late]), []); self.assertIn("say how", X.chain_errors({"chains": [dict(steps=[1, (2, "2030-01-02 01:00:30")])]}, [a, late])[0]); self.assertIn("no `store` file", X.chain_errors({"chains": [dict(steps=[1, ("2030-01-02 01:00:30", "success")])]}, [a])[0])
    def test_window_behind_a_true_positive_needs_a_search_for_what_else_it_started(self):
        row = {"Event ID": "1", "Event Data Parentprocessguid": "{A-1}", "Event Data Parentimage": r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", "Command Line": "psexec srv installer.exe"}; g = lambda v: [dict(n=[1, 2], v=v)]; rows = [row, dict(row)]
        s = dict(n=[1], query='tenant_name:demo AND event_data.ParentProcessGuid:"{A-1}"', hits=3, found=S.L("한 건 더 있음", "One more"), extra=[("2030-01-02 01:00:39", "psexec srv cmd.exe")]); err = lambda c, **k: X.sibling_errors({"groups": g("TP"), "siblings": [{**s, **k}], **c}, rows)
        self.assertIn("everything else it started", X.sibling_errors({"groups": g("TP")}, rows)[0]); self.assertEqual(X.sibling_errors({"groups": g("FP")}, rows), []); self.assertIn("raised no alert", err({})[0]); self.assertEqual(err({"confirmed": [S.L("01:00:39에 cmd.exe를 다시 실행", "cmd.exe again at 01:00:39")]}), [])
        self.assertIn("tenant", err({}, query="x", extra=[])[0]); self.assertIn("hits", err({}, hits=0, extra=[])[0])
        self.assertEqual(X.parents([{**row, "Event Data Parentimage": r"C:\Windows\explorer.exe"}, {**row, "Event Data Parentimage": "cmd.exe", "Parent Command Line": "cmd.exe /c setup.exe"}, {**row, "Event ID": "4624"}]), {})
    def test_attacker_address_and_entered_machine_need_a_search_for_the_next_ones(self):
        rows = [{"Alert Type": "External Other Malware", "Destination IP": "192.0.2.9"}, {"Alert Type": "Login Failure"}]; c = {"groups": [dict(n=[1], v="TP"), dict(n=[2], v="TP")]}; ok = dict(n=[1, 2], query="tenant_name:demo AND dstip:192.0.2.9", hits=3, found=S.L("한 대", "One")); won = {"outcomes": [dict(n=[2], success=True)]}
        self.assertIn("every other machine", X.spread_errors(c, rows)[0]); self.assertIn("entered machine", X.spread_errors({**won, "groups": []}, rows)[0]); self.assertEqual(X.spread_errors({**c, **won, "spread": [ok]}, rows), []); self.assertIn("control", X.spread_errors({**c, "spread": [{**ok, "hits": 0}]}, rows)[0])
        self.assertEqual(X.spread_errors({"groups": [dict(n=[1], v="FP")]}, rows), [])
    def test_several_spread_searches_need_their_own_row_title(self):
        a = dict(n=[1], query="tenant_name:demo AND dstip:192.0.2.9", hits=3, found=S.L("한 대", "One")); b = {**a, "what": S.L("서버에서의 다음 행동", "What came next on the server")}
        self.assertIn("own `what`", X.spread_errors({"spread": [a, dict(a)]}, [])[0]); self.assertEqual(X.spread_errors({"spread": [a, b]}, []), [])
    def test_process_start_4688_names_program_and_parent(self):
        r = {"Event ID": "4688", "Event Data Newprocessname": r"C:\\Temp\\tool.exe", "Event Data Parentprocessname": r"C:\\Program Files\\WinRAR\\WinRAR.exe", "Event Data Newprocessid": "0xcfc", "Record Number": "7", "Description": "A potentially malicious windows process was created"}
        s = X.key_fields(r); self.assertIn("tool.exe", s); self.assertIn("by WinRAR.exe", s); self.assertIn("0xcfc", s); self.assertNotIn("platform text", s)
    def test_one_document_id_in_two_stores_is_two_records(self):
        a = {"Original ID": "ABCDEFGHIJKLMNOPQRST1", "Original Index": "aella-adr-x"}; self.assertEqual(X.same_event([a, {**a, "Original Index": "aella-maltrace-x"}]), []); self.assertEqual(len(X.same_event([a, dict(a)])), 1)
    def test_script_that_guesses_passwords_counts_as_failed_logons(self): self.assertEqual(X.attempts([{"Script": "# bruteforce cmd /c \"@FOR %p in (passwords.txt) DO @net use"}, {"Script": "# bruteforce # cmd /c \"@FOR %p in (passwords.txt) DO @net use"}, {"Script": "Get-Date"}]), [1])
    def test_searches_are_split_by_store_and_kept_short(self):
        rows = [{"Original Index": "aella-wineventlog-x", "Record Number": str(n)} for n in range(100, 110)] + [{"Original Index": "aella-adr-x", "Source Port": "51234", "Destination Port": "443"}, {"Original Index": "aella-maltrace-x", "Source Port": "80", "Destination Port": "41588"}]
        q = X.searches(rows); self.assertEqual([x[0] for x in q], ["Windows Events", "Windows Events", "Traffic", "IDPS/Malware Sandbox Events"]); self.assertIn("51234", q[2][1]); self.assertNotIn("443", q[2][1]); self.assertIn("41588", q[3][1]); self.assertLess(max(len(x[1]) for x in q), 200)
    def test_missing_outcome_and_sequence_stop_the_build(self):
        c = copy.deepcopy(self.c); c["summary"] = S.L("복사한 뒤 로그인했습니다.", "The copy ran, then a logon followed."); c.pop("chains", None)
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError, "chains"): build_case.build(X.expand(c), pathlib.Path(t) / "x")
    def test_time_of_an_earlier_replay_is_not_the_event(self):
        r = {"Original ID": "GCuWwXEBTV773U23i1ia" + "1742285086877853" + "1798164003abcdef", "Timestamp Utc": "2025-03-18 17:21:21"}; self.assertTrue(X.replayed(r)); self.assertEqual(X.original_utc(r), "not recorded"); self.assertEqual(X.indexed_utc(r["Original ID"]), "2020-04-28 16:20"); self.assertIn("2020-04-28 16:20", X.not_recorded(r)["EN"]); self.assertFalse(X.replayed({**r, "Timestamp Utc": "2020-04-28 17:21:21"}))
    def test_swapped_direction_is_not_a_replaced_address(self): self.assertEqual(X.original_ips({"Source IP": "10.0.0.5", "Src Tuples": "null.0.192.0.2.7", "Destination IP": "192.0.2.7", "Dst Tuples": "null.0.10.0.0.5"}), [])
    def test_browser_time_in_a_store_file_counts_as_utc(self):
        with tempfile.TemporaryDirectory() as t: p = pathlib.Path(t) / "a.csv"; p.write_text("Time,Alert Type\n2030-01-02 09:02:01,X\n"); self.assertIn("2030-01-02 00:02:01", X.store_text({"store": [str(p)]}))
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
