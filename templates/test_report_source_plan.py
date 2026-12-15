"""Static collection-plan checks; no DP calls or semantic adjudication."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from report_source_plan import CADENCES, DEFAULT_MAP, ROLES, load_map, plan


class ReportSourcePlanTests(unittest.TestCase):
    def setUp(self):
        self.data = load_map()

    def test_all_catalog_configurations_and_unchanged_map(self):
        original = copy.deepcopy(self.data)
        for cadence in CADENCES:
            orders = set()
            for role in ROLES:
                result = plan(cadence, role, self.data)
                with self.subTest(cadence=cadence, role=role):
                    self.assertEqual(result["status"], "PLAN_ONLY")
                    self.assertEqual(result["view"], ROLES[role])
                    order = [x["id"] for x in result["required"]]
                    expected = list(dict.fromkeys(result["acquisition_prerequisites"] + result["decision_priority"]))
                    self.assertEqual(order[:len(expected)], expected)
                    self.assertEqual(result["acquisition_prerequisites"], ["C01", "C02"] if cadence == "case" else ["P01"])
                    orders.add(tuple(result["decision_priority"]))
                    for row in result["required"] + result["conditional"]:
                        self.assertTrue(row["missing"] and row["gate"] and row["fields"])
                        self.assertTrue(all(s["state"] != "CURRENT_VERIFIED" for s in row["sources"]))
            self.assertEqual(len(orders), 3)
        self.assertEqual(self.data, original)

    def test_live_limits_and_no_invented_support(self):
        case = plan("case", "C", self.data)
        lookup = {r["id"]: r for r in case["required"]}
        self.assertIn("expected_total", lookup["C02"]["missing"])
        self.assertIn("null count", lookup["C04"]["missing"])
        self.assertIn("PARTIAL", lookup["C09"]["missing"])
        self.assertIn("RECOMMENDED_NOT_EXECUTED", lookup["C08"]["gate"])
        for cadence in CADENCES[1:]:
            p = plan(cadence, "B", self.data)
            rows = {r["id"]: r for r in p["required"]}
            self.assertIn("PARTIAL SNAPSHOT", rows["P01"]["missing"])
            self.assertEqual(rows["P02"]["projection"], "PERIOD_LIFECYCLE")
            self.assertEqual(rows["P05"]["projection"], "PERIOD_GAP")
            self.assertIn("rejects real SLA", rows["P05"]["missing"])
            self.assertIn("calendar annual receipt", p["period_actual_capability"])

    def test_fail_closed_map_mutations(self):
        mutations = (
            lambda m: m["profiles"].pop("daily"),
            lambda m: m["profiles"]["case"]["C"]["required"].remove("C09"),
            lambda m: m["profiles"]["monthly"]["B"]["lead"].append("X"),
            lambda m: m["requirements"][0]["sources"].append("NOT-A-SOURCE"),
            lambda m: m["requirements"][0].update(missing=""),
            lambda m: m["requirements"].append(m["requirements"][0]),
            lambda m: m["profiles"]["annual"]["B"]["required"].remove("P08"),
            lambda m: m["sources"]["S01"].update(state="CURRENT_VERIFIED"),
            lambda m: m["profiles"]["case"]["B"]["required"].remove("C02"),
            lambda m: m["profiles"]["daily"]["A"]["conditional"].append("P01"),
            lambda m: m["sourceStates"].append("CURRENT_VERIFIED"),
            lambda m: m["requirements"][0].update(projection="PERIOD_LIVE_VERIFIED"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "map.json"
            for i, mutate in enumerate(mutations):
                m = copy.deepcopy(self.data)
                mutate(m)
                p.write_text(json.dumps(m), encoding="utf-8")
                with self.subTest(i=i), self.assertRaises(ValueError):
                    load_map(p)
            p.write_text('{"version":"1.0","version":"1.0"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_map(p)

    def test_inactive_or_invalid_configuration(self):
        for c, r in (("quarterly","B"),("annualRolling","B"),("case","D"),("hourly","A")):
            with self.subTest(c=c,r=r), self.assertRaises(ValueError):
                plan(c,r)


if __name__ == "__main__":
    unittest.main()
