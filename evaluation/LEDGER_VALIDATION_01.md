# Ledger preflight validation
2026-12-13. Executed pure JavaScript validator against 2 positive synthetic inputs and 26 negative mutations; 28/28 expected outcomes. Tests run in ChatGPT JavaScript runtime using the exact function definitions serialized into the repository modules; no Node CLI or CI run. Negative results:

| Mutation | Expected rejection observed |
|---|---|
| count | alert count |
| overlap | alert overlap |
| unavailable-complete | unavailable alerts require PARTIAL |
| unavailable-verdict | unavailable alert verdict |
| duplicate-observation | observations IDs |
| unperformed-count | unperformed count |
| observation-unperformed | observation coverage |
| invalid-time | clock original_time |
| missing-evidence | observation evidence |
| unverified-source-hash | evidence digest mismatch |
| dangling-claim-reference | claim evidence |
| unsupported-observed | unsupported claim |
| vendor-only-observed | vendor assertion alone |
| unknown-no-gap | unknown without gap |
| negative-unperformed | negative claim coverage |
| negative-nonzero | negative claim coverage |
| decision-unknown-alert | unknown alert decision |
| missing-alert-decision | decision accounting |
| unsupported-confirmed | confirmed effect requires scoped observation |
| executed-action | response state |
| blank-owner | action fields |
| language-extra | language set |
| claim-parity | KO/EN customer claim_ids |
| action-text-missing | action text mapping |
| decision-parity | KO/EN customer decision_ids |
| analyst-incomplete | analyst completeness |

Structural check only. No actual case evidence, no independent analyst, no semantic parity, no production acceptance. Python Office integration and long-content layout regression pending. The previous 19 Python Office checks were not rerun because unchanged.
