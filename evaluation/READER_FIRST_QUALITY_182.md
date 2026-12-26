# Reader-first quality record §182
Scope: eighteen reports (13 case reports covering 15 cases and 277 alerts, 5 period reports), the packages of 49c0c62, 068481f and the §182 commit, the new-session runs of 25 and 26 December and the model comparison of 25 December 2026. Tenant evidence, brand files, captures and reports stay outside Git. This record replaces §176 where the numbers differ.

## 1. Status by roadmap item
| Item | Status | Evidence | Open |
|---|---|---|---|
| R1 method and verdicts | PARTIAL | 277 of 277 alerts judged from exported fields; outcome, sequence, same-window and spread searches enforced by the build | verdicts are the author's; no independent analyst |
| R2 Skill in a new session | PARTIAL | five new-session runs complete on real tenant data, the last one with the final package (section 3); the period reports were last run with 068481f, and rebuilding that run's period content with the final package gave the same text in all 12 files; the Skill tool of the running session did not know the freshly installed Skill, so each run read the installed SKILL.md | a run from an account installation: NOT_RUN |
| R3 reports in the corporate design | PASS for form, NOT_RUN for readers | official master and logo (file hashes match the recorded ones) in 72 of 72 formats, 216 files, 1,475 pages, 2,726 audit checks, 0 failed; pages viewed | reader tests |
| R4 originals | PARTIAL | 247 of 277 (89.2%) matched by field; 11 connection only; 19 not in the store | the 30 cannot be recovered from this tenant's store |
| R5 independent evaluation | NOT_RUN | packets ready; the four unseen cases are unopened, but the console keeps alerts for about three days and only one of the four still has recent ones (section 7) | analyst, three readers, scores with and without the PLC case |
| R5 model comparison | done for three models, one run each | section 4 | models of other vendors: NOT_RUN |

There is no independent quality score. The threshold of 85 is neither met nor missed. **No pass is claimed.**

## 2. Originals
The earlier claim that the 30 missing originals were "searched by record UUID" was not good enough: in the 247 matched alerts the alert's UUID differs from the record's own in 173. The 30 were searched again by content (record number, ports, addresses, vendor event ID) over 2019 to 2026, one store at a time, each time with a record that had to be found. The control was found every time, the 30 never. The reference lookup of the API answers "unsupported" for these alerts, and several original index names point to another tenant, which is outside the permitted scope. The reports state for each alert which kind of proof it has.

## 3. What the new-session runs found, and what was changed
| Run | Result |
|---|---|
| 49c0c62, case of 32 alerts | complete, 12 files, audit 0 failed, 32 of 32 verdicts as the author, 32 of 32 originals by field |
| 49c0c62, second half of 2026 | complete, 263 of 263 cases, 12 files, audit 0 failed; the count differs from the author's by the 14 cases the demo recreated that day, all other numbers equal |
| 068481f, October 2026 | complete, 263 of 263 cases, every number equal to the values computed beforehand, 12 files, audit 0 failed. The originals of that month are no longer kept, so the run gave no verdict on any case and said so |
| 068481f, case of 24 alerts | complete, 23 of 24 verdicts as the author (the author's was corrected later), 23 of 24 originals by field, 12 files, audit 0 failed |
| ceda40c (final candidate), case of 6 alerts | complete, 6 of 6 verdicts as the author, 5 of 6 originals by field, 12 files, audit 157 checks, 0 failed, about 53 minutes. A usage limit interrupted it after the files were built; the same run wrote its log the next day from saved evidence |

- **A third wrong conclusion of the author.** A report explained three alerts by one remote installation on a domain controller. The same window had run the tool a second time, 25 seconds later, to open a command prompt there; no alert shows it. The case went from Medium to High.
- **The same search in every other case** found two more commands without an alert in one case: a password list tried against a server, and a second request for the domain key account. One verdict changed from inconclusive to true positive.
- **A fourth: how far the attack went.** The last case run found that the control program had run on a second machine and that a third already talked to its server. The author's report stopped at the first. The same two questions (who else reached the attacker's address, what did the entered machine do next) were then asked in every case. One more open point was settled: an outside script reported as "outcome unknown" had been fetched and called twice and stopped on an error; its server log had been read as missing because the author had looked for too little.
- **A fifth, found by the final package.** The run saw that another machine had been connected by remote desktop to the infected PC and to the domain controller at the time, and that the link had been opened twice before the alerted download. The author's report had the second write from that address but not the remote sessions. Checked in the event store and added: who sat at the controls is now an open question of that case, and that machine is part of the first action.
- **New stop rules:** failed logon without a search for a later success; a sequence whose order, spacing or shared host the originals do not bear out; a true positive from a window or script without a search for what else that window started; a named attacker's address or an entered machine without a search for the next ones. Each has regression tests.
- **File properties.** The corporate master left its last editor's name and slide list in every deck. Removed, and checked by the audit.
- **Review packet.** In five reports the evidence files were numbered in console order, not report order; a reviewer's answers would have been compared with the wrong alert. Renumbered.

