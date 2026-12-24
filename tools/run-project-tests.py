#!/usr/bin/env python3
"""Project-native deterministic tests; no tenant access, uploads, or external delivery."""
import argparse
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "core": [("node", "templates/ledger/test_ledger.mjs"),
             ("node", "evaluation/test_split_manifest.mjs"),
             ("node", "evaluation/test_review_receipt.mjs"),
             ("node", "evaluation/test_paired_verdict_metrics.mjs"),
             ("node", "evaluation/test_worked_few_shots.mjs"),
             ("python", "templates", "test_report_source_plan.py")],
    "case": [("python", "templates/office", "test_*.py"),
             ("python", "templates/office/reader_first", "test_*.py")],
    "periodic": [("node", "templates/periodic/test_period_receipt.mjs"),
                 ("python", "templates/periodic", "test_*.py")],
    "research": [("research-public", "research/tools")],
    "research-private": [("python", "research/tools", "test_guide_candidates.py")],
}
def run(groups):
    for group in groups:
        for item in GROUPS[group]:
            if item[0] == "node":
                cmd = ["node", str(ROOT / item[1])]
                cwd = ROOT
            elif item[0] == "research-public":
                # Private GUIDE source files are not distributed in the public repository.
                # Run all other research modules plus the source-independent hash check.
                cwd = ROOT / item[1]
                modules = [p.stem for p in sorted(cwd.glob("test_*.py")) if p.stem != "test_guide_candidates"]
                cmd = [sys.executable, "-m", "unittest", "-v", *modules,
                       "test_guide_candidates.CandidateTests.test_hash_mismatch"]
                print("Private GUIDE pair/mutation tests require separately authorized source data; run research-private locally.", flush=True)
            else:
                cmd = [sys.executable, "-m", "unittest", "discover", "-p", item[2], "-v"]
                cwd = ROOT / item[1]
            print(f"TEST {group}: {item[1]}", flush=True)
            subprocess.run(cmd, cwd=cwd, check=True)
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("group", choices=("all", *GROUPS), nargs="?", default="all")
    args = p.parse_args()
    run(tuple(g for g in GROUPS if g != "research-private") if args.group == "all" else (args.group,))
