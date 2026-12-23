# Reader-first case report
One bilingual content file per case produces the 12 case outputs (A executive, B manager, C analyst x KO/EN x Word/PowerPoint).

    python build_case.py PRIVATE_CONTENT.py NEW_OUTPUT_DIR [--ppt-template CORPORATE.pptx]
    python -m unittest -v test_build_case

Copy `synthetic_case.py` as the starting point. Keep real content files, captures and outputs outside Git.

- Page 1 answers: what happened, is it a real compromise, what is affected, how urgent, who does what by when.
- Main text uses plain names. Record IDs, original times and conflicting records go to the C register.
- Captures are embedded with their original bytes; `cap` crop values only change what is displayed.
- The build stops before writing files if a translation, capture or original-record row is missing.

Not yet done: official Stellar Cyber PowerPoint master and logo (`--ppt-template` needs a "Title Only" layout and is untested with the corporate file), periodic reports, independent review. Dependencies: python-docx, python-pptx, matplotlib, a Korean font.
