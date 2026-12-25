# Reader-first quality record §176
Scope: the same eighteen reports as §172 (13 case reports covering 15 cases and 277 alerts, 5 period reports) and the package from §173 to §176. Tenant evidence, captures and reports stay outside Git. Where the numbers differ, this record replaces §172.

## 1. Runs in new sessions
Each run started from the package alone, signed in to the live console with its own work session, and had to deliver all 12 files. The author's results were not available to it.

| Package | Case run | Period run |
|---|---|---|
| 71127be (§173) | complete: 6 alerts, 12 files, audit 0 failed; same verdicts as the author, 6 of 6 | complete: one week, 12 files, audit 0 failed; same counts |
| e20cfbb (§174) | complete: 13 alerts, 12 files, audit 0 failed; same verdicts, 13 of 13 | complete: one month, 12 files, audit 0 failed; same counts |
| 8841677 (§175) | **incomplete**: the console connection asked for a new sign-in after ten minutes; 6 of 14 originals never searched | **incomplete**: 76 of 263 cases exported before the same sign-in request |
| §176 | NOT_RUN | NOT_RUN |

A result of an earlier package is not a pass of the final one. The final package still needs one complete run of each kind.

## 2. What the runs found
- **A wrong conclusion of the author.** One case report said that all repeated logons failed. The event store holds 1,527 failures and then a success from the same source and account, with special rights, followed by remote desktop and PowerShell. No alert shows it, and the platform summary found none. The report is now urgent.
- **A half-true statement.** Two reports said that the database attempt failed. The export did fail (70 replies, all errors), but the same connection had opened as root and listed the databases before.
- **Arrival time taken as event time.** For traffic records the tool printed when the record arrived, about half a minute late in one case, which put a download after the program it started. IDS and file records now use the time the sensor saw them; some had arrived several minutes later.
- **Tools:** backlog and repeat counts for both periods, age limit off by part of a day, the signature of a correlated event printed beside another connection, a heading alone at a page end missed by the audit.

After the first finding, the claims of absence that could change a conclusion were searched for in the event store in eight more cases: account creation, service installation, later logons, tickets, traffic to the control address. None was found. For two of them we could not confirm that the source collects such records; the reports say so.

## 3. Current numbers
| Measure | Value |
|---|---|
| Originals matched by field | 247 of 277 (89.2%) |
| Matched by ID only | 0 |
| Same connection in the traffic store, detection record missing | 11 |
| Not found, searched again on 25 December over 30 days | 19 |
| Different original events | 252 |
| Verdicts TP / FP / Inconclusive / BP | 184 / 58 / 25 / 10 |
| Agreement with the platform | 155 of 243 |
| Report files, pages, audit checks, failures | 216, 1,351, 2,510, 0 |

## 4. Not done
- Independent analyst verdicts, reader tests, model comparison: NOT_RUN. There is no independent score. **No pass is claimed.** The threshold stays at 85.
- The four held-out cases are unopened. Results with and without the PLC case: NOT_RUN for both.
- Official PowerPoint master and logo: not found in the material we can reach.
- A run from an installed copy of the Skill.
