# Industry reporting overlays — regression 01 (2026-12-13)
Status: authored draft with bounded structural regression; not compliance assessment or production validation.
## Research boundary
Reviewed official publication landing pages and abstracts: NIST SP 1301 organizational profiles (CSF 2.0); FFIEC June 30, 2021 architecture/infrastructure/operations announcement (US financial services resilience); NIST CSF 2.0 sector-neutral outcomes (public and IT adaptations); HHS voluntary healthcare CPGs (patient safety and resilience); NIST SP 800-82 Rev 3 final (OT performance/reliability/safety). Rev 4 initial public draft exists; no normative use. Exact links and relevance in templates/periodic/industry_profiles.json. These are reference principles, not full-text regulatory research, jurisdiction applicability or certification. All 15 review questions, evidence criteria and role suggestions newly authored; no vendor or government text copied.
## Actual validation
On isolated dev-dratlas Python 3.12.3 /tmp/ai-soc-profile-qa.Yb1kfH, ran python3 -m unittest -v test_industry_overlay, exit 0, 4/4 methods. Five explicit industry profiles, 15 questions, 6 cadences x 5 profiles x 2 locales = 60/60 structural projections; unchanged period facts, null observed industry values, null compliance/contract target, shared question and role IDs, no executed action. Seven invalid profile subcases, eight invalid scope/locale/state subcases, one changed-byte fixture rejected (16/16). Deep copy tested. Exact blobs:
- industry_profiles.json 56ab2097860e5129f421e3c136cfa2675438ed76
- industry_overlay.py a0f4e59341b1eb7d3355f0df086b562a12a0a830
- test_industry_overlay.py fc550e0ac036103460174573ccbb1e766f46f64a
- ROLLUP_VALIDATED_RESULTS.json 278f41cdffa41d351a19a1e0dc6a2de4cd3e966c
No existing worktree touched. No private evidence or actual tenant data. Explicit profile selected by caller, not sector inference. Role IDs are recommended responsibility classes, not verified assignments. Hash check at CLI input load; programmatic overlay assumes caller used verified fixture; no production acceptance. Same-author structural checks do not establish semantic translation or industry expert approval.
## Reproduce
From repository root:
```sh
python templates/periodic/industry_overlay.py examples/periodic/ROLLUP_VALIDATED_RESULTS.json templates/periodic/industry_profiles.json monthly HEALTHCARE KO
cd templates/periodic
python -m unittest -v test_industry_overlay
```
## Remaining
Integrate overlays into the Office renderer with distinct evidence-question section, source and review status; render and inspect. Do not replace shared case/period metrics or create default contractual targets, legal reporting deadlines, or industry-specific incident facts. Actual organization, service contract, asset criticality and jurisdiction need validation by owner. No new MCP actions this unit; use PoC-APAC only for live validation. Prior 24 fictional periodic reports and v2 exact renderer committed; previous full-size visual QA and independent human approval incomplete. No new Office render in this unit.
