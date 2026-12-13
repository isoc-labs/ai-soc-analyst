# Report method knowledge cards v0.9 — DRAFT
Source: research/ROOK_LABEL_REVIEW_01.md, actual 30 viewer rows. Raw bytes not admitted; no independent adjudication.
| ID | Rule | Required check |
|---|---|---|
| K-046 | Workflow disposition is not security verdict. | Unprocessed/closed/disrupted and vendor labels must not establish authorization, benignity or malicious intent. Check detector premise and incident linkage independently. |
| K-047 | Control outcome is scoped to the observed operation. | Firewall/WAF deny, flow reject, failed authentication, allowed traffic and HTTP success are individual outcomes; verify broader session/host effects before asserting compromise or containment. |
| K-048 | Verify collection coverage separately from service/integration health. | An OK integration may not collect relevant events. Document source, enabled collection, time/filter coverage and gaps; do not infer absence from uncollected telemetry. |
| K-049 | Do not treat fixed label probabilities as calibrated analyst confidence. | Preserve author/source confidence, verify label provenance and independent calibration; group shared lineage and do not claim independent corroboration. |
