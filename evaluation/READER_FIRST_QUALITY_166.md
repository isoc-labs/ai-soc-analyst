# Reader-first quality record §166
Scope: thirteen case reports (15 cases) and five period reports, and the Skill run by separate agents. Tenant evidence, captures, reports and review sheets stay outside Git. This replaces the counts in §165; the score profiles and the review method there still apply.

## 1. Formats and files
A format is one reader x cadence x language x file type. Files are the reports actually built.

| Cadence | Formats required | Formats built | Report sets | Files | State |
|---|---:|---:|---:|---:|---|
| Case | 12 | 12 | 13 (15 cases; two pairs were one event) | 156 | final for the demo snapshot |
| Daily, weekly, monthly | 36 | 36 | 3 | 36 | final |
| Half-year | 12 | 12 | 1 | 12 | interim: 16 July to 23 December only |
| Annual | 12 | 12 | 1 | 12 | interim: no records for January to March, May and June |
| Total | 72 | 72 | 18 | 216 | official brand not applied |

## 2. What was checked, and by what
| Check | Result | What it does not show |
|---|---|---|
| Mechanical audit of 18 sets | 216 files, 1,310 pages and slides, no open failure | that the analysis is right |
| Every page viewed as a contact sheet | done by the author | reader understanding |
| Text against console exports, 8 new cases | 219 statements, no difference | cause and intent |
| Text against stored originals, 5 earlier sets | 291 of 291 values | event store agreement |
| Case list used for period reports against a second, separate export | 262 of 262 cases agree on time and severity | cases deleted before the first export |
| Analyst verdicts, 277 distinct alerts | TP 168, FP 58, inconclusive 42, BP 9; the platform's verdict agrees on 155 of the 243 it judged | which side is right: no second analyst yet |

## 3. Defects found in the reports, and fixed
- **Alert counts in the case lists of the weekly and monthly reports were too low.** They were taken from the case name ("and 57 others"), which is not the total. The Size column of the export showed 921 for that case; 158 of 262 cases differ. All period reports now use Size, and state "1,000+" where the console stops counting.
- Fifteen cases with much lower numbers than their neighbours had probably had their creation time reset for demonstrations. The reports counted them as new without saying so. They now say it.
- A closed count of zero had been read from the open queue. The basis is now the console's closed queue.
- Weekly drafts by the test agent gave causes for a fall in volume that no record supported. The Skill now forbids this.

## 4. Runs of the Skill by separate agents
Each agent received only the packaged Skill and the task, not this project's history. They are the same kind of model as the author, so this is a test of the instructions, not an independent judgment of quality.

| Run | Evidence | Outcome |
|---|---|---|
| Case, package at 635da51 | supplied export | 12 files, completed |
| Monthly, package at 635da51 | supplied list | 12 files, completed |
| Weekly, package at b77f677 | case list collected live from the console by the agent | 12 files, 72 pages, audit clean, 15 defects in the Skill reported. The first agent stopped after collecting; a second one wrote the report from its files |
| Case, package at b77f677 | live console | **not completed.** The original alerts of the case did not open, then the console sign-in ended |
| Case, package at 5b6100c | supplied export of 24 alerts and one capture | 12 files, 89 pages, audit clean, 86 statements matched. 14 defects reported |

**The last run was also a second reading of a case the author had already judged.** It agreed on 18 of 24 verdicts (75%); the agent had not seen the author's verdicts. Going back to the originals, the author changed five of the six: one "successful logon" was a failure, two alerts were one record with contradictory source addresses, one exploit signature did not fit the traffic, and a PsExec trace followed the written rule. One difference remains. That case report was corrected. This is agreement between two runs of one kind of model, not an analyst's review.

Changes made from the 14 case defects: Office 365 times are no longer shifted by nine hours (2 alerts were wrong); Windows account IDs are no longer masked as card numbers; the register shows the logon result and failure code instead of the platform's sentence; alerts from one original record and addresses replaced during replay are found and stated (33 alerts with replaced addresses in three cases); verdict totals and "not independently reviewed" reach every file; clock times are checked; the first-slide text limit is lower; the verdict rules cover the disputed kinds.

Changes made from the 15 weekly defects: `case_list.py` for the numbers a period report needs; period text checked against the case list; first-page length limits for periods; tables placed below long text and an overlap check in the audit; sections without a table keep their text in PowerPoint; long silent gaps inside a period reported; output written to a temporary folder first; what to do when originals cannot be read; which document wins when two disagree.

**These reader-first tests were not part of CI before this change:** the project runner did not enter the folder. It does now, so earlier CI results say nothing about these builders.

## 5. Not done
- Independent analyst verdicts, reader tests with the three roles, and model comparison: NOT_RUN. The author's own assessment stays below 85 and is not a score. **No pass is claimed.**
- Event store comparison: 0 of 277 alerts.
- Live case run from console to finished report, and a run from an installed copy.
- Official master and logo.
- The four held-out cases have not been opened. One belongs to a detection family used in earlier development, so results should be reported with and without it.
