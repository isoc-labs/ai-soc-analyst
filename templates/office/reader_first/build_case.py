"""Build A/B/C x KO/EN x Word/PowerPoint (12 files) from one private content module.
usage: python build_case.py CONTENT.py OUTPUT_DIR [--ppt-template CORPORATE.pptx] [--logo LOGO.png] [--replace]"""
import argparse, importlib.util, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import case_export, render_deck, render_word
from labels import LABELS, tidy, finding_table_widths

VERDICTS = {"TP", "BP", "FP", "INC"}
LIMITS = {"headline": (80, 150), "summary": (300, 520), "exec_summary": (260, 450)}  # longest text (KO, EN) that keeps the first page and slide readable

def _texts(o, path=""):
    if isinstance(o, dict):
        if set(o) == {"KO", "EN"}: yield path, o
        else:
            for k, v in o.items(): yield from _texts(v, f"{path}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o): yield from _texts(v, f"{path}[{i}]")

COUNT_WORDS = {"TP": "정탐", "FP": "오탐", "INC": "보류", "BP": "정상"}
def stale_counts(c):
    """Verdict totals written in the Korean headline boxes, table title and first sentence of the verdict note, compared with the alerts."""
    have = {k: sum(a[5] == k for a in c["alerts"]) for k in COUNT_WORDS}; out = []
    places = {"strip": " ".join(s[2]["KO"] for s in c["strip"] if isinstance(s[2], dict)), "alert_title": c.get("alert_title", {}).get("KO", ""), "verdict_note": c.get("verdict_note", {}).get("KO", "").split("니다.")[0]}
    for where, t in places.items():
        for k, w in COUNT_WORDS.items():
            for n in re.findall(rf"{w}(?: 행위)? (\d+)", t) + re.findall(rf"(\d+)건은 (?:판단을 )?{w}", t):
                if int(n) != have[k]: out.append(f"{where}: {w} {n}, alerts say {have[k]}")
    return out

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
    if wrong := stale_counts(c): raise ValueError("Verdict counts in the text do not match the alerts: " + "; ".join(wrong))
    if both := [str(x["title"]) for x in c["findings"] if "cap" in x and "table" in x]: raise ValueError("A finding takes one table or one capture; the slide would drop the table: " + "; ".join(both))
    for f in c["findings"]:
        if "table" in f: finding_table_widths(f, [1.3,1.6,7,5])
    root = pathlib.Path(c["capture_dir"])
    for f in [x["cap"][0] for x in c["findings"] if "cap" in x] + [x[0] for x in c["cap_context"]]:
        if not (root / f).is_file(): raise ValueError("Capture not found: " + f)
    for f, crop in [x["cap"][:2] for x in c["findings"] if "cap" in x] + [x[:2] for x in c["cap_context"]]:
        if crop and (min(crop) < 0 or crop[0] + crop[2] > .9 or crop[1] + crop[3] > .9): raise ValueError(f"Capture {f}: crop is the share cut from each side (left, top, right, bottom); {tuple(crop)} leaves nothing")

def load(path):
    spec = importlib.util.spec_from_file_location("case_content", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return case_export.expand(tidy(m.C))

def write(out, make, replace=False):
    """Write into a new folder; a failed run leaves nothing half done. `replace` swaps out an earlier result of this builder only."""
    out = pathlib.Path(out); part = out.with_name(out.name + ".part")
    if out.exists() and any(out.iterdir()) and not replace: raise FileExistsError(f"{out} exists; use --replace to build it again")
    if out.exists() and any(p.name != "pdf" and not re.search(r"_[ABC]_(KO|EN)\.(docx|pptx)$", p.name) for p in out.iterdir()): raise FileExistsError(f"{out} holds other files; choose another folder")
    shutil.rmtree(part, ignore_errors=True); part.mkdir(parents=True)
    try: make(part)
    except BaseException: shutil.rmtree(part, ignore_errors=True); raise
    if out.exists(): shutil.rmtree(out)
    part.rename(out)

def build(c, out, template=None, logo=None, replace=False):
    if logo and not pathlib.Path(logo).is_file(): raise ValueError("Logo not found: " + str(logo))
    c = {**c, "logo": logo, "labels": {**LABELS, **({"order": LABELS["order_console"]} if "export" in c else {}), **c.get("labels", {})}}; check(c)
    if "export" in c:
        _, bad = case_export.verify(c)
        if bad: raise ValueError("Report and originals disagree:\n  " + "\n  ".join(bad))
    if template: render_deck.Deck(c, "EN", template)  # stop on an unusable template before writing
    render_word.brand(*(render_deck.theme(render_deck.Presentation(template)) if template and logo else ()))
    def make(out):
      for a in "ABC":
        for l in ("KO", "EN"):
            render_word.build(c, a, l, str(out / f"{c['file']}_{a}_{l}.docx")); render_deck.build(c, a, l, str(out / f"{c['file']}_{a}_{l}.pptx"), template)
    write(out, make, replace)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("content"); p.add_argument("output"); p.add_argument("--ppt-template"); p.add_argument("--logo"); p.add_argument("--replace", action="store_true"); a = p.parse_args()
    build(load(a.content), a.output, a.ppt_template, a.logo, a.replace)
