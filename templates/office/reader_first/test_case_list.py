import copy, csv, datetime as D, pathlib, tempfile, unittest
import build_period, case_list, synthetic_period
COLS = ["Tenant", "Case ID", "Case Name", "Verdict", "Score", "Severity", "Created At", "What", "Who", "Size", "Assignee", "Closed At", "Status"]
def row(n, day, sev="Critical", size=5, what="Phishing", who="pc1", owner="Unassigned", closed=""): return ["demo", str(n), f"Case {n}", "", "90", sev, f"2030-01-{day:02d} 11:00:00", what, who, str(size), owner, closed, "New"]
def write(p, rows):
    with open(p, "w", newline="", encoding="utf-8-sig") as f: csv.writer(f).writerows([COLS] + rows)
    return p
d = lambda x: D.datetime(2030, 1, x)

class CaseList(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); r = pathlib.Path(self.t.name)
        self.a = write(r / "a.csv", [row(2001, 2), row(2002, 3, size=1000, what="Malware"), row(2003, 8, "Medium")]); self.b = write(r / "b.csv", [row(2003, 8, "Medium"), row(2004, 9), row(15, 10)])
    def tearDown(self): self.t.cleanup()
    def test_joins_files_without_counting_twice(self): self.assertEqual([c["id"] for c in case_list.load([self.a, self.b])], [2001, 2002, 2003, 2004, 15])
    def test_numbers_for_both_periods(self):
        r = case_list.summary(case_list.load([self.a, self.b]), d(8), d(15), d(1))
        self.assertEqual((r["new"], r["previous"], r["open_start"], r["open_end"]), (3, 2, 2, 5)); self.assertEqual(r["new_severity"], {"Critical": 2, "High": 0, "Medium": 1, "Low": 0}); self.assertEqual(r["previous_kinds"], {"Phishing": (1, 5), "Malware": (1, 1000)}); self.assertEqual((r["owned"], r["closed"]), (0, 0))
    def test_says_what_is_easy_to_misread(self):
        w = " ".join(case_list.summary(case_list.load([self.a, self.b]), d(8), d(15), d(1))["warnings"])
        for t in ("reset for 1 cases", "stops at 1000: [2002]", "Malware / pc1", "cannot show closures"): self.assertIn(t, w)
    def test_closed_case_leaves_the_backlog(self):
        write(self.b, [row(2004, 9, closed="2030-01-10 09:00:00", owner="kim")]); r = case_list.summary(case_list.load([self.a, self.b]), d(8), d(15), d(1)); self.assertEqual((r["open_end"], r["closed"], r["owned"]), (3, 1, 1)); self.assertNotIn("closures", " ".join(r["warnings"]))
    def test_whole_months_are_compared_with_whole_months(self):
        D8 = D.datetime; self.assertEqual(case_list.before(D8(2030, 11, 1), D8(2030, 12, 1)), D8(2030, 10, 1)); self.assertEqual(case_list.before(D8(2030, 1, 1), D8(2030, 7, 1)), D8(2029, 7, 1)); self.assertEqual(case_list.before(d(8), d(15)), d(1))
    def test_reports_replay_and_a_detection_that_stops(self):
        write(self.a, [row(2000 + i, i) for i in range(1, 11)] + [row(2100, 28, what="Malware")]); w = " ".join(case_list.summary(case_list.load(self.a), d(1), D.datetime(2030, 2, 1), D.datetime(2029, 12, 1))["warnings"])
        self.assertIn("stopped inside the period: Phishing / pc1 last on 2030-01-10", w); self.assertIn("11 of 11 cases were created between 11:00 and 11:09", w)
    def test_older_missing_numbers_are_named(self):
        write(self.a, [row(2001, 1), row(2004, 2), row(2005, 9), row(2006, 10)]); w = " ".join(case_list.summary(case_list.load(self.a), d(8), d(15), d(5))["warnings"]); self.assertIn("missing before the compared periods: 2002, 2003 (2)", w)
    def test_month_and_age_tables(self):
        c = lambda i, d, s: dict(id=i, created=d, severity=s); L = [c(1, D.datetime(2030, 1, 2), "Critical"), c(2, D.datetime(2030, 1, 30), "Low"), c(3, D.datetime(2030, 2, 10), "Low"), c(4, D.datetime(2029, 10, 1), "High")]
        self.assertEqual(case_list.by_month(L)["2030-01"]["new"], 2); self.assertEqual(case_list.by_month(L)["2030-01"]["Critical"], 1); self.assertEqual(list(case_list.by_age(L, D.datetime(2030, 2, 14)).values()), [1, 1, 1, 1])
    def test_case_that_continues_a_full_one_is_not_counted_as_a_new_incident(self):
        t = lambda h: D.datetime(2030, 1, 5, h); c = lambda n, at, last, size, who="pc1": dict(id=n, what="Phishing", who=who, created=at, modified=last, alerts=size)
        self.assertEqual(case_list.continued([c(1, t(1), t(11), 1000), c(2, t(11), t(12), 5), c(3, t(11), t(12), 5, "pc2"), c(4, D.datetime(2030, 1, 9), None, 5)]), {2: 1})
        self.assertEqual(case_list.repeated([c(1, t(1), t(3), 5), c(2, t(4), t(4), 1), c(3, t(4), t(4), 1, "pc2"), c(4, D.datetime(2030, 1, 9), None, 1)]), {2})
    def test_warns_when_the_files_cannot_give_the_backlog(self):
        w = lambda *a: " ".join(case_list.summary(case_list.load([self.a, self.b]), *a)["warnings"])
        self.assertIn("open cases in these files: 5", w(d(8), d(15), d(1))); self.assertIn("backlog and its age are too low", w(d(8), d(15), d(1))); self.assertNotIn("too low", w(d(9), d(15), d(3)))
    def test_a_detection_that_comes_back_later_is_not_called_stopped(self):
        write(self.a, [row(2000 + i, i) for i in range(1, 5)] + [row(2005, 6, what="Malware"), row(2006, 25), row(2007, 26, what="Malware"), row(2008, 12, what="Scan")])
        w = " ".join(case_list.summary(case_list.load(self.a), d(1), d(20), D.datetime(2029, 12, 13))["warnings"]); self.assertIn("Phishing / pc1 last on 2030-01-04 (back on 2030-01-25)", w)
        w = " ".join(case_list.summary(case_list.load(self.a), d(10), d(20), d(1))["warnings"]); self.assertIn("Malware / pc1 (back on 2030-01-26)", w); self.assertIn("With a return date", w)
    def test_names_missing_numbers_and_possible_continuations(self):
        write(self.a, [row(2001, 2), row(2002, 3), row(2005, 4), row(12, 5)]); w = " ".join(case_list.summary(case_list.load(self.a), d(1), d(8), D.datetime(2029, 12, 25))["warnings"]); self.assertIn("numbers missing from the sequence: 2003, 2004", w)
        t = lambda h: D.datetime(2030, 1, 5, h); c = lambda n, at, last, size, what: dict(id=n, what=what, who="pc1", created=at, modified=last, alerts=size)
        self.assertEqual(case_list.maybe_continued([c(1, t(1), t(11), 1000, "Phishing"), c(2, t(11), t(12), 5, "Phishing"), c(3, t(11), t(12), 5, "Malware"), c(4, t(12), t(12), 5, "Malware")]), {3})
        L = [c(1, t(1), t(11), 1000, "Phishing"), c(3, t(11), t(12), 5, "Malware")]; self.assertEqual(case_list.same_target(L, [L[1]]), [3] if L[0]["who"] == L[1]["who"] else [])
    def test_gives_repeats_of_both_periods_the_backlog_range_and_older_cases_that_moved(self):
        cols = COLS + ["Last Modified"]; m = lambda r, day: r + [f"2030-01-{day:02d} 11:00:00"]
        with open(self.a, "w", newline="", encoding="utf-8-sig") as f: csv.writer(f).writerows([cols, m(row(2001, 1), 2), m(row(2002, 2), 9), m(row(2003, 9), 9), m(row(12, 20), 20)])
        w = " ".join(case_list.summary(case_list.load(self.a), d(8), d(15), d(1))["warnings"])
        for t in ("1 of 1 new cases repeat", "in the previous period 1 of 2 did", "1 of 1 had an earlier case", "up to 3 at the start and 4 at the end", "1 older cases (1 Critical) changed after the start of this period: [2002]"): self.assertIn(t, w)
        self.assertEqual(case_list.summary(case_list.load(self.a), d(8), D.datetime(2030, 2, 1), d(1))["open_over_30_days"], 1)
    def test_refuses_another_kind_of_file(self):
        p = pathlib.Path(self.t.name) / "x.csv"; p.write_text("a,b\n1,2\n")
        with self.assertRaises(ValueError): case_list.load(p)
    def test_report_must_agree_with_the_list(self):
        c = copy.deepcopy(synthetic_period.C); c["export"] = [self.a, self.b]; c["sections"][0]["text"] = synthetic_period.L("Case 2004는 10.9.8.7에서 시작했습니다.", "Case 2004 started at 10.9.8.7.")
        bad = " ".join(build_period.verify(c)[1]); self.assertIn("10.9.8.7", bad); self.assertNotIn("2004", bad)
        c["derived"] = {"10.9.8.7": "from the case report"}; self.assertNotIn("10.9.8.7", " ".join(build_period.verify(c)[1]))

if __name__ == "__main__": unittest.main()
