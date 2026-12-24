# Reader-first quality record §172
Scope: the same eighteen reports as §167 (13 case reports covering 15 cases and 277 alerts, 5 period reports). This record covers the search for the originals that were still missing, the check of every statement about time, order and machine, and the check of the count of continued cases. Tenant evidence, captures and reports stay outside Git. Where the numbers differ, this record replaces §167.

## 1. Originals
| Class | §167 | §172 | Meaning |
|---|---:|---:|---|
| Matched by field | 203 | **247** | the record was found and its fields agree with the alert |
| Matched by unique ID only | 36 | 0 | all 36 were compared on every shared vendor field (15 to 23 each), no difference |
| Connection only | - | 11 | the detection record itself is missing, but the same connection (address, port, time) is in the traffic store |
| Not found | 38 | 19 | searched by document ID, unique ID, address and port, record number and vendor class; these rest on the fields attached to the alert |
| Total | 277 | 277 | 252 different original events; replayed copies are not counted as separate events |

Why eight more were found by field: alerts the platform computes have an ID of their own, so a search by the alert's ID finds nothing. They were found by address, port, DNS transaction ID and record type.

What the originals changed:
- **A conclusion.** One report said that a file "moved to or from" a domain share and that the direction was unknown. The traffic record shows it being written successfully, from the PC to the domain server, at the level that holds the server's Windows folders. Writing there needs administrator rights. The report now says so, and no longer says that every PC reads that location.
- **A number.** "362,935 connection requests" is reproduced exactly from 24 single records, but it adds up three sensors that saw the same traffic. One sensor counted 111,000 to 127,000.
- **A verdict.** "Too many handshake failures" to one server was Inconclusive because only a platform count existed. The store holds the two failures and 1,631 connections to that server, port after port. It is now a true positive. The same alert for another server stays Inconclusive: two failures and nothing else.
- **A sign of a test.** Seven malicious files came from a folder whose name says that it holds samples.

## 2. Verdicts
| | TP | FP | Inconclusive | BP | Agrees with the platform |
|---|---:|---:|---:|---:|---:|
| §167 | 183 | 58 | 26 | 10 | 156 of 243 |
| §172 | 184 | 58 | 25 | 10 | 155 of 243 |

These are the author's verdicts. No independent analyst has reviewed them.

## 3. Time, order and machine
All 113 sentences in the 13 case reports that claim order, delay, cause or the same machine were listed and compared with the original time and machine of the alerts they name. For each alert the original time was subtracted from the screen time; only alerts with the same difference keep their real spacing.

| Result | Cases |
|---|---|
| Difference constant, statements hold | 986, 987, 988, 993 |
| Difference varies, report already used original times or claims no order | 990, 992, 994-995, 996, 997, 998, 999 |
| Corrected | 985: times were those of the detections, not of the actions (15 minutes became 17, "within 20 seconds" and "within four minutes" became 80 seconds). 989: "two minutes later" became one |

One more pair was found in case 998: two alerts are one original shown with two different source addresses, so the device that scanned is not known. The report says so.

## 4. Continued cases in the period reports
The rule counts a case as continued when a case with 1,000 alerts and the same type and target last changed within 26 hours before. Tested against 262 cases:
- 22 of 40 full cases are followed. The gap is always 0 or 24 hours, the replay cycle, and no earlier case changed again afterwards. The same targets fill up at a fixed pace (every 12, 39 or 42 days). The rule holds.
- **Control:** 140 of 222 cases that were not full are followed in the same way. Repetition from one day to the next is normal here, so the 22 are a minimum and say nothing about the rest. `case_list.py` now also counts every new case that repeats a type and target of the day before: 162 of 256 in the half-year, 28 of 35 in November, 3 of 7 in the week. The reports give this beside the number of new cases.

## 5. Reports
All 216 files were rebuilt and rendered (1,347 pages); the audit has no open failure. Reading the pages found one fault that the audit had missed: a long table cell on a slide running into the next row. The overlap limit is now 20% instead of 35%, which finds exactly that fault and nothing else, and the generator estimates long cells more carefully.

## 6. Not done
- Independent analyst verdicts, reader tests with the three roles, model comparison: NOT_RUN. The author's own assessment is below 85 and is not a score. **No pass is claimed.**
- The four held-out cases stay unopened. Results with and without the PLC case: NOT_RUN for both.
- Official PowerPoint master and logo: not found. The neutral design is not a replacement for the brand.
- New-session runs of the package built from this change are recorded in the pull request, because a record inside the package would change the package.
