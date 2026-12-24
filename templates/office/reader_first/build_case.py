"""Build A/B/C x KO/EN x Word/PowerPoint (12 files) from one private content module.
usage: python build_case.py CONTENT.py OUTPUT_DIR [--ppt-template CORPORATE.pptx] [--logo LOGO.png]"""
import argparse, importlib.util, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import case_export, render_deck, render_word
from labels import LABELS

VERDICTS = {"TP", "BP", "FP", "INC"}
LIMITS = {"headline": (80, 150), "summary": (430, 900), "exec_summary": (330, 700)}  # longest text (KO, EN) that keeps the first page and slide readable

def _texts(o, path=""):
    if isinstance(o, dict):
        if set(o) == {"KO", "EN"}: yield path, o
        else:
            for k, v in o.items(): yield from _texts(v, f"{path}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o): yield from _texts(v, f"{path}[{i}]")

def check(c):
    """Fail before writing anything if a language is missing or alert numbering is inconsistent."""
    for path, t in _texts(c):
        if not all(isinstance(t[k], str) and t[k].strip() for k in ("KO", "EN")): raise ValueError("Missing translation at " + path)
    nums = [a[0] for a in c["alerts"]]
    if len(set(nums)) != len(nums): raise ValueError("Duplicate alert number")
    if [r[0] for r in c["ledger"]] != nums: raise ValueError("Every alert needs one original-record row, in order")
    if any(a[4] not in VERDICTS | {"NONE"} or a[5] not in VERDICTS for a in c["alerts"]): raise ValueError("Unknown verdict")
    if any(y + h > 38 or x + w > 100 for _, x, y, w, h, *_r in c["nodes"]): raise ValueError("Diagram box leaves the drawing area (x<=100, y<=38)")
    if any(len(a) != 5 for a in c["actions"]): raise ValueError("Each action needs time, owner, task, proof of completion and escalation condition")
    long = [f"{k}.{l} {len(c[k][l])}>{n}" for k, lim in LIMITS.items() for l, n in zip(("KO", "EN"), lim) if len(c[k][l]) > n]
    if long: raise ValueError("Too long for the first page: " + ", ".join(long))
    root = pathlib.Path(c["capture_dir"])
    for f in [x["cap"][0] for x in c["findings"] if "cap" in x] + [x[0] for x in c["cap_context"]]:
        if not (root / f).is_file(): raise ValueError("Capture not found: " + f)

def load(path):
    spec = importlib.util.spec_from_file_location("case_content", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return case_export.expand(m.C)

def build(c, out, template=None, logo=None):
    if logo and not pathlib.Path(logo).is_file(): raise ValueError("Logo not found: " + str(logo))
    c = {**c, "logo": logo, "labels": {**LABELS, **({"order": LABELS["order_console"]} if "export" in c else {}), **c.get("labels", {})}}; check(c)
    if "export" in c:
        _, bad = case_export.verify(c)
        if bad: raise ValueError("Report and originals disagree:\n  " + "\n  ".join(bad))
    if template: render_deck.Deck(c, "EN", template)  # stop on an unusable template before writing
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=False)
    for a in "ABC":
        for l in ("KO", "EN"):
            render_word.build(c, a, l, str(out / f"{c['file']}_{a}_{l}.docx")); render_deck.build(c, a, l, str(out / f"{c['file']}_{a}_{l}.pptx"), template)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("content"); p.add_argument("output"); p.add_argument("--ppt-template"); p.add_argument("--logo"); a = p.parse_args()
    build(load(a.content), a.output, a.ppt_template, a.logo)
