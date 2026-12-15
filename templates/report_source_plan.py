"""Static report-led collection plan; never queries, authorizes or adjudicates."""
import argparse
import json
from pathlib import Path

DEFAULT_MAP = Path(__file__).with_name("REPORT_SOURCE_MAP_42.json")
CADENCES = ("case", "daily", "weekly", "monthly", "halfYear", "annual")
ROLES = {"A": "executive", "B": "customer", "C": "analyst"}
SOURCE_STATES = {"PRIOR_OBSERVED_PARTIAL", "NOT_VERIFIED", "EXTERNAL_OR_UNVERIFIED", "CONDITIONAL"}
PROJECTIONS = {"CASE_NATIVE", "CASE_CLAIMS", "PERIOD_ADMISSION", "PERIOD_LIFECYCLE", "PERIOD_GAP"}


def load_map(path=DEFAULT_MAP):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("Duplicate map key")
            out[key] = value
        return out
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    if data["version"] != "1.0" or data["roleViews"] != ROLES:
        raise ValueError("Unsupported source-map version or role mapping")
    if set(data["profiles"]) != set(CADENCES):
        raise ValueError("Active report catalog mismatch")
    if set(data["sourceStates"]) != SOURCE_STATES:
        raise ValueError("Unsupported source state taxonomy")
    sources = data["sources"]
    for source in sources.values():
        if source["state"] not in SOURCE_STATES or not all(
            source.get(k) for k in ("surface", "reference", "limit")
        ):
            raise ValueError("Missing source provenance or limit")
    reqs = {r["id"]: r for r in data["requirements"]}
    if len(reqs) != len(data["requirements"]):
        raise ValueError("Duplicate requirement ID")
    used = set()
    for r in reqs.values():
        if not r["sources"] or not set(r["sources"]) <= set(sources):
            raise ValueError("Unknown or missing source")
        if r["projection"] not in PROJECTIONS:
            raise ValueError("Unsupported projection class")
        if not all(r.get(k) for k in ("section", "question", "grain", "fields", "gate", "missing", "projection")):
            raise ValueError("Incomplete requirement")
    for cadence, profiles in data["profiles"].items():
        if set(profiles) != set(ROLES):
            raise ValueError("Role coverage mismatch")
        for role, profile in profiles.items():
            required, conditional, lead = (profile[k] for k in ("required", "conditional", "lead"))
            all_ids = required + conditional
            if len(all_ids) != len(set(all_ids)) or not set(all_ids) <= set(reqs):
                raise ValueError("Unknown or duplicate profile requirements")
            if not lead or len(set(lead)) != len(lead) or not set(lead) <= set(required):
                raise ValueError("Invalid reader priority")
            core = {"C01","C02","C03","C04","C05","C06","C07","C08"} if cadence == "case" else {"P01","P02","P03","P04","P05","P06","P07"}
            if not core <= set(required):
                raise ValueError("Missing common evidence requirement")
            if cadence == "case" and role == "C" and "C09" not in required:
                raise ValueError("Analyst screenshot requirement missing")
            if cadence in ("annual","halfYear") and "P08" not in required:
                raise ValueError("Strategic scope requirement missing")
            used.update(all_ids)
    if used != set(reqs):
        raise ValueError("Orphaned requirement")
    return data


def plan(cadence, role, data=None):
    if cadence not in CADENCES or role not in ROLES:
        raise ValueError("Unsupported active cadence or style")
    data = load_map() if data is None else data
    profile = data["profiles"][cadence][role]
    reqs = {r["id"]: r for r in data["requirements"]}
    # Scope/inventory are acquisition prerequisites; editorial priority is not permission.
    prerequisite = ["C01", "C02"] if cadence == "case" else ["P01"]
    ordered = list(dict.fromkeys(prerequisite + profile["lead"] + profile["required"]))
    def row(rid, required):
        r = reqs[rid]
        return {**r, "required": required,
                "sources": [{"id": sid, **data["sources"][sid]} for sid in r["sources"]]}
    return {
        "status": "PLAN_ONLY", "cadence": cadence, "style": role, "view": ROLES[role],
        "decision_priority": profile["lead"], "acquisition_prerequisites": prerequisite, "required": [row(x, True) for x in ordered],
        "conditional": [row(x, False) for x in profile["conditional"]],
        "period_actual_capability": data["periodActualCapability"],
        "instruction": data["purpose"], "conditional_rule": data["conditionalRule"],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cadence", choices=CADENCES)
    p.add_argument("--style", choices=tuple(ROLES), default="B")
    q = p.parse_args()
    print(json.dumps(plan(q.cadence, q.style), ensure_ascii=False, indent=2))
