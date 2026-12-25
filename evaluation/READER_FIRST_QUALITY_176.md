# Reader-first quality record §176
Scope: the same eighteen reports as §172 (13 case reports covering 15 cases and 277 alerts, 5 period reports) and the package from §173 to §176. Tenant evidence, captures and reports stay outside Git. Where the numbers differ, this record replaces §172.

## 1. Runs in new sessions
Each run started from the package alone, signed in to the live console with its own work session, and had to deliver all 12 files. The author's results were not available to it.

| Package | Case run | Period run |
|---|---|---|
| 71127be (§173) | complete: 6 alerts, 12 files, audit 0 failed; same verdicts as the author, 6 of 6 | complete: one week, 12 files, audit 0 failed; same counts |
| e20cfbb (§174) | complete: 13 alerts, 12 files, audit 0 failed; same verdicts, 13 of 13 | complete: one month, 12 files, audit 0 failed; same counts |
| 8841677 (§175) | **incomplete**: the console connection asked for a new sign-in after ten minutes; 6 of 14 originals never searched | **incomplete**: 76 of 263 cases exported before the same sign-in request |
| **96f8038 (§176, final)** | **complete**: 14 alerts, 12 files, audit 0 failed; same verdict as the author for 9 of 14 at the time, 11 of 14 after the author corrected two | **complete**: one week, 263 of 263 cases, 12 files, audit 0 failed; same counts |

A result of an earlier package is not a pass of the final one. The two runs of 96f8038 are the ones that count. Later commits change records only, not the packaged files.

The three verdicts that still differ in the last case rest on alerts whose originals are not in the store: a port scan known from a summary (true positive or inconclusive), a rare application (inconclusive or false) and a blocked exploit named as a compromise (false or inconclusive). An independent analyst should decide them.

## 2. What the runs found
- **A wrong conclusion of the author.** One case report said that all repeated logons failed. The event store holds 1,527 failures and then a success from the same source and account, with special rights, followed by remote desktop and PowerShell. No alert shows it, and the platform summary found none. The report is now urgent.
- **A half-true statement.** Two reports said that the database attempt failed. The export did fail (70 replies, all errors), but the same connection had opened as root and listed the databases before.
- **Arrival time taken as event time.** For traffic records the tool printed when the record arrived, about half a minute late in one case, which put a download after the program it started. IDS and file records now use the time the sensor saw them; some had arrived several minutes later.
- **Tools:** backlog and repeat counts for both periods, age limit off by part of a day, the signature of a correlated event printed beside another connection, a heading alone at a page end missed by the audit.

- **A second wrong conclusion.** One report called an outside SSH logon unproven and said that no failure came before it. The store holds 807 failures in 2 minutes 36 seconds, and the long session starts right after they stop. The verdict is now true positive and the case urgent.
- **Three verdicts that broke our own rule.** Counts of 1,052, 115 and 18 failed logons are platform figures; the store holds one failure each. They are now inconclusive.

After the first finding, the claims of absence that could change a conclusion were searched for in the event store in eight more cases: account creation, service installation, later logons, tickets, traffic to the control address. None was found. For two of them we could not confirm that the source collects such records; the reports say so.

## 3. Current numbers
| Measure | Value |
|---|---|
| Originals matched by field | 247 of 277 (89.2%) |
| Matched by ID only | 0 |
| Same connection in the traffic store, detection record missing | 11 |
| Not found, searched again on 25 December over 30 days | 19 |
| Different original events | 252 |
| Verdicts TP / FP / Inconclusive / BP | 182 / 58 / 27 / 10 |
| Agreement with the platform | 153 of 243 |
| Report files, pages, audit checks, failures | 216, 1,352, 2,510, 0 |

## 4. Not done
- Independent analyst verdicts, reader tests, model comparison: NOT_RUN. There is no independent score. **No pass is claimed.** The threshold stays at 85.
- The four held-out cases are unopened. Results with and without the PLC case: NOT_RUN for both.
- Official PowerPoint master and logo: not found in the material we can reach.
- A run from an installed copy of the Skill.

## 5. Known limits of the final package
None changed a verdict in the runs; they are left for the next version so that the tested package stays the delivered one.
- An alert whose ID carries an earlier replay date is listed with that date as its original time.
- `original` refuses a correct UTC time when the store file holds it only in browser time.
- The note about replaced addresses also appears when only source and destination are swapped.
- `case_list.py` does not mark a possible continuation that shares the target with the full case.
- The A deck prints all rows of missing measures, not the first three.
