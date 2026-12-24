# Reader-first quality record §165
Scope: the reader-first case and period reports of §163 and §164. Tenant evidence, captures, reports and review sheets stay outside Git.

## 1. Which formats exist, and how many files
A format is one reader x cadence x language x file type. Files are the reports actually built. The two numbers are not the same thing.

| Cadence | Formats required | Formats built | Report sets built | Files built | State |
|---|---:|---:|---:|---:|---|
| Case | 12 | 12 | 5 (6 cases; two were one event) | 60 | final for the demo snapshot |
| Daily | 12 | 12 | 1 | 12 | final |
| Weekly | 12 | 12 | 1 | 12 | final |
| Monthly | 12 | 12 | 1 | 12 | final |
| Half-year | 12 | 12 | 1 | 12 | interim: 16 July to 23 December only |
| Annual | 12 | 12 | 1 | 12 | interim: no records for January to March, May and June |
| Total | 72 | 72 | 10 | 120 | official brand not applied |

"Built" means generated from one content file with the shared builders and rendered. It does not mean reviewed by an independent analyst or accepted by a reader.

## 2. Mechanical audit
`templates/office/reader_first/audit_reports.py` checks a finished set: 12 files that open; no placeholder text or internal codes for readers A and B; language; the same addresses, times and file names in Korean and English; headline and status strip on the opening; every action with time, owner, task and proof; every alert listed with a reason; captures unchanged; missing measures stated; and, on every rendered page, no text outside the page, text over text, near-empty page or cut word.

Result on 10 sets: 120 files, 683 pages and slides, 1,190 checks passed, 0 open. Every page and slide was also viewed as a contact sheet, enlarged where needed. The first run found and led to fixes for:
- one blank page (a table spacer pushed onto its own page) and four pages holding only one or two lines;
- a diagram label wider than its box, a table heading and an alert name cut mid-word, table text touching the row line;
- one time range written in one language only;
- executive decks that did not say which measures are missing.

Stored-original comparison after the rebuild: 291 of 291 values match (36 and 255).

## 3. Score profiles
Two weightings exist. This record uses REPORT_QUALITY_RUBRIC v0.1 as the working profile, as directed by the owner. Results under the two profiles must not be mixed or converted.

| Dimension | Rubric v0.1 (used) | PROJECT_PLAN 9.1 |
|---|---:|---:|
| Evidence accuracy and source | 25 | 25 |
| Investigation and alternatives | 20 | scope and correlation 15 |
| Judgment and uncertainty | 20 | 20 |
| Actionability | 15 | 15 |
| Reader comprehension | 15 | 15 |
| Design | 5 | 10 |
| Pass | 85 and all hard gates | 85 and all hard gates |

Practical difference: v0.1 rewards investigation depth 5 points more and design 5 points less. A report that looks good but skipped alerts loses more under v0.1.

## 4. Author self-assessment (not a score)
The author rates each measurable dimension 3 of 4. A 4 needs someone else to reproduce the claims, which has not happened.

| Dimension | Author | Why not 4 |
|---|---:|---|
| Evidence | 3 | original alert JSON read for all 42 alerts, but not matched to the event store |
| Investigation | 3 | alternatives recorded, but no owner, asset or approval lookups |
| Judgment | 3 | no second analyst has checked the verdicts |
| Actionability | 3 | proposed owners and deadlines are not confirmed by the customer |
| Comprehension | not rated | needs readers |
| Design | 3 | official master and logo not applied |

That is 63.75 of the 85 points an author can rate. Even with full marks for comprehension it would be 78.75, below 85. **The reports therefore have not reached the acceptance line, and no pass is claimed.** What moves the result: independent verdicts, event-store matching and reader answers.

## 5. Independent review, ready to start
A private packet is prepared: (1) originals only, with a blind verdict sheet; (2) the reports and a scoring sheet with the hard gates and profile v0.1; (3) separate reader folders for A, B and C with question sheets based on THREE_AUDIENCE_READER_TASKS_21. Verdicts are recorded before a report is opened. Completed results go through `evaluation/review_receipt.mjs`.

## 6. Unseen cases
Four primary cases and four reserves were drawn before any was opened: 215 candidate cases of 19 types, one per type, seed 20261224. Manifest SHA-256 `5e436df5de021709a77a9d50b4dc640dd4c5bab52123c7a00e62ecb15b309836`. Rules: freeze the Skill commit first; do not change the Skill while the four are analysed; keep every result, including failures; the label comes from an independent analyst, not from the author or the platform.
They come from the same demonstration tenant, so they test unseen cases, not unseen customers.

## 7. Skill check
| Check | Result |
|---|---|
| Package builds, unpacks, and its tests pass from the unpacked copy | PASS |
| Packaged as a plugin folder: `claude plugin validate` | PASS with warnings |
| A new Claude Code process lists the skill at start | PASS |
| That process answers a request with the skill | NOT_RUN: the available command line is not signed in |
| Installed in the owner's Claude account and run from a chat | NOT_RUN: needs the owner to add it |

## 8. Not run
Independent verdicts; reader answers; the four unseen cases; model comparison (model list and cost not approved); event-store matching; official brand; a scheduled run (needs separate approval).
