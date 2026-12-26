"""Read the console's Cases > Export CSV files and give the numbers a period report needs.
usage: python case_list.py FILE.csv [FILE.csv ...] --from 2030-01-07 --to 2030-01-14 [--previous 2029-12-31]
Dates are [from, to) in the export's own time zone (the browser's). --previous defaults to the calendar months before when both dates are the first of a month, otherwise to a period of the same length just before.
The open queue never contains closed cases: read the closed queue too, or say that closures are unknown."""
import argparse, collections, csv, datetime as D, io, pathlib, sys
SEV = ("Critical", "High", "Medium", "Low"); CAP = 1000

def load(paths):
    """Cases from one or more exports, once each. A range that needs several files is joined by case ID; the file read last wins."""
    out = {}; num = lambda v: int(float((v or "0").replace(",", ""))); at = lambda v: D.datetime.fromisoformat(v[:19]) if v else None
    for p in [paths] if isinstance(paths, (str, pathlib.Path)) else paths:
        rows = list(csv.DictReader(io.StringIO(pathlib.Path(p).read_text(encoding="utf-8-sig"), newline="")))
        if not rows or not {"Case ID", "Created At", "Severity"} <= set(rows[0]): raise ValueError("Not a case-list export: " + str(p))
        for r in rows: out[num(r["Case ID"])] = dict(id=num(r["Case ID"]), name=r["Case Name"], created=at(r["Created At"]), modified=at(r.get("Last Modified")), closed=at(r.get("Closed At")), severity=r["Severity"], score=float(r.get("Score") or 0),
            status=r.get("Status", ""), owner="" if r.get("Assignee") in (None, "", "Unassigned") else r["Assignee"], verdict=r.get("Verdict") or "", alerts=num(r.get("Size")), what=r.get("What", ""), who=r.get("Who", ""), tenant=r.get("Tenant", ""), raw=r)
    return sorted(out.values(), key=lambda c: (c["created"], c["id"]))

