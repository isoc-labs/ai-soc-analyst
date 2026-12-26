"""Build A/B/C x KO/EN x Word/PowerPoint (12 files) for one daily, weekly, monthly, half-year or yearly report.
usage: python build_period.py CONTENT.py OUTPUT_DIR [--ppt-template CORPORATE.pptx] [--logo LOGO.png] [--replace]
One builder serves every period. The content file decides the message, sections and numbers."""
import argparse, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor as R
from pptx.enum.chart import XL_CHART_TYPE as XL, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement as X
from pptx.util import Inches as I, Pt
import build_case, case_export, case_list, flow, labels, render_deck, render_word
from labels import LABELS, PERIOD_LABELS
SEV = {"C": "#B3261E", "H": "#D07A00", "M": "#4F7FC4", "L": "#C3CAD4", "ONE": "#1F5FBF"}  # Low is context grey
PERIODS = ("daily", "weekly", "monthly", "half", "annual")
ROWS = 9  # most table rows per slide; longer tables are split evenly

def check(c):
    """Stop before writing anything when text, numbers or tables do not hold together."""
    if c.get("period") not in PERIODS: raise ValueError("Unknown period")
    for path, t in build_case._texts(c):
        if not all(isinstance(t[k], str) and t[k].strip() for k in ("KO", "EN")): raise ValueError("Missing translation at " + path)
    if not c.get("checks"): raise ValueError("A period report needs number checks against its source")
    for name, a, b in c["checks"]:
        if a != b: raise ValueError(f"Number check failed: {name}: {a} != {b}")
    if not c.get("unmeasured"): raise ValueError("State which measures are not available")
    if len({len(a) for a in c["actions"]}) != 1 or len(c["actions"][0]) != 5: raise ValueError("Each action needs time, owner, task, proof of completion and escalation condition")
    long = [f"{k}.{l} {len(c[k][l])}>{n}" for k, lim in build_case.LIMITS.items() for l, n in zip(("KO", "EN"), lim) if len(c[k][l]) > n]
    if long: raise ValueError("Too long for the first page: " + ", ".join(long))
    if "export" in c:
        bad = verify(c)[1]
        if bad: raise ValueError("Report and case list disagree:\n  " + "\n  ".join(bad))
    if "compare" in c:
        gaps = compare_gaps(**{k: c["compare"][k] for k in ("previous", "current", "records")})
        if gaps and "note" not in c["compare"]: raise ValueError("The two periods are not like for like; explain it in compare.note: " + "; ".join(gaps))
    for s in c["sections"]:
        if set(s["aud"]) - set("ABC"): raise ValueError("Unknown audience")
        if s.get("only", "docx") not in ("docx", "pptx"): raise ValueError("Section `only` must be docx or pptx")
        if "table" in s and len({len(r) for r in s["table"]} | {len(s["tw"])}) != 1: raise ValueError("Uneven table: " + s["title"]["EN"])
        if "chart" in s and any(len(v) != len(s["chart"]["cats"]) for _, _, v in s["chart"]["series"]): raise ValueError("Chart length mismatch: " + s["title"]["EN"])

def verify(c):
    """Case numbers, addresses, file names, times and large numbers in the text must be in the case lists or explained in `derived`. Small counts belong in `checks`."""
    rows = [x["raw"] for x in case_list.load(c["export"])]; return case_export.grounded(c, "\n".join(str(v).replace(",", "") if k in ("Case ID", "Size") else str(v) for r in rows for k, v in r.items()).lower())

def compare_gaps(previous, current, records):
    """Why two periods [start, end) may not be compared: different length, or records that start or stop inside one of them."""
    out = []; first, last = min(records), max(records); days = lambda p: (p[1] - p[0]).total_seconds() / 86400
    if max(days(previous), days(current)) / min(days(previous), days(current)) > 1.12: out.append(f"lengths differ: {days(previous):.0f} and {days(current):.0f} days")
    for name, (a, b) in (("previous", previous), ("current", current)):
        if not any(a <= r < b for r in records): out.append(name + " period has no records")
        elif first > a and (first - a).days >= 1: out.append(f"{name} period starts before the first record ({first:%Y-%m-%d})")
        inside = [max(a, first)] + sorted(r for r in records if a <= r < b) + [min(b, max(last, a))]; quiet = max((y - x).total_seconds() / 86400 for x, y in zip(inside, inside[1:]))
        if len(inside) > 2 and quiet > max(4, .4 * days((a, b))): out.append(f"{name} period has {quiet:.0f} days in a row without a record")
        if (b - last).days >= 2: out.append(f"{name} period ends after the last record ({last:%Y-%m-%d})")
    return out

