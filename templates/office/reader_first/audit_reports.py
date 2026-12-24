"""Mechanical audit of one finished 12-file report set. It checks form, not truth.
usage: python audit_reports.py REPORT_DIR [--content CONTENT.py] [--pdf PDF_DIR] [--json OUT.json]
REPORT_DIR holds NAME_{A,B,C}_{KO,EN}.{docx,pptx}. PDF_DIR holds docx/NAME.pdf and pptx/NAME.pdf made from them.
A clean result is not an analyst review, a reader test or a quality score."""
import argparse, hashlib, html, json, pathlib, re, subprocess, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from docx import Document
from pptx import Presentation
HANGUL = re.compile(r"[\uac00-\ud7a3]")
FACT = re.compile(r"\b(?:\d{1,3}(?:\.\d{1,3}){3}|CVE-\d{4}-\d+|\d{1,2}:\d{2}(?::\d{2})?|0x[0-9a-fA-F]+|[\w$-]+\.(?:exe|ps1|bat|zip|dll|txt|vbs|js|docm?))\b", re.I | re.A)
BROKEN = re.compile("\ufffd|\\bTODO\\b|\\bTBD\\b|\\{\\{|\\}\\}|lorem ipsum", re.I)
INTERNAL = re.compile(r"\u00a7\s?\d|\bK-0\d\d\b|\b(?:EV|CL|FD)-\d{2,}\b|\b[0-9a-f]{24,64}\b")

def docx_text(path):
    d = Document(path); cells = lambda t: [c.text for r in t.rows for c in r.cells]
    return "\n".join([p.text for p in d.paragraphs] + [x for t in d.tables for x in cells(t)] + [p.text for s in d.sections for p in s.footer.paragraphs])

def pptx_slides(path):
    out = []
    for s in Presentation(path).slides:
        t = []
        for sh in s.shapes:
            if sh.has_text_frame: t.append(sh.text_frame.text)
            if getattr(sh, "has_table", False) and sh.has_table: t += [c.text for r in sh.table.rows for c in r.cells]
            if getattr(sh, "has_chart", False) and sh.has_chart: t += [str(c) for c in sh.chart.plots[0].categories] + [x.name for x in sh.chart.plots[0].series]
        out.append("\n".join(t))
    return out

def images(path):
    with zipfile.ZipFile(path) as z: return {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if "/media/" in n}

def pages(pdf):
    """Word boxes for each page: [(width, height, [(x0, y0, x1, y1, text)])]."""
    raw = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    for pg in raw.split("<page ")[1:]:
        w, h = map(float, re.search(r'width="([\d.]+)" height="([\d.]+)"', pg).groups())
        yield w, h, [tuple(map(float, m[:4])) + (m[4],) for m in re.findall(r'xMin="(-?[\d.]+)" yMin="(-?[\d.]+)" xMax="(-?[\d.]+)" yMax="(-?[\d.]+)">([^<]*)<', pg)]

WORD = re.compile(r"[A-Za-z]{2,}")
def layout(pdf, source="", heads=()):
    """Text outside the page, text over text, nearly empty pages, headings left alone at a page end, and Latin words cut in two by a narrow column."""
    bad = []; n = 0; known = {x.lower() for x in WORD.findall(source)}; paths = " ".join(t.lower() for t in source.split() if len(t) > 24); word_file = pathlib.Path(pdf).parent.name == "docx"
    for n, (w, h, ws) in enumerate(pages(pdf), 1):
        body = [x for x in ws if x[3] < h * .92]
        if len(body) < (30 if word_file else 12): bad.append(f"p{n}: nearly empty ({len(body)} words)")
        if body and heads:
            low = max(x[3] for x in body); last = "".join(html.unescape(x[4]) for x in sorted((x for x in body if x[3] > low - 4), key=lambda x: x[0]))
            if last in heads: bad.append(f"p{n}: heading alone at the page end: {last[:40]}")
        if known: cut = sorted({y for x in body for y in WORD.findall(html.unescape(x[4])) if y.lower() not in known and y.lower() not in paths}); bad += [f"p{n}: cut word: {', '.join(cut[:6])}"] if cut else []
        out = [x[4] for x in ws if x[0] < -1 or x[1] < -1 or x[2] > w + 1 or x[3] > h + 1]
        if out: bad.append(f"p{n}: outside the page: {' '.join(out[:6])}")
        ws = sorted(ws, key=lambda x: x[1]); hit = []
        for i, a in enumerate(ws):
            for b in ws[i + 1:]:
                if b[1] >= a[3]: break
                iw, ih = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
                small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
                if iw > 0 and ih > 0 and small > 0 and iw * ih / small > .35: hit.append(a[4] + "|" + b[4])
        if hit: bad.append(f"p{n}: text over text: {', '.join(hit[:4])}")
    return n, bad

