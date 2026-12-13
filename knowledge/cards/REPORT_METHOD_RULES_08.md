# Report method knowledge cards v0.8 — DRAFT
Source: research/SIABENCH_PINNED_REVIEW_01.md. Three revision-pinned scenario previews inspected, no PCAP or independently verified labels.
| ID | Rule | Verification |
|---|---|---|
| K-043 | Decoder anomaly is not automatically an attack. | Inspect packet provenance, actual protocol, timestamp and available endpoints; explicitly mark unavailable values. |
| K-044 | Verify application roles before attribution. | For authentication failures, inspect request/response direction, actual account, authorization and outcome; do not infer successful compromise from an IDS TP. |
| K-045 | Remove hidden evaluation labels from all input surfaces. | Neutral IDs/paths, remove label-bearing metadata and answers; inspect nested content and actual sanitized bytes; keep evaluator mapping separate. |