def chart_png(ch, lang, path):
    flow.use_font(lang); t = lambda x: x if isinstance(x, str) else x[lang]
    n = len(ch["cats"]); flat = ch["kind"] == "bar"
    fig, ax = plt.subplots(figsize=(7.6, .55 + .36 * n if flat else 2.9), dpi=220); cats = [t(x) for x in ch["cats"]]
    if flat:
        v = ch["series"][0][2]; ax.barh(range(n), v, height=.58, color=SEV[ch["series"][0][1]]); ax.set_yticks(range(n), cats); ax.invert_yaxis(); ax.set_xticks([]); ax.set_xlim(0, max(v) * 1.12)
        for i, x in enumerate(v): ax.text(x + max(v) * .012, i, f"{x:,}", va="center", fontsize=9, color="#222B36", weight="bold")
    else:
        base = [0] * n
        for name, k, v in ch["series"]: ax.bar(range(n), v, bottom=base, width=.56, color=SEV[k], label=t(name), edgecolor="white", linewidth=1.2); base = [a + b for a, b in zip(base, v)]
        first = ch["series"][0][2]; top = max(base) or 1
        for i in range(n):
            ax.text(i, base[i] + top * .02, str(base[i]), ha="center", va="bottom", fontsize=9.5, color="#222B36", weight="bold")
            if first[i] / top > .09: ax.text(i, first[i] / 2, str(first[i]), ha="center", va="center", fontsize=8.5, color="white", weight="bold")
        ax.set_xticks(range(n), cats); ax.set_yticks([]); ax.set_ylim(0, top * 1.14); ax.legend(loc="upper center", bbox_to_anchor=(.5, -.12), ncol=4, frameon=False, fontsize=8.5, handlelength=1, handleheight=1)
    ax.tick_params(length=0, labelsize=9, colors="#3A4656")
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_visible(not flat); ax.spines["bottom"].set_color("#C9D0DA"); fig.tight_layout(pad=.4); fig.savefig(path); plt.close(fig)

