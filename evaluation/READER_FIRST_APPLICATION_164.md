# Reader-first application §164
Scope: authorized PoC demonstration tenant, read-only. Identifiers, captures and reports are kept outside Git.

## What was produced
- Case reports: 6 cases in 5 report sets (two cases were one event). 42 distinct alerts read down to original JSON. 60 files.
- Period reports: daily, weekly, monthly, half-year (in progress) and annual (in progress). 60 files.
- One case builder and one period builder produce all 120 files.

## What the original records changed
| Finding | Platform summary or verdict | Original record |
|---|---|---|
| Process chain | said IDs were missing | IDs present; hexadecimal and decimal values match across three steps |
| Second-stage address | not mentioned | recovered from a case-folded encoded command, partly ambiguous |
| Critical exploit alert | critical score | target operating system does not fit the flaw: false positive |
| Remote management after a scan | false positive | connection succeeded seconds after the scan: kept inconclusive |
| Two critical cases | separate | five of seven alerts shared: one event |
| Backdoor and discovery tool | true positive, link unverified | public attack simulator on the same host; both blocked |
| Large outbound transfer | false positive | 1.77 GB in five minutes, purpose unknown: kept inconclusive |
| Volume trend | not addressed | 242 of 256 cases created within the same three minutes of the day: scheduled replay |

## Checks performed
- 291 comparisons of report values with stored originals passed (36 for the first case, 255 for the next five).
- Period totals: monthly sums equal the console total (262); severity counts equal the source in every month.
- Three alerts re-read through a separate API: equal apart from one collapsed space in a display string.
- 28 builder tests pass. All 120 files were converted to PDF without error and representative pages of every set were viewed.

## Not done
- Independent analyst verdicts, reader evaluation and model comparison.
- Event-store matching beyond the alert record; owner or approval checks.
- Target of 10–20 applied cases (6 done) and the 50–100 held-out set.
- Official PowerPoint master and logo.
No accuracy, acceptance or release claim follows from this record.
