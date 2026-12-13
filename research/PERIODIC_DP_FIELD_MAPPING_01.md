# Periodic reporting DP field observation — 2026-12-13
Status: PARTIAL; authorized PoC-APAC read-only observation. Owner directed PoC-APAC only; AIO excluded for this work unit. Public Git contains no tenant identifiers, URLs identifying cases, actual customer counts, screenshots or original source records.

## Actual observation and measurement boundary
- Home/dashboard content READY; independent interactive observation verified All Tenants, relative time type, last 5 hours, auto-refresh None. Dashboard displayed Case Status closed/total, Cases critical/total, Alerts critical/total, Users risky/total, Assets risky/total, five XDR kill-chain categories with critical/total and top-case scores. The five stage totals reconciled to displayed Alert total in this one snapshot; not a uniqueness proof or independent source validation. Closed/total and critical/total are different measures. The displayed plus-delta values have no verified comparison definition. No exact query start/end or per-tenant scope proven; do not call this a daily report.
- Highest-ranked visible case selected from an actual dashboard link without relying on a 70-point selection threshold; not evidence of compromise. HTTP 200 navigation, initial credential isolation unavailable, normal overview/content re-observation recovered. Table view READY confirmed all associated rows (2/2), blank platform Verdict cells. Both row-expansion property-metadata panels read, but only visible subset of field tables; not separate Alert Overview/Details/JSON. Same identity detection key and time bucket; one time anomaly and one location anomaly. Prior ASN/org and user-agent seen flags visible for location anomaly; these are platform-derived features, not proof of authorized access. Original sign-in status, MFA, device context, prior travel, clock provenance and user's authorization not verified. Independent verdict INCONCLUSIVE/UNKNOWN/LOW for both. No source-event lookup result or query count; exact named More info button and Find original records link not found. No response/state change.
## Measurement mapping
| Metric | Observed surface | Usability / remaining proof |
|---|---|---|
| Dashboard case/alert volume | Home Cases, Alerts total and critical | Platform snapshot only; verify distinct IDs, tenant, timestamp basis, exact time window and critical threshold before period-ledger use |
| Closed ratio | Home Case Status closed/total | Current widget ratio only; opening/ending stock, historical transitions, reopens and transfer effects unverified |
| Risky assets/users | Home Assets/Users risky/total | Platform risk classification; verify uniqueness/risk threshold and cohort; not confirmed affected assets/users |
| Alert stage distribution | Home five XDR stages | Counts reconcile to total for observed snapshot; stage semantics/unique IDs need proof; not proven attack progression |
| Case score and status | Case Detection and Associated Alerts table | Display score/severity/status/time, complete visible row inventory; no independent verdict implied |
| Actual verdict/outcome | Alert field metadata and source evidence | Unknown absent original and contextual evidence; do not turn blank vendor Verdict into FP/TP |
| MTTA/MTTD/MTTC/response/recovery | Not acquired | Null; require defined start/end clocks and actual evidence |
| SLA | Not acquired | Null; require documented contract and evaluable obligations |
| Coverage/uptime | Not acquired | Null; require contracted denominator and source-health history |
| Prior-period delta | Widget plus values visible | Comparator unspecified; do not use as verified growth |
| Tenant reports | All Tenants scope observed; case tenant label present | No customer report or isolation qualification from aggregate screen; verify explicit tenant filter/authorization and scope of each data query |
## Next gate
Obtain exact period boundaries, tenant-filtered Case and Alert inventory and count reconciliation; separate created cohort from historical lifecycle transitions; query sources and contract data only where authorized. Investigate case-level source records and verdicts before material incident claims. Retention and annual source coverage remain unknown. Do not publish private records or infer zero from missing history.
