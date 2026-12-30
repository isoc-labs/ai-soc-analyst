"""Internal, deterministic, allowlisted bundle of committed SOC report resources.

No tool authorization, installation, model execution, or release approval.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

PREFIX = "soc-analyst-report/"
SKILL_DIR = "skills/soc-analyst-report/"
ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "SKILL.md", "PORTABILITY.md", "requirements-test.txt",
    "analyst/ANALYST_QUALITY_STANDARD.md",
    "analyst/CORRELATION_METHODOLOGY.md", "analyst/EVIDENCE_STANDARD.md",
    "analyst/INVESTIGATION_METHODOLOGY.md", "analyst/REPORT_STANDARD.md",
    "analyst/STELLAR_CYBER_INVESTIGATION_GUIDE.md", "analyst/VERDICT_STANDARD.md",
    "analyst/playbooks/README.md",
    *(f"analyst/playbooks/PB-{i:02d}.md" for i in range(1, 16)),
    "knowledge/cards/INITIAL_RULES.md",
    *(f"knowledge/cards/REPORT_METHOD_RULES_{i:02d}.md" for i in range(2, 15)),
    "playbooks/EVIDENCE_DISCRIMINATORS_03.md", "playbooks/IOC_ENRICHMENT_01.md",
    "playbooks/METHOD_NOTES_93_161.md",
    *(f"prompts/{name}_PROMPT.md" for name in (
        "SOC_ANALYST_MASTER", "CASE_INVESTIGATION", "ALERT_INVESTIGATION",
        "EXECUTIVE_REPORT", "CUSTOMER_REPORT", "ANALYST_REPORT",
        "PERIODIC_REPORT", "REPORT_QA")),
    *(f"templates/{name}.md" for name in (
        "BRAND_SOURCE_POLICY", "FACTS_LEDGER_CONTRACT",
        "GENERAL_REPORT_STYLE_STANDARD", "KOREAN_REPORT_VISUAL_EVIDENCE_STANDARD_25",
        "PERIODIC_REPORT_STANDARD", "REPORT_FIRST_DELIVERABLE_BLUEPRINT_23",
        "REPORT_FIRST_ROLE_AND_EVIDENCE_STANDARD", "REPORT_SOURCE_ACQUISITION_42",
        "REPORT_TEMPLATE_CATALOG_33", "REPORT_WRITING_GUIDE",
        "UNIFIED_REPORT_EDITORIAL_CONTRACT")),
    "templates/REPORT_SOURCE_MAP_42.json", "templates/report_source_plan.py",
    "templates/test_report_source_plan.py",
    "templates/ledger/README.md", "templates/ledger/validate_ledger.mjs",
    "templates/ledger/synthetic_ledger.json", "templates/ledger/test_ledger.mjs",
    "templates/office/README.md", "templates/office/render_evidence.py",
    "templates/office/render_branded_partial.py", "templates/office/scope_contract.py",
    "templates/office/render_office.py", "templates/office/capture_archive.py",
    "templates/office/test_evidence.py", "templates/office/test_priority_owners.py",
    "templates/office/build_mixed_fixture.py", "templates/office/build_layout_fixture.py",
    "templates/office/test_mixed_office.py", "templates/office/test_reader_catalog.py",
    "templates/office/synthetic_bundle.json",
    *("templates/office/reader_first/" + n for n in ("README.md", "build_case.py", "flow.py", "render_deck.py",
        "render_word.py", "synthetic_case.py", "test_build_case.py", "labels.py", "build_period.py",
        "synthetic_period.py", "test_build_period.py", "audit_reports.py", "test_audit_reports.py",
        "case_export.py", "test_case_export.py", "native_case_reconcile.py", "test_native_case_reconcile.py", "case_list.py", "test_case_list.py", "synthetic_export.csv", "synthetic_export_case.py", "CONTENT_FIELDS.md")),
    "docs/READER_FIRST_GUIDE_KO.md",
    "templates/periodic/period_receipt.mjs", "templates/periodic/period_intake.py",
    "templates/periodic/periodic_rollup.py", "templates/periodic/render_periodic.py",
    "templates/periodic/industry_overlay.py", "templates/periodic/industry_profiles.py",
    "templates/periodic/industry_profiles.json", "templates/periodic/test_period_receipt.mjs",
    "templates/periodic/test_periodic_rollup.py",
    "templates/periodic/test_report_projection.py",
    "examples/WORKED_FEW_SHOT_GUIDE.md", "examples/WORKED_FEW_SHOT_CASES_01.json",
    "examples/DECISION_BRIEF_CONTRASTS_01.md", "examples/PROFESSIONAL_DECISION_APPLICATION_92.md",
    "examples/PERIODIC_REPORT_WORKED_EXAMPLE.md",
    "examples/periodic/ROLLUP_FIXTURE.json", "examples/periodic/ROLLUP_VALIDATED_RESULTS.json",
    "evaluation/REPORT_QUALITY_RUBRIC.md", "evaluation/WP9_INDEPENDENT_REVIEW_INTAKE_47.md",
    "evaluation/THREE_AUDIENCE_READER_TASKS_21.md", "evaluation/review_receipt.mjs",
    "evaluation/test_review_receipt.mjs", "evaluation/test_worked_few_shots.mjs",
    "evaluation/PERIODIC_LIVE_ADMISSION_REVIEW_31.md",
    "evaluation/DECISION_REPORT_APPLICATION_93.md", "evaluation/SOURCE_PROVENANCE_DECISION_95.md",
    "evaluation/DETECTION_PREDICATE_REVIEW_96.md", "evaluation/PERIODIC_DECISION_INTEGRITY_97.md",
    "research/PERIODIC_REPORT_SOURCE_REVIEW_01.md",
)
HEX = re.compile(r"[0-9a-f]{40}")
LIMIT = 2 * 1024 * 1024
TOTAL_LIMIT = 16 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_path(path):
    return SKILL_DIR + path if path in ("SKILL.md", "PORTABILITY.md") else path


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def blob_id(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def record(path, raw):
    return {"path": path, "source_path": source_path(path),
            "git_blob": blob_id(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw)}


def check_skill(raw):
    s = raw.decode("utf-8")
    require(s.startswith("---\nname: soc-analyst-report\ndescription: "), "skill metadata")
    require("PACK_MANIFEST.json" in s and "read-only" in s, "portable scope")
    # Direct path references in the entrypoint only; historical citations in
    # selected resources can remain outside the runtime allowlist.
    for ref in re.findall(r"`([A-Za-z0-9_./-]+)`", s):
        if "/" in ref:
            require(ref in FILES or
                    (ref.endswith("/") and any(x.startswith(ref) for x in FILES)),
                    "entrypoint missing resource: " + ref)


def write_member(z, path, raw):
    require(len(raw) <= LIMIT, "file size limit")
    info = zipfile.ZipInfo(PREFIX + path, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, raw, compresslevel=9)


def build(commit, output):
    require(HEX.fullmatch(commit), "full source commit required")
    require(git("rev-parse", "--verify", commit + "^{commit}").decode().strip() == commit,
            "commit mismatch")
    require(len(FILES) == len(set(FILES)), "duplicate allowlist entry")
    require(not output.resolve().is_relative_to(ROOT), "use private output outside checkout")
    payload = {}
    for path in sorted(FILES):
        src = source_path(path)
        entry = git("ls-tree", "-z", commit, "--", src).decode().rstrip("\0")
        meta, name = entry.split("\t", 1)
        mode, kind, oid = meta.split()
        require(name == src and kind == "blob" and mode in ("100644", "100755"),
                "nonregular resource: " + src)
        raw = git("show", commit + ":" + src)
        require(len(raw) <= LIMIT and blob_id(raw) == oid, "blob mismatch: " + src)
        raw.decode("utf-8")
        payload[path] = raw
    require(sum(map(len, payload.values())) <= TOTAL_LIMIT, "bundle size limit")
    check_skill(payload["SKILL.md"])
    manifest = {"version": 1, "source_commit": commit, "status": "INTERNAL_DEVELOPMENT_ONLY",
                "files": [record(p, b) for p, b in payload.items()]}
    with zipfile.ZipFile(output, "x") as z:
        for p, raw in payload.items():
            write_member(z, p, raw)
        write_member(z, "PACK_MANIFEST.json",
                     (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode())
    return verify(output)


def verify(archive):
    expected = {PREFIX + p for p in (*FILES, "PACK_MANIFEST.json")}
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(expected) and set(names) == expected, "bundle membership")
        require(all(i.file_size <= LIMIT and not i.is_dir() and
                    (i.external_attr >> 16) & 0o170000 == 0o100000
                    and not PurePosixPath(i.filename).is_absolute()
                    and ".." not in PurePosixPath(i.filename).parts
                    for i in infos), "unsafe member")
        require(sum(i.file_size for i in infos) <= TOTAL_LIMIT + LIMIT, "bundle size limit")
        manifest = json.loads(z.read(PREFIX + "PACK_MANIFEST.json"))
        require(manifest["version"] == 1 and HEX.fullmatch(manifest["source_commit"]) and
                manifest["status"] == "INTERNAL_DEVELOPMENT_ONLY", "manifest identity")
        actual = [record(p, z.read(PREFIX + p)) for p in sorted(FILES)]
        require(manifest["files"] == actual, "manifest digest mismatch")
        check_skill(z.read(PREFIX + "SKILL.md"))
    return {"source_commit": manifest["source_commit"], "files": len(FILES),
            "archive_bytes": archive.stat().st_size,
            "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "status": "STRUCTURAL_ONLY", "release_eligible": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("build")
    b.add_argument("--commit", required=True)
    b.add_argument("--output", type=Path, required=True)
    v = commands.add_parser("verify")
    v.add_argument("--archive", type=Path, required=True)
    a = parser.parse_args()
    result = build(a.commit, a.output) if a.command == "build" else verify(a.archive)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
