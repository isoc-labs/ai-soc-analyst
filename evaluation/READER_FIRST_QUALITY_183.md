# Reader-first quality record §183
Adds to §182; everything not named here is unchanged. Candidate: source commit 808827bd8225cb04ed38f8d02123999d9bfcbc0a, package SHA-256 6b89c8eec872b07078c6dd85e0206121e849562b79e5e1de9877b0904f39e864 (132 files). This record was committed after the package was built and is not part of the tested code.

| Check | Result | Evidence |
|---|---|---|
| Layout faults of §182 | PASS | ten faults of the last new-session run fixed at their cause; the code faults have regression tests, the instructions in SKILL.md cannot have one |
| Tests | PASS | 110 reader-first (all from the unpacked package; on the server two are skipped, `pdftotext` is missing there), 2 bundle |
| Required CI on 808827b | PASS | four checks, read-only |
| 72 formats rebuilt with the candidate's code | PASS for form | 216 files, 1,458 pages, 2,726 audit checks, 0 failed; the new checks first found eleven nearly empty pages in reports that had passed before. Viewed by eye: Korean B decks of all 18 reports, diagrams of all cases in both languages, Korean Word of eight cases (C) and all periods (B, C); the rest only by the script |
| Originals | PARTIAL | 247 of 277 by field, 11 by connection only, 19 not in the store; stated in each report |
| Candidate in a new session: one case, console to files | NOT_RUN | the console asks for a sign-in |
| Candidate in a new session: one period report | NOT_RUN | same reason; last complete one: 068481f |
| Skill called by name | FAIL in this environment | a copy in the user skill folder is not known to the running session ("Unknown skill"). A run that reads SKILL.md by hand does not prove an installation; an account installation is part of the owner's UAT |
| Independent analyst, three readers, unseen cases, PLC case | NOT_RUN | packets ready and separate; cases are drawn on the day; threshold 85 |

Rebuilding reports is not a new-session run and is not counted as one. Development is frozen: only faults found in UAT or in the independent review are fixed next. One question was not asked in the other cases, for lack of a sign-in: who was connected remotely at the time. No acceptance is claimed.
