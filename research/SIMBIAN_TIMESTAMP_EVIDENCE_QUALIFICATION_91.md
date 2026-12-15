# Simbian public sample: timestamp evidence qualification — §91

Status: development-only evaluation of evidence retrieval, not AI verdict accuracy, verified real-world effects, or independent report approval. The public sample is a simulation benchmark, one campaign/seed; no qualified Case-level held-out corpus was admitted.

## Actual acquisition
Acquired from https://github.com/simbianai/cyber_defense_benchmark at immutable revision e8b86d01ccefe338d455e61505ca285943635b27. Publisher README and LICENSE state MIT (2026 Simbian AI, Inc.). Public sample retained privately; no raw payloads, flag timestamps, identities, or answer material in project Git. Publisher method and current public sample documentation: https://github.com/simbianai/cyber_defense_benchmark/tree/e8b86d01ccefe338d455e61505ca285943635b27/datasets and https://huggingface.co/datasets/simbian/cyber-defense-benchmark. Full multi-seed access not acquired. Current public source checked 2026-12-16 KST. Prior project source inventory checked; no known prior Simbian sample, but no proven cross-corpus or pretrained-model disjointness.

| File | SHA-256 |
|---|---|
| sample.zip | 95fac13ce7169e02a58e6038be2b7855832c7b05df59702e70d8a64fc523e264 |
| sample.json | 88faad61b806c1c0c6705890ac7c610085e62c9b781395c1563c86a855e79170 |
| sample_flags.json | 66da1aca6f2347c4894382dd423cc3f489d6a21b323b4e70836bbac52a34f9b2 |

Actual ZIP integrity and both extracted hashes pass. Exact archive members separated into private observable and evaluator directories (0700, files 0600). Logs 155,350 physical rows, 16 distinct Hostname values; publisher seed 176. 3,912 flag entries, 3,769 distinct canonical flag timestamps; 143 excess entries at repeated timestamps, not necessarily duplicate flag semantics. Every flag timestamp occurs in the source. 51,329 distinct source timestamps. 2,679/3,769 flagged timestamps have multiple source rows; 8,658 source rows occur at flagged timestamps. This cannot label all 8,658 rows malicious. No independently verified business approval, compromise effects, case inventory or benign gold inferred. Metadata/file layout separation is not independent access-control attestation; the author can access both folders. No individual flag values displayed in this study.

## Fixed evidence-collection baseline
Source-only candidate selector fixed before evaluator join; channel/event-type categories (identity, process creation, service/task). No LLM run, no trained detection model, no optimization on labels. Source candidates frozen with SHA-256 047f96cbb023d965f9fde42f90e1b2bcf6996f23a5b3f4bbaca43273516d4a4f; evaluator takes these references and separate publisher flags. Actual publisher score_hunt function from pinned checkout invoked, not reimplemented. Compare three distinct grains: selected physical rows, submitted unique timestamps, matched publisher flags and official narrative/tactic-weighted coverage.

| Collection | Rows | Distinct submitted time | Flagged time | Matched flag entries | Official coverage |
|---|---:|---:|---:|---:|---:|
| Identity | 403 | 307 | 5 | 6 | 6.8871% |
| Process creation | 724 | 665 | 85 | 137 | 30.2277% |
| Service/task | 33 | 17 | 0 | 0 | 0% |
| Combined | 1160 | 969 | 90 | 143 | 36.2170% |
| All source timestamps control | 155350 | 51329 | 3769 | 3912 | 100% |

Combined unique flagged timestamp coverage 90/3769=2.3879%; yield 90/969=9.2879%; 57 of 90 hit timestamps have multiple original rows. All-timestamp control yields 3769/51329=7.3428% while official score is 100%. This is a saturation control demonstrating why this metric alone cannot grade forensic attribution, report usefulness, false-positive rates or malicious verdict accuracy. Unflagged timestamps are unlabelled here, not independently verified benign. Neither 36.22% nor 2.39% is Case F1. The pinned scorer code actually aggregates all supplied flags; sample relevance values are exclusively 1 or 2, so no relevance-filter discrepancy affects these observed results. No generalization beyond this one public seed.

## Reproduce
Use the pinned source files privately and an isolated evaluator. Never hand candidate selection to a runtime with access to gold files in a real blind evaluation. The following local research procedure is not an independent agent run.

```sh
python3 research/tools/select_simbian_evidence.py /private/observable/sample.json /private/observable/candidates.json
python3 research/tools/evaluate_simbian_evidence.py /private/observable/candidates.json /private/evaluator/sample_flags.json /private/pinned/simbian /private/evaluator/aggregate.json
cd research/tools && python3 -m unittest -v test_simbian_evidence
```

Three synthetic unittest methods passed, including six invalid candidate mutations and timezone checks. Hardened evaluator rejects invalid row bounds, category, timestamp, duplicate references and multiplicity; it does not authenticate arbitrary submitted candidate fields against source bytes. Real source selection was generated directly from exact pinned source; candidate and flag digests recorded; final aggregate SHA-256 3c64f28730f50bc6112a57622cbdb0c64fee445a2614e26252026ad5423e4d77. No labels exposed in output. A real independent evaluation must verify candidate source row/field bindings, enforce bounded query/submission budgets and access separation, then measure retrieval separately from scoped verdict/outcome/confidence, material claim provenance, response practicality and human reader tasks. The existing WP9 paired Case-level metric requires independently adjudicated Cases, not this timestamp benchmark.

Next: source-only bounded investigation and report reconstruction using actual specific row locators and corroborating observations; freeze submitted evidence before evaluator matching. Report flag matches as supplementary retrieval check only. Seek independently adjudicated outcome/authorization controls and an unexposed scenario family; one public seed cannot qualify as final held-out corpus.
