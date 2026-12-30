# Content file fields
A content file is a Python module with one dict `C`. Text for readers is `L("한글", "English")`; both are required. Plain strings are for values that are the same in both languages. Keep real files outside Git. Runnable examples: `synthetic_export_case.py` (recommended), `synthetic_case.py`, `synthetic_period.py`.

## Case
| Field | What it holds | Limit |
|---|---|---|
| `file`, `footer`, `kicker`, `scope` | output name; data source on every page; report type and case; tenant, as-of time, alerts reviewed | one line |
| `headline` | conclusion and what to do | 80 KO / 150 EN |
| `summary` (B, C), `exec_summary` (A) | the case in 4-6 sentences; the same for executives, no codes | 300 / 520 and 260 / 450 (5 and 4 lines on the first slide) |
| `strip` | 4 of (label, value, note, colour); colour is `red`, `amber` or `navy` | value 12 KO / 25 EN |
| `qa` | 4 of (question, answer): what happened, real compromise, what is affected, how urgent | one sentence |
| `confirmed`, `unknown` | 3 each; confirmed items end with the alert numbers | two lines |
| `actions` | (when, owner, task, proof of completion, escalation condition), most urgent first; page 1 shows the first 3 | 3-5 items |
| `decisions`, `risk`, `next_update` | (decision, effect of doing and of delaying); business meaning; what comes next | 2-3 items |
| `nodes`, `edges`, `flow_note`, `flow_title` | boxes (id, x, y, w, h, title, note, colour `red`/`amber`/`grey`) inside x 0-100, y 0-38; arrows (from, to, alert numbers, True if confirmed, False for a failed or unproven step). `edges` may be empty when times do not support a sequence; then override `labels["flow"]`, for example "What was recorded". A label on an arrow must fit between its two boxes (about 6 letters for a gap of 8); the build shrinks it to 9 pt and then stops | 6 boxes |
| `export`, `offset` | path of the "All Columns" case export; browser time zone in hours (default 9) | |
| `groups` | dict(`n` alert numbers, `name`, `v` TP/BP/FP/INC, `conf` H/M/L, `why`). Every alert in exactly one group | `why` 2 sentences |
| `checks` | (alert number, export column, expected value): the original field behind each key statement. Part of a text is enough; a number of up to 7 digits must match in full | 8 or more |
| `mask` | names, addresses or paths of people outside the case, for example `["lee@other.example"]`. Replaced by "[name masked]" everywhere; the export is not changed | |
| `store` | files exported from the event store (CSV or saved JSON). Their values count as originals in the number check | |
| `original` | {alert number: ("YYYY-MM-DD HH:MM:SS" UTC, original fields or "")} where the store shows another time or host than the alert. It replaces that row of the register and must be in a `store` file | |
| `outcomes` | what came after failed logons: dict(`n` alert numbers, `query` with the tenant and time range, `hits`, `success` True/False, `found` text for the reader, and `control` when `hits` is 0: the rows a query that must return something gave in the same store). Required for every alert that shows or claims a failed logon or holds a script that guesses passwords. A success from another year is not a later success: set False and say so in `found`. The `found` text is shown in the C table of searches | |
| `siblings` | what else the window or script behind a true positive started: dict(`n` alert numbers, `query` with the tenant and range, `hits` including the alert's own record, `found` text for the reader, `extra` [(time UTC, command)] for each action that matters and raised no alert). Every time in `extra` must appear in the text. Required when a true positive (event 1) began in PowerShell, cmd or a remote session; its `found` text is shown in the C table of searches | |
| `spread` | how far it went: dict(`n` alert numbers, `query` with the tenant and range, `hits`, `control` when 0, `found` text, `what` the row title in both languages; needed when there are several entries, so that each row says what was asked). Two questions: which other machines reached the attacker's address, and what an entered machine ran and where it went next. Required for a true positive named C&C, malware, trojan, emerging threat or ransomware with an address, and whenever `outcomes` holds a success | |
| `chains` | the steps told as one sequence: dict(`steps`, `within` hours, default 24, `why`). A step is an alert number, (time UTC, what) from a `store` file, or (alert number, start time UTC, how you got it). The build checks order, distance and a shared host, address, account or process; `why` explains a link the fields do not show. `[]` when no sequence is claimed | |
| `recounted` | alert numbers whose platform count you replaced by counting the single records in `store` | |
| `derived` | {value: reason} for values you calculated; everything else in the text must be in an original | |
| `verdict_note` | totals per verdict, difference from the platform, "not yet independently reviewed". Shown in every B and C file; A shows a fixed "not reviewed" line until `reviewed` is True | |
| `findings` | dict(`title`, `text`, `limit`, and `table` with optional positive widths `tw` (exactly one per column; defaults reflect the actual column count), or `cap`=(file, (left, top, right, bottom) share to CUT from each side, caption); (0,0,0,0) keeps the whole picture) | 2-3, one table or capture each (the build refuses both) |
| `capture_dir`, `cap_context` | folder of original captures; (file, crop, caption) shown in C only | |
| `hypotheses`, `conflicts` | (explanation, for, against, rating); (item, observed, how we treated it). The first conflict is the time or data note shown to B | 2-3 items |
| `attack`, `searched` | optional, C only: (technique ID and name, alert numbers, what was seen); (source, result) | |
| `coverage` | (what, done / total). Include what was not done | 4 rows |
| `act_title`, `act_title2`, `alert_title`, `dec_title`, `unk_title`, `hyp_title`, `conf_title`, `led_title`, `scope_title` | slide titles; write conclusions, not topics | one line |
| `labels` | optional overrides of `labels.py`, for example `flow` | |

Without an export, give `alerts` = (number, time, name, score, platform verdict, analyst verdict, reason) and `ledger` = (number, original fields, original UTC time), one row per alert. The build cannot compare these with the originals, so check them yourself.

## Period
Same first-page fields and length limits (`file` to `qa`, `decisions` and `risk` for A, `next_update`, `coverage`), plus:

| Field | What it holds |
|---|---|
| `period` | `daily`, `weekly`, `monthly`, `half` or `annual` |
| `act_heading`, `actions` | plan for the next period; five values as above |
| `sections` | dict(`aud` such as `"ABC"`, `title`, `text`, optional `chart` or `table` with `tw`, `limit`, `boldcol`, `only` = `docx` or `pptx` to leave it out of the other format). A gets the sections whose `aud` holds A; keep that to 2 |
| `export` | case-list CSV files, one path or a list. The build then stops when a case number, address, time, file name or large number in the text is in none of them |
| `derived` | {value: reason} for calculated or outside values, as for a case |
| `chart` | dict(`kind` `stack` or `bar`, `cats`, `series`=(name, colour key C/H/M/L/ONE, values), `note`) |
| `unmeasured` | (measure, why it is missing, what is needed) |
| `compare` | dict(`previous`=(start, end), `current`=(start, end), `records`=[creation times], `note`). Ends are exclusive. `note` is required when the periods are not like for like |
| `checks` | (name, computed, source); a difference stops the build. Compute with `case_list.py` instead of typing both sides |
| `un_title`, `dec_title`, `scope_title` | slide titles |

The number check looks for the digits anywhere in the exports, so it catches a mistyped address or case number, not a wrong count: put every count in `checks`. `unmeasured` holds 3-5 rows; the A deck prints all of them, so keep it to what an executive needs. A start with real exports:

```python
import sys; sys.path.insert(0, "templates/office/reader_first"); import case_list as cl, datetime as D
FILES = ["a.csv", "b.csv"]; A, B = D.datetime(2030, 1, 1), D.datetime(2030, 2, 1); P = cl.before(A, B); cases = cl.load(FILES); r = cl.summary(cases, A, B, P)
C = dict(..., export=FILES, derived={"1,234": "sum of ..."}, checks=[("new", r["new"], 57)],  # 57 read by eye from the console list
         compare=dict(previous=(P, A), current=(A, B), records=[c["created"] for c in cases], note=L("...", "...")))
```

## Record where each statement comes from
Keep a private note next to the content file: statement, source file or screen, field, and whether it was read, calculated or judged. The build catches a wrong number or address, not a wrong cause or conclusion, so read every sentence that explains *why* against that note before you hand over.
