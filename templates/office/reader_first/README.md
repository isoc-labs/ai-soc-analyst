# Reader-first reports
One bilingual content file produces 12 outputs: A executive, B manager (default), C analyst x KO/EN x Word/PowerPoint. Six cadences (case, daily, weekly, monthly, half, annual) x 12 = the 72-report catalog. There is one case builder and one period builder; do not add a generator per report.

    python build_case.py PRIVATE_CONTENT.py NEW_OUTPUT_DIR [--ppt-template CORPORATE.pptx] [--logo LOGO.png]
    python build_period.py PRIVATE_CONTENT.py NEW_OUTPUT_DIR [--ppt-template CORPORATE.pptx] [--logo LOGO.png]
    python case_export.py list|shared|verify ...
    python audit_reports.py OUTPUT_DIR --content PRIVATE_CONTENT.py --pdf PDF_DIR
    python -m unittest -v test_build_case test_build_period test_audit_reports test_case_export test_case_list

Start from `synthetic_export_case.py` (alerts read from the console's "All Columns" case export) or `synthetic_period.py`. `case_list.py` turns the console's case-list exports into the numbers a period report needs. `CONTENT_FIELDS.md` explains every field. Keep real content files, captures and outputs outside Git. Shared wording is in `labels.py`; a content file may override single entries.

Case page 1 answers: what happened, is it a real compromise, what is affected, how urgent, who does what by when. Period page 1 answers: what changed, what matters most, what to do next, and what cannot be measured yet.

The build stops before writing any file when:
- a translation, capture or original-record row is missing, or the diagram leaves the drawing area;
- a case built from an export has an alert in no group or in two, a `checks` value the original does not hold, or an address, file name, time or large number that is in no original;
- an alert shows a failed logon and `outcomes` holds no search for what came after it, or the text says "all failed" although a success was found;
- a true positive began in a window or script and `siblings` holds no search for what else that window started, or an action found there is not in the text;
- a true positive names an attacker's address, or a logon succeeded after failures, and `spread` holds no search for the other machines and the next steps;
- the text tells a sequence that `chains` does not list, or whose order, spacing or shared host the originals do not bear out;
- an action lacks owner, time, task, proof or escalation condition, or a first-page text is too long;
- two compared periods are not like for like and `compare.note` does not say so;
- a period report has no number checks, or one of its `checks` (name, computed, source) differs;
- a period report does not state which measures are unavailable, or a table or chart is uneven.

Platform verdict may be `NONE`; the analyst verdict must be TP, BP, FP or INC. Captures keep their original bytes; `cap` crop values only change what is displayed. Deck charts are native and editable. Long tables continue on the next slide.

A supplied master must be 13.333 x 7.5 inches with a layout named "Title Only", "SC Title Only", "SC Blank" or "Blank"; its sample slides are dropped and the master itself is not changed. Passwords, hashes used as passwords and card-length numbers are masked when original commands are quoted. `audit_reports.py` checks a finished set and its rendered pages, including text that runs out of a box, a diagram label wider than its gap, text over the footer and nearly empty pages; it does not judge whether the findings are true. Render one set at a time: two LibreOffice conversions at once can lose files.

With a Stellar Cyber master (layouts "SC Title Only" and "4_Title Dark") the deck opens with its dark title slide and takes its colours, title position, logo and page number; Word takes the logo and the same colours. The master and logo stay private and are never stored here; tests use a made-up master.

Not yet done: independent review. Dependencies: python-docx, python-pptx, matplotlib, a Korean font; the audit also needs `pdftotext`.