def before(a, b):
    """Start of the period to compare with: whole calendar months stay whole (November against October, not 2-31 October)."""
    if a.day == b.day == 1 and a.time() == b.time():
        k = a.year * 12 + a.month - 1 - ((b.year - a.year) * 12 + b.month - a.month); return a.replace(year=k // 12, month=k % 12 + 1)
    return a - (b - a)

def window(cases, a, b): return [c for c in cases if a <= c["created"] < b]
def severity(cases): return {s: sum(c["severity"] == s for c in cases) for s in SEV}

def continued(cases):
    """{case: earlier case} where a case stopped at the alert limit and the same activity went on under a new number within about a day. Such a case is new to the list, not a new incident. Cautious: a continuation under another name is not counted."""
    out = {}; full = [c for c in cases if c["alerts"] >= CAP and c["modified"]]; day = D.timedelta(hours=26); eps = D.timedelta(seconds=5)
    for c in cases:
        f = [f for f in full if f["id"] != c["id"] and (f["what"], f["who"]) == (c["what"], c["who"]) and -eps <= c["created"] - f["modified"] <= day]
        if f: out[c["id"]] = max(f, key=lambda x: x["modified"])["id"]
    return out

def repeated(cases):
    """Case numbers whose type and target already had another case that last changed within the day before, full or not. Daily activity often gets a new number each day, so new cases are not new incidents."""
    day = D.timedelta(hours=26); eps = D.timedelta(seconds=5)
    return {c["id"] for c in cases if any(f["id"] != c["id"] and f["modified"] and (f["what"], f["who"]) == (c["what"], c["who"]) and -eps <= c["created"] - f["modified"] <= day for f in cases)}

def maybe_continued(cases):
    """Case numbers that began within seconds of a full case of another type or target stopping. Timing alone: possible, not shown."""
    eps = D.timedelta(seconds=5); on = continued(cases); full = [f for f in cases if f["alerts"] >= CAP and f["modified"]]
    return {c["id"] for c in cases if c["id"] not in on and any(f["id"] != c["id"] and abs(c["created"] - f["modified"]) <= eps for f in full)}

def same_target(cases, near):
    """Those of `near` that share the target of the full case that stopped at that moment: the likelier continuations."""
    eps = D.timedelta(seconds=5); return [c["id"] for c in near if any(f["id"] != c["id"] and f["alerts"] >= CAP and f["modified"] and f["who"] == c["who"] and abs(c["created"] - f["modified"]) <= eps for f in cases)]

def seen_before(cases):
    """Case numbers whose type and target already had any earlier case in these files."""
    first = {}
    for c in cases: first.setdefault((c["what"], c["who"]), c["id"])
    return {c["id"] for c in cases if first[(c["what"], c["who"])] != c["id"]}

def warnings(cases, a, b, p):
    """What makes these numbers easy to misread."""
    out = []; ids = sorted(c["id"] for c in cases); cur, prev = window(cases, a, b), window(cases, p, a)
    top = 0; reset = []
    for c in cases:  # numbers grow with time; a much older number with a new creation time was not first opened then
        if c["id"] < top - max(100, len(cases)): reset.append(c["id"])
        top = max(top, c["id"])
    note = f"open cases in these files: {sum(not c['closed'] for c in cases)}. This must equal the open count on the console's Cases page for the same tenant with no other filter; if it is lower, export a range that starts earlier, because the backlog and its age count only what is in the files."
    if min(c["created"] for c in cases) >= p: note += " No case in them is older than the compared period, so the backlog and its age are too low unless the tenant has no older open case."
    out.append(note)
    seq = sorted({c["id"] for c in cur + prev} - set(reset)); miss = sorted(set(range(seq[0], seq[-1] + 1)) - set(ids)) if seq and seq[-1] - seq[0] < 5 * len(seq) + 5 else []
    old = sorted(set(ids) - set(reset) - set(seq)); gaps = sorted(set(range(old[0], (seq[0] if seq else old[-1] + 1))) - set(ids)) if old and (seq[0] if seq else old[-1]) - old[0] < 2 * len(old) + 5 else []
    if gaps: out.append(f"numbers missing before the compared periods: {', '.join(map(str, gaps[:20]))}{' ...' if len(gaps) > 20 else ''} ({len(gaps)}). They can be part of the backlog; look for them before giving its size.")
    if miss: out.append(f"numbers missing from the sequence: {', '.join(map(str, miss[:20]))}{' ...' if len(miss) > 20 else ''} ({len(miss)}). They may be closed, merged or in another tenant; look at the closed queue, and say that they were not in the list.")
    was = lambda t: [c for c in cases if c["created"] < t and not (c["closed"] and c["closed"] < t)]; up = lambda t: len(was(t)) + sum(c["id"] in reset and c["created"] >= t for c in cases)
    if reset: out.append(f"creation time probably reset for {len(reset)} cases (numbers far below their neighbours): {min(reset)}-{max(reset)}. They may not be new; they count from the new creation time, so they are missing from the backlog of earlier periods." + (f" If they were open all along, the backlog is up to {up(a)} at the start and {up(b)} at the end: give both numbers, but only when these files hold every open case." if up(b) > len(was(b)) else ""))
    full = [c["id"] for c in cur + prev if c["alerts"] >= CAP]
    if full: out.append(f"alert count stops at {CAP}: {full}. The real number may be higher.")
    on = continued(cases); n = lambda w, s=None: sum(c["id"] in on and s in (None, c["severity"]) for c in w)
    if n(cur) or n(prev): out.append(f"cases that only continue one that reached {CAP} alerts: {n(cur)} of {len(cur)} new ({n(cur, 'Critical')} Critical) in this period, {n(prev)} of {len(prev)} ({n(prev, 'Critical')} Critical) in the previous one; at least, because a continuation under another name is not counted: {[c['id'] for c in cur if c['id'] in on]}. They are not new incidents; say so beside the count of new cases.")
    near = maybe_continued(cases); near = [c for c in cur if c["id"] in near]
    if near: out.append(f"{len(near)} more new cases ({severity(near)['Critical']} Critical) began within seconds of a full case of another type or target stopping: {[c['id'] for c in near]}; the same target as that full case: {same_target(cases, near) or 'none'}. {sum(c['id'] in repeated(cases) for c in near)} of them are also in the repeat count below. Timing alone, so possible continuations only; open them before calling them new or continued.")
    again = repeated(cases); r = sum(c["id"] in again for c in cur); old = seen_before(cases); was_r = sum(c["id"] in again for c in prev)
    if r: out.append(f"{r} of {len(cur)} new cases repeat a type and target that already had a case the day before (full or not; the count above is part of it); in the previous period {was_r} of {len(prev)} did. {sum(c['id'] in old for c in cur)} of {len(cur)} had an earlier case of the same type and target at any time in these files. Give this beside the number of new cases: it is closer to repeated activity than to new incidents.")
    moved = [c for c in cases if c["created"] < a and c["modified"] and c["modified"] >= a]
    if moved: out.append(f"{len(moved)} older cases ({severity(moved)['Critical']} Critical) changed after the start of this period: {[c['id'] for c in moved][:20]}. A report on new cases alone hides them. The list keeps only the last change, so it may lie after the period.")
    def back(k): t = [c["created"] for c in cases if c["created"] >= b and (c["what"], c["who"]) == k]; return f" (back on {min(t):%Y-%m-%d})" if t else ""
    known = " With a return date the detection still works: do not write that it stopped for good."
    still = {(c["what"], c["who"]) for c in cases if c["created"] < a and c["modified"] and c["modified"] >= a}; gone = {(c["what"], c["who"]) for c in prev} - {(c["what"], c["who"]) for c in cur} - still
    if gone: out.append("seen in the previous period only, and no older case of the kind still changed: " + "; ".join(f"{x} / {y}{back((x, y))}" for x, y in sorted(gone)) + ". The same activity may go on under another name or address. Silence is not improvement; check whether detection still runs." + known * any(map(back, gone)))
    last = {}
    for c in cur: last.setdefault((c["what"], c["who"]), []).append(max(c["created"], c["modified"] or c["created"]))
    quiet = [(k, max(v)) for k, v in last.items() if len(v) >= 3 and (b - max(v)).days > 7 and (b - max(v)) > 2 * (max(v) - min(v)) / (len(v) - 1)]
    if quiet: out.append("stopped inside the period: " + "; ".join(f"{x} / {y} last on {t:%Y-%m-%d}{back((x, y))}" for (x, y), t in quiet) + ". Say so, and check whether detection still runs." + known * any(back(k) for k, _ in quiet))
    clock = collections.Counter((c["created"].hour * 60 + c["created"].minute) // 10 for c in cur + prev); n = sum(clock.values())
    if n >= 10 and (m := clock.most_common(1)[0])[1] / n >= .5: out.append(f"{m[1]} of {n} cases were created between {m[0] // 6:02d}:{m[0] % 6 * 10:02d} and {m[0] // 6:02d}:{m[0] % 6 * 10 + 9:02d}. This looks like a scheduled replay: do not read volume as threat.")
    if max(max(c["created"], c["modified"] or c["created"]) for c in cases) >= b: out.append("severity, score, status and alert counts are those of the export day, not of the end of the period. Alert counts keep growing, so they are not a rate per day and the two periods' alert totals cannot be compared.")
    if not any(c["closed"] for c in cases): out.append("no closed case in these files. The open queue cannot show closures; check the closed queue before writing 'none closed'.")
    if len({c["tenant"] for c in cases}) > 1: out.append("more than one tenant: " + ", ".join(sorted({c["tenant"] for c in cases})))
    return out

AGES = ((0, "0-6 days"), (7, "7-29 days"), (30, "30-89 days"), (90, "90 days or more"))
def by_month(cases): return {m: {"new": len(w), **severity(w)} for m in sorted({c["created"].strftime("%Y-%m") for c in cases}) for w in [[c for c in cases if c["created"].strftime("%Y-%m") == m]]}
def by_age(cases, at):
    out = {name: 0 for _, name in AGES}
    for c in cases: out[[name for low, name in AGES if (at - c["created"]) >= D.timedelta(days=low)][-1]] += 1
    return out

def summary(cases, a, b, p):
    cur, prev = window(cases, a, b), window(cases, p, a); days = lambda w: (w[1] - w[0]).days
    opened = lambda t: [c for c in cases if c["created"] < t and not (c["closed"] and c["closed"] < t)]
    kinds = lambda w: {k: (n, sum(c["alerts"] for c in w if c["what"] == k)) for k, n in collections.Counter(c["what"] for c in w).most_common()}
    end = opened(b)
    return dict(new=len(cur), new_severity=severity(cur), previous=len(prev), previous_severity=severity(prev), kinds=kinds(cur), previous_kinds=kinds(prev), days=(days((a, b)), days((p, a))),
        open_start=len(opened(a)), open_end=len(end), open_end_severity=severity(end), new_by_month=by_month(cur), open_end_by_age=by_age(end, b), open_over_30_days=sum(b - c["created"] > D.timedelta(days=30) for c in end), owned=sum(bool(c["owner"]) for c in cases), judged=sum(bool(c["verdict"]) for c in cases), closed=sum(bool(c["closed"]) for c in cases), warnings=warnings(cases, a, b, p))

if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("files", nargs="+"); q.add_argument("--from", dest="a", required=True); q.add_argument("--to", dest="b", required=True); q.add_argument("--previous"); z = q.parse_args()
    a, b = D.datetime.fromisoformat(z.a), D.datetime.fromisoformat(z.b); p = D.datetime.fromisoformat(z.previous) if z.previous else before(a, b); cs = load(z.files); raw = sum(len(load(f)) for f in z.files)
    print(f"{raw} rows in {len(z.files)} file(s), {raw - len(cs)} duplicates, {len(cs)} cases, created {cs[0]['created']} to {cs[-1]['created']}; compared with {p:%Y-%m-%d} to {a:%Y-%m-%d}")
    r = summary(cs, a, b, p); warn = r.pop("warnings"); [print(f"{k}{' (all cases, on the export day)' if k in ('owned', 'judged', 'closed') else ''}: {v}") for k, v in r.items()]; [print("NOTE", w) for w in warn]
    print("kinds show (cases, alerts). One activity can be split into a different number of cases, so read alerts as well, within the limits noted above.")