## 4. Model comparison
Same evidence (67 alerts of four cases, names and platform verdicts removed), same rules, same task text, one run each, no console. The key facts were written down before the runs and graded with the model names hidden. Two cautions: the reference verdicts are the author's, and the author is a Claude Opus model, so agreement favours Opus; one run does not show variation.

| Measure | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|
| Agreement with the author's verdicts | 63 of 67 | 61 of 67 | 47 of 67 |
| Quoted values that are in the named field | 193 of 193 | 185 of 185 | 183 of 183 |
| Key facts found (16) | 15 | 15 | 10 |
| Numbers, addresses or files in the text that are not in the evidence | 0 of 66 (two are correct row counts) | 0 of 59 | 0 of 58 |
| False or unsupported conclusions | 1: calls an agent "installed" although its start is not recorded | 0 | 2: reports a mass download the originals do not show; cannot order a logon success after the failures |
| Minutes | 4.5 | 3.9 | 5.0 |
| Tokens | 286,000 | 245,000 | 228,000 |
| Estimated cost at list price | about $2.7 | about $1.2 | about $0.3 |

The cost is an estimate: the split between input, cache and output is not reported. Later searches showed that the agent had in fact started; the evidence given to the models did not hold that, so the point stands. Opus also named a link the author had missed (the tool on a server ran inside a remote session from an unlisted address); it was checked and added. No model invented a source value. The difference lies in judgement: Haiku took a platform count for a fact and left more alerts inconclusive. Reading of the result: Sonnet is good enough for a first pass at under half the price; Haiku should not decide verdicts.

## 5. Current numbers
| Measure | Value |
|---|---|
| Verdicts TP / FP / inconclusive / BP | 183 / 58 / 26 / 10 |
| Agreement with the platform | 152 of 243 |
| Different original events | 253 (one document ID in two stores had been counted as one record) |
| Failed-logon alerts with an outcome search | all; a success followed in three cases (1,527, 807 and 2 failures) |
| Tests | 103 reader-first, 2 bundle |

## 6. Known disagreements for the independent analyst
A rare inbound HTTPS connection (author: inconclusive; all three model runs and one earlier session: false positive), a blocked exploit reported as a compromise (false, inconclusive or true for the attempt), a port scan known only from a count.

## 7. Limits that remain
- The console kept alerts for about three days on 25 December. A case can only be examined while its alerts exist; older periods can be counted but not judged.
- Of the four cases reserved for the independent check, three were last updated between August and October and are probably no longer readable. None was opened to find out. A script draws replacements by a fixed rule on the day of the check. No readable unseen case contains a PLC, so "with PLC" stays NOT_RUN until one appears.
- One server sends no program records to the store. Whether the copied file was opened there cannot be answered from the platform.
- The audit does not see every table cell that is slightly too full or every last line that stands alone; the pages were also viewed by eye.
- "Who was connected remotely at the time" was not searched in the other cases: the console asked for a new sign-in on 26 December.
- Known small defects of ceda40c, left for the next version so that the tested package stays the delivered one: the register of an event 4688 record omits the program and its parent; every `spread` row carries the same title; a long arrow label can overflow on a slide without the audit seeing it; SKILL.md should name event 4104 and remote desktop sessions among the first searches, and its export size limit is only approximate.
