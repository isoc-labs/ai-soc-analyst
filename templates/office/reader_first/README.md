# Reader-first reports
One bilingual content file produces 12 outputs: A executive, B manager (default), C analyst x KO/EN x Word/PowerPoint. Six cadences (case, daily, weekly, monthly, half, annual) x 12 = the 72-report catalog. There is one case builder and one period builder; do not add a generator per report.

    python build_case.py PRIVATE_CONTENT.py NEW_OUTPUT_DIR [--ppt-template CORPORATE.pptx]
    python build_period.py PRIVATE_CONTENT.py NEW_OUTPUT_DIR [--ppt-template CORPORATE.pptx]
    python -m unittest -v test_build_case test_build_period

Start from `synthetic_case.py` or `synthetic_period.py`. Keep real content files, captures and outputs outside Git. Shared wording is in `labels.py`; a content file may override single entries.

Case page 1 answers: what happened, is it a real compromise, what is affected, how urgent, who does what by when. Period page 1 answers: what changed, what matters most, what to do next, and what cannot be measured yet.

The build stops before writing any file when:
- a translation, capture or original-record row is missing, or the diagram leaves the drawing area;
- a period report has no number checks, or one of its `checks` (name, computed, source) differs;
- a period report does not state which measures are unavailable, or a table or chart is uneven.

Platform verdict may be `NONE`; the analyst verdict must be TP, BP, FP or INC. Captures keep their original bytes; `cap` crop values only change what is displayed. Deck charts are native and editable. Long tables continue on the next slide.

Not yet done: official Stellar Cyber PowerPoint master and logo (`--ppt-template` needs a "Title Only" layout and is untested with the corporate file) and independent review. Dependencies: python-docx, python-pptx, matplotlib, a Korean font.
