# Periodic rollup reference regression 01 — 2026-12-13
Status: bounded synthetic structural validation, not production or independent acceptance.
Actual Python 3.12.3 run in isolated dev-dratlas /tmp/ai-soc-periodic-qa.S4uvXv, no existing worktree or live tenant data touched. Exact input examples/periodic/ROLLUP_FIXTURE.json blob 43032a3251838eab12983e99c5eb3ca34a3a4e91. New reference validates nonnegative integer counters, ordered contiguous UTC windows and backlog reconciliation, nested June segments against monthly counters, and all six cadence expected totals. Additive flows only; opening/ending snapshots are not summed across time; SLA recomputed from pooled numerators/denominators, target and unsupported metrics null. No inference of distinct closures, compromise, business impact, coverage or timing metrics.
Actual six unittest methods PASS, exit 0, covering all 36 persona/cadence projections, 12 fixture mutations, 14 scope mutations and 3 boundary mutations rejected (29 total), explicit null-denominator checks and synthetic two-tenant projection. During review added cadence tag match to avoid monthly input relabeled daily; two new negatives passed. Customer projection includes only selected EXAMPLE-B, excludes EXAMPLE-C. Authorized operations aggregate: 26 new, 15 ending open, SLA met/evaluable 10/12, unknown 4, due 16; no arithmetic mean of 90% and 50%. This is explicit fixture filtering, NOT live authorization enforcement; the caller must provide independently verified tenant authorization, source grain, period semantics and disjointness. No arbitrary external data accepted as verified. Fixed fixture decoder only supports documented fictional UTC windows and no transfer/merge adjustments; future actual ledger must support service contract, timezone/DST, lifecycle and source receipt semantics. Persona projections validate shared data but do not yet generate distinct narrative modules.
Exact executed final blobs read back:
- templates/periodic/periodic_rollup.py 0a53a58abf832a8c575dcd84fba1ea3f322db172
- templates/periodic/test_periodic_rollup.py e5e774226f70e8ce4c27bff752d6f6b50c24eeeb
- examples/periodic/ROLLUP_VALIDATED_RESULTS.json 278f41cdffa41d351a19a1e0dc6a2de4cd3e966c
Reproduce from repository root:
```sh
python templates/periodic/periodic_rollup.py examples/periodic/ROLLUP_FIXTURE.json
cd templates/periodic
python -m unittest -v test_periodic_rollup
```
No actual DP queries, Office render, independent tenant RBAC, human or bilingual semantic acceptance. All fictional views remain PARTIAL. Do not promote to production data contract or claim R03/R10–12 complete.
