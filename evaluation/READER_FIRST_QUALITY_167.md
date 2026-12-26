# Reader-first quality record §167
Scope: the same thirteen case reports (15 cases, 277 distinct alerts) and five period reports as §166. This record covers the check of every alert against the event store, a second reading of every verdict, and the CI failure. Tenant evidence, captures and reports stay outside Git. Where the numbers differ, this record replaces §166.

## 1. Originals
| Check | Result | What it does not show |
|---|---|---|
| Original record named by every alert | 277 of 277 | that the record exists in the store |
| Different original events | 252. Some alerts share one event, also across cases, after the replay changed document ID, host, address or time | |
| Found in the event store | **239 of 277.** 203 agree in every compared field that carries evidence (command, process ID, bytes, result code, signature); 36 alerts of one endpoint product were matched by unique ID only | the store holds the replay of the following day, so this shows the same event, not the same copy |
| Not found in the store | 38, looked up by document ID as well. These rest on the fields attached to the alert, and their reports say so per case | |
| Console alert count against report count | equal, and not counted as a check of the originals | |

What the store changed or settled:
- One case read as a single stolen account. The store holds six sign-in and directory records for it in two weeks, each from a different organization's connection. The report now says the link is not supported.
- "25 failed sign-ins": one raw record. "1.77 GB sent": one raw connection of 354 bytes. Both are now reported as platform figures without support.
- In one case the replay had changed times, addresses and PC names inside the alerts too. The report had told of remote access "seconds after" a scan; the originals are 14 hours apart and on other machines. The passage is rewritten. Every other matched alert that carries an original time agrees with the store.
- Alerts in three cases carry other PC names and addresses than the raw event they came from. They are handled once and have one verdict everywhere.

## 2. Verdicts
A second reader (three separate runs of a model of the same kind) judged all 277 alerts from original fields only, without the platform verdict or the author's. It agreed on 231 (83.4%, kappa 0.70). The 46 differences were settled from the originals. **This is not an independent analyst review**, and the changed verdicts were not read a third time.

| | TP | FP | Inconclusive | BP | Agrees with the platform |
|---|---:|---:|---:|---:|---:|
| §166 | 168 | 58 | 42 | 9 | 155 of 243 |
| §167 | 183 | 58 | 26 | 10 | 156 of 243 |

Kinds of error found outside the case where the first ones appeared: a command reported as if it had worked; a service account read as the logon account; platform counts and guessed logons stated as fact; unknown approval used as a reason for "inconclusive"; one event judged differently in two cases; a story built on names and times that the replay had changed. SKILL.md section 3 now rules on each, and `case_export.py` prints shared events, replaced addresses, platform counts and guessed logons.

## 3. Reports
All 18 sets were rebuilt: 216 files, mechanical audit without an open failure. Reading the slides found two faults the audit had missed: text running into a picture, and table rows too low for Korean type. The generator is corrected and the audit now finds the first one. Each case report states how many different events, how many found in the store and which alerts lack evidence. A demo tenant recreated the same cases under other numbers the next day, so reports state the date of the case number. One checking script had read an older copy of a report's content; it now reads the current one, so its earlier pass did not cover later changes.

## 4. CI
`pull_request_target` runs ended in `startup_failure` because GitHub restricts that trigger on public repositories by default since 2 December 2026. The same gate now also runs on `pull_request` with read-only rights and the same pinned commit (`governance-floor-pr.yml`). The old workflow is kept because the shared policy checker requires it, and stays red until the owner allows the trigger in an Actions policy or changes the shared policy. Limit: a pull request could edit the new workflow file.

## 5. Skill run in new sessions
Each run was a new session that got only the package and the task: no verdicts, no earlier report, no help.

| Package | Task | Result | Against the author's own work |
|---|---|---|---|
| 53290cd | one named case from the live console (11 alerts) | 12 files, 145 checks, 0 failed; 10 of 11 originals found | same verdict on 11 of 11 |
| 53290cd | monthly report from case-list exports | 12 files, 129 checks, 0 failed | every count the same |
| 1301b20 | another named case from the live console (3 alerts) | 12 files, 145 checks, 0 failed; 3 of 3 originals found | same verdict on 3 of 3; it also found the changed times the author had missed |
| 1301b20 | a month the author had not reported | 12 files, 129 checks, 0 failed | new cases, severity, backlog and types equal a separate count |

Limits: the reader is the same kind of model using the same rules, so agreement shows that the Skill repeats its result, **not that the verdicts are right**. Both cases belong to the thirteen used in development, under new numbers; neither is a held-out case.

The runs reported 52 faults or gaps in all. Those that could change a conclusion are corrected: original fields for cloud, directory and Kerberos records; `mask` for outside names; leftovers of another organization; search by document ID and by the records behind a correlation; `store` and `original` for values the replay changed; following the parent process; whole-month comparison; detections that stop; and **cases that only continue one that had reached 1,000 alerts** (22 of 82 Critical cases in the half-year), which the period reports now state. After these corrections the content of the last two runs was rebuilt with the changed code without a failure; no new session has used the corrected package from start to finish.

## 6. Not done
- Independent analyst verdicts, reader tests with the three roles, model comparison: NOT_RUN. The author's own assessment stays below 85 and is not a score. **No pass is claimed.**
- The four held-out cases stay unopened. Results with and without the PLC case: NOT_RUN for both.
- Official PowerPoint master and logo: not found in the project's development hosts, earlier packages or conversations. An earlier report package was found and its hash matches the record; it holds no master or logo. The neutral design is not a replacement for the brand.