def chart_native(s, sl, ch, x, y, w, h):
    d = CategoryChartData(); flat = ch["kind"] == "bar"; tot = [sum(v[i] for _, _, v in ch["series"]) for i in range(len(ch["cats"]))]
    d.categories = [s.t(c) if flat else f"{s.t(c)}\n({tot[i]})" for i, c in enumerate(ch["cats"])]
    for name, _, v in ch["series"]: d.add_series(s.t(name), v)
    c = sl.shapes.add_chart(XL.BAR_CLUSTERED if flat else XL.COLUMN_STACKED, I(s.x(x)), I(y), I(s.w(w)), I(h), d).chart; c.font.size = Pt(12); c.font.name = s.f; c.font.color.rgb = R.from_string("3A4656")
    c.has_title = False; c.has_legend = not flat; c.value_axis.visible = False; c.value_axis.has_major_gridlines = False; c.category_axis.format.line.color.rgb = R.from_string("C9D0DA"); c.category_axis.has_major_gridlines = False
    if flat: c.category_axis.reverse_order = True
    else: c.legend.position = XL_LEGEND_POSITION.BOTTOM; c.legend.include_in_layout = False
    p = c.plots[0]; p.gap_width = 60
    if not flat: p.overlap = 100
    for (name, k, v), sr in zip(ch["series"], p.series):
        sr.format.fill.solid(); sr.format.fill.fore_color.rgb = R.from_string(SEV[k][1:])
        if not flat: sr.format.line.color.rgb = R(255, 255, 255)
        dl = sr.data_labels; dl.show_value = True; low = 1 if flat else max(1, -(-max(tot) * 6 // 100)); dl.number_format = f'[>={low}]#,##0;""'  # a thin segment has no room for its number; dl.number_format_is_linked = False; dl.font.size = Pt(12 if flat else 11); dl.font.bold = True
        dl.font.color.rgb = R.from_string("222B36" if flat or k == "L" else "FFFFFF")
        if flat: dl.position = XL_LABEL_POSITION.OUTSIDE_END
    return c

def act_rows(s): return [("",) + tuple(s.lab(k) for k in ("when", "who", "what", "done", "esc"))] + [(str(i),) + tuple(a) for i, a in enumerate(s.C["actions"], 1)]
def scope_rows(s): return list(s.C["coverage"]) + ([(s.C["labels"]["compare"], s.C["compare"]["note"])] if "note" in s.C.get("compare", {}) else [])
def un_rows(s): return [tuple(s.lab(k) for k in ("metric", "why_not", "needed"))] + s.C["unmeasured"]

def word(C, aud, lang, out):
    s = render_word.Doc(C, lang); s.head_()
    def section(x, new=False):
        s.d.add_heading(x["title"][lang], 1).paragraph_format.page_break_before = new  # a long table starts here and repeats its header; pushing it to a new page left half a page empty
        s.p(x["text"], keep="chart" in x or "table" in x)
        if "chart" in x:
            with tempfile.TemporaryDirectory() as t: f = os.path.join(t, "c.png"); chart_png(x["chart"], lang, f); s.figure(f, x["chart"]["note"], width=15.5)
        if "table" in x: s.table(x["tw"], x["table"], size=9.5 if len(x["tw"]) < 6 else 9, boldcol=x.get("boldcol"))
        if "limit" in x: s.lead(s.lab("limit"), x["limit"])
    if aud == "A":
        s.p(C["exec_summary"]); s.h("dec"); s.table([5.2, 11.8], C["decisions"], head=False, boldcol=0, size=10)
        for x in [x for x in C["sections"] if x.get("only", "docx") == "docx"]:
            if "A" in x["aud"]: section(x)
        s.h("risk"); s.bullets(C["risk"]); s.h("unmeasured"); s.table([4.2, 6.4, 6.4], un_rows(s)[:4], size=9.5, boldcol=0)
    else:
        s.p(C["summary"]); s.table([3.9, 13.1], C["qa"], head=False, boldcol=0, size=10)
        s.d.add_heading(C["act_heading"][lang], 1); s.p(C["labels"]["actnote"], keep=True); s.table([.8, 2.0, 2.5, 4.9, 3.5, 3.5], act_rows(s), size=9, boldcol=1); s.lead(s.lab("next"), C["next_update"])
        for i, x in enumerate(x for x in C["sections"] if aud in x["aud"] and x.get("only", "docx") == "docx"): section(x, i == 0)  # page 1 stays a one-page brief
        s.h("unmeasured"); s.table([4.2, 6.4, 6.4], un_rows(s), size=9, boldcol=0)
        s.h("scope"); s.table([4.2, 12.8], scope_rows(s), head=False, boldcol=0, size=9)
    if aud == "A": s.lead(s.lab("next"), C["next_update"])
    s.d.save(out)

def deck(C, aud, lang, out, template=None):
    s = render_deck.Deck(C, lang, template)
    def section(x):
        many = -(-(len(x["table"]) - 1) // ROWS) if "table" in x and "chart" not in x else 1
        sl = s.slide(x["title"] if many < 2 else {k: f"{v} (1/{many})" for k, v in x["title"].items()}); body = [(x["text"], 15)] + ([[(s.lab("limit") + "  ", 13, render_deck.AMB, True), (x["limit"], 13)]] if "limit" in x else [])
        if "chart" in x:
            s.text(sl, .6, 1.5, 4.3, 4.9, body, gap=12); chart_native(s, sl, x["chart"], 5.2, 1.5, 7.53, 4.7); s.text(sl, 5.2, 6.25, 7.53, .6, [(x["chart"]["note"], 11, render_deck.MUTE)])
        elif "table" in x:
            head, rest = x["table"][:1], x["table"][1:]; k = -(-len(rest) // ROWS); per = -(-len(rest) // k); parts = [rest[i:i + per] for i in range(0, len(rest), per)]
            used = 1.45 + render_deck.height([(s.t(x["text"]), 15)] + ([(s.lab("limit") + "  " + s.t(x["limit"]), 13)] if "limit" in x else []), 12.13, 5) + .12
            for n, part in enumerate(parts):
                if n: sl = s.slide({k: f"{v} ({n + 1}/{len(parts)})" for k, v in x["title"].items()}); y = 1.45
                else: s.text(sl, .6, 1.45, 12.13, used - 1.57, body, gap=5); y = max(used, 2.4)
                tall = max(map(len, parts)) <= 6; s.table(sl, .6, y, [w * 12.13 / sum(x["tw"]) for w in x["tw"]], head + part, sz=13 if tall else 11, rowh=min(.62, (6.65 - y) / (len(part) + 1)) if tall else .34, boldcol=x.get("boldcol"))
        else: s.text(sl, .6, 1.7, 12.13, 4, [(x["text"], 20)] + ([[(s.lab("limit") + "  ", 17, render_deck.AMB, True), (x["limit"], 17)]] if "limit" in x else []), gap=16)
    sl = s.s_open("exec_summary" if aud == "A" else "summary")
    if aud == "A":
        s.text(sl, .6, 4.55, 12.13, .35, [(s.lab("risk"), 16, render_deck.NAVY, True)]); s.text(sl, .6, 4.95, 12.13, 1.9, s.bul(C["risk"], 15), gap=6)
        for x in [x for x in C["sections"] if x.get("only", "pptx") == "pptx"]:
            if "A" in x["aud"]: section(x)
        sl = s.slide(C["dec_title"]); s.table(sl, .6, 1.6, [4.3, 7.83], C["decisions"], sz=16, rowh=1.15, head=False, boldcol=0); s.text(sl, .6, 5.6, 12.13, 1.2, [(s.lab("next"), 16, render_deck.NAVY, True), (C["next_update"], 14)])
        s.text(sl, .6, 6.62, 12.13, .35, [({l: s.C["labels"]["unmeasured"][l] + ": " + ", ".join(r[0][l] for r in C["unmeasured"]) for l in ("KO", "EN")}, 12, render_deck.MUTE)])  # the executive deck names what is not measured
    else:
        s.table(sl, .6, 4.4, [2.6, 9.53], C["qa"], sz=13, rowh=.58, head=False, boldcol=0)
        sl = s.slide(C["act_heading"]); n = len(C["actions"]); s.table(sl, .6, 1.5, [.35, 1.2, 1.6, 3.9, 2.6, 2.48], act_rows(s), sz=12, rowh=4.6 / n, boldcol=1); s.text(sl, .6, 6.62, 12.13, .35, [(C["labels"]["actnote"], 12, render_deck.MUTE)])
        for x in [x for x in C["sections"] if x.get("only", "pptx") == "pptx"]:
            if aud in x["aud"]: section(x)
        sl = s.slide(C["un_title"]); s.table(sl, .6, 1.5, [3.0, 4.6, 4.53], un_rows(s), sz=13, rowh=.72, boldcol=0)
        rows = [[s.t(v) for v in r] for r in scope_rows(s)]; ws = [s.w(3.6), s.w(8.53)]
        z, rowh = next(((z, h) for z in (13, 12, 11) for h in (.72, .5, .38) if 1.7 + render_deck.table_height(rows, ws, z, h, False) < 6.1), (11, .34))
        sl = s.slide(C["scope_title"]); s.table(sl, .6, 1.5, [3.6, 8.53], scope_rows(s), sz=z, rowh=rowh, head=False, boldcol=0); s.text(sl, .6, max(5.6, 1.7 + render_deck.table_height(rows, ws, z, rowh, False)), 12.13, .9, [(s.lab("next"), 15, render_deck.NAVY, True), (C["next_update"], 13)])
    labels.properties(s.p, C["headline"][lang]); s.p.save(out)

def build(c, out, template=None, logo=None, replace=False):
    if logo and not pathlib.Path(logo).is_file(): raise ValueError("Logo not found: " + str(logo))
    c = {**c, "logo": logo, "labels": {**LABELS, **PERIOD_LABELS, **c.get("labels", {})}}; check(c)
    if template: render_deck.Deck(c, "EN", template)  # stop on an unusable template before writing
    render_word.brand(*(render_deck.theme(render_deck.Presentation(template)) if template and logo else ()))
    def make(out):
        for a in "ABC":
            for l in ("KO", "EN"): word(c, a, l, str(out / f"{c['file']}_{a}_{l}.docx")); deck(c, a, l, str(out / f"{c['file']}_{a}_{l}.pptx"), template)
    build_case.write(out, make, replace)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("content"); p.add_argument("output"); p.add_argument("--ppt-template"); p.add_argument("--logo"); p.add_argument("--replace", action="store_true"); a = p.parse_args()
    build(build_case.load(a.content), a.output, a.ppt_template, a.logo, a.replace)