def audit(root, content=None, pdf=None):
    root = pathlib.Path(root); files = sorted(p for p in root.iterdir() if re.search(r"_[ABC]_(KO|EN)\.(docx|pptx)$", p.name)); res = []; add = lambda f, k, ok, note="": res.append(dict(file=f, check=k, ok=bool(ok), note=note))
    names = {p.name.rsplit("_", 2)[0] for p in files}; text = {}; first = {}
    add("set", "12 files, one report", len(files) == 12 and len(names) == 1, f"{len(files)} files")
    for p in files:
        aud, lang = p.stem.rsplit("_", 2)[1:]; key = (aud, lang, p.suffix[1:])
        try:
            if zipfile.ZipFile(p).testzip(): raise ValueError("damaged archive")
            sl = pptx_slides(p) if p.suffix == ".pptx" else [docx_text(p)]
        except Exception as e: add(p.name, "opens", False, repr(e)); continue
        text[key] = "\n".join(sl); first[key] = sl[0]; add(p.name, "opens", True)
        t = text[key]; m = BROKEN.findall(t); add(p.name, "no broken or placeholder text", not m, ", ".join(sorted(set(m)))[:80])
        han = len(HANGUL.findall(t)); add(p.name, "language", han > 200 if lang == "KO" else han == 0, f"{han} Hangul letters")
        if aud != "C": m = INTERNAL.findall(t); add(p.name, "no internal codes for readers A and B", not m, ", ".join(sorted(set(m)))[:80])
    for aud in "ABC":
        for ext in ("docx", "pptx"):
            k, e = text.get((aud, "KO", ext)), text.get((aud, "EN", ext))
            if k and e:
                a, b = ({x.lower() for x in FACT.findall(t)} for t in (k, e)); add(f"{aud} {ext}", "same addresses, times and file names in KO and EN", a == b, ", ".join(sorted(a ^ b))[:160])
    if content:
        import build_case
        c = build_case.load(content); tr = lambda x, l: x if isinstance(x, str) else x[l]
        for (aud, lang, ext), t in text.items():
            f = f"{aud}_{lang}.{ext}"; flat = re.sub(r"\s+", " ", t); has = lambda x: re.sub(r"\s+", " ", tr(x, lang)) in flat; op = re.sub(r"\s+", " ", first[(aud, lang, ext)])
            add(f, "headline and status strip on the opening", tr(c["headline"], lang) in op and all(tr(v, lang) in op for s in c["strip"] for v in s[:2]))
            add(f, "data source named in the footer", tr(c["footer"], lang) in t)
            if aud == "A": add(f, "decisions present", all(has(x[0]) and has(x[1]) for x in c["decisions"]))
            else: add(f, "every action has time, owner, task, proof and escalation", all(has(x) for a in c["actions"] for x in a))
            if "groups" in c and aud != "A": add(f, "every alert group has a verdict and reason", all(has(g["name"]) and has(g["why"]) for g in c["groups"]))
            if "alerts" in c and aud == "C" and not ("groups" in c and ext == "pptx"): miss = [a[0] for a in c["alerts"] if not (a[1] in t and has(a[2]))]; add(f, "every alert listed", not miss, str(miss) if miss else f"{len(c['alerts'])} alerts")
            if "alerts" in c and aud == "C" and not ("groups" in c and ext == "pptx"): miss = [a[0] for a in c["alerts"] if not has(a[6])]; add(f, "every alert has a reason", not miss, str(miss) if miss else "")
            if "unmeasured" in c: add(f, "missing measures stated", all(has(x[0]) for x in c["unmeasured"][:3]))
            if "coverage" in c and aud != "A": add(f, "source and scope stated", all(has(x[0]) for x in c["coverage"]))
        if "capture_dir" in c:
            sha = lambda x: hashlib.sha256((pathlib.Path(c["capture_dir"]) / x).read_bytes()).hexdigest(); find = {sha(y["cap"][0]) for y in c["findings"] if "cap" in y}; more = {sha(y[0]) for y in c["cap_context"]}
            for p in files:
                if (*p.stem.rsplit("_", 2)[1:], p.suffix[1:]) in text and p.stem.rsplit("_", 2)[1] == "C": want = find | more if p.suffix == ".docx" else find; add(p.name, "captures are the original bytes", want <= images(p), f"{len(want)} captures")  # context captures are Word only
    total = 0
    if pdf:
        for p in files:
            q = pathlib.Path(pdf) / p.suffix[1:] / (p.stem + ".pdf")
            if not q.is_file(): add(p.name, "rendered", False, "no PDF"); continue
            n, bad = layout(q, text.get((*p.stem.rsplit("_", 2)[1:], p.suffix[1:]), ""), {re.sub(r"\s", "", x.text) for x in Document(p).paragraphs if x.style.name.startswith("Heading")} if p.suffix == ".docx" else ()); total += n; add(p.name, "layout on every page", not bad, "; ".join(bad)[:300] or f"{n} pages")
    return dict(report=sorted(names), files=len(files), pages=total, passed=sum(r["ok"] for r in res), failed=[r for r in res if not r["ok"]], checks=res, not_measured=["truth of the findings", "analyst agreement", "reader understanding", "quality score"])

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("root"); p.add_argument("--content"); p.add_argument("--pdf"); p.add_argument("--json"); a = p.parse_args()
    r = audit(a.root, a.content, a.pdf); print(f"{'/'.join(r['report'])}: {r['files']} files, {r['pages']} pages, {r['passed']} checks passed, {len(r['failed'])} failed")
    for f in r["failed"]: print("  FAIL", f["file"], "|", f["check"], "|", f["note"])
    if a.json: pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(bool(r["failed"]))
