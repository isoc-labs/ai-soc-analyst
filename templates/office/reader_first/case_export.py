"""Read the console's Case "Export CSV > All Columns" file and tie a report to it.
usage: python case_export.py list EXPORT.csv            one line per alert, for analysis
       python case_export.py shared A.csv B.csv ...     original records that appear in more than one case
       python case_export.py verify CONTENT.py          compare a content file with its export
Row order in the export is the console order (highest score first), so row 7 is "Alert 7 of N"."""
import csv, datetime as D, io, pathlib, re, sys
csv.field_size_limit(10 ** 8)
VERDICT = {"True Positive": "TP", "Benign True Positive": "BP", "False Positive": "FP", "Inconclusive": "INC"}
CONF = ("H", "M", "L")

def load(path):
    """Rows as dicts without empty fields. The file is private evidence; it never goes into the repository."""
    text = pathlib.Path(path).read_text(encoding="utf-8-sig"); rows = [{k: v for k, v in r.items() if v not in ("", None)} for r in csv.DictReader(io.StringIO(text, newline=""))]
    if not rows or not {"Time", "Alert Score", "Alert Type"} <= set(rows[0]): raise ValueError("Not an 'All Columns' case export: " + str(path))
    return rows

def original_utc(r, offset=9):
    """When the event really happened. Readable time columns, 'Timestamp Utc' included, are in the BROWSER's time zone; epochs and Sysmon UtcTime are UTC."""
    if r.get("Event Data Utctime"): return r["Event Data Utctime"][:19]
    epoch = lambda v: D.datetime.fromtimestamp(int(v) / 1000, D.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    if r.get("Process Time", "").isdigit(): return epoch(r["Process Time"])
    if r.get("Office365 Creationtime", "")[:2] == "20": return r["Office365 Creationtime"][:19].replace("T", " ")  # already UTC; its Start Time epoch agrees
    for k in ("Sentinelone Threatinfo Createdat", "Timestamp Utc", "Receive Time", "File Timestamp"):
        if r.get(k, "")[:2] == "20": return (D.datetime.fromisoformat(r[k][:19]) - D.timedelta(hours=offset)).strftime("%Y-%m-%d %H:%M:%S")
    return epoch(r["Alert Time"]) if r.get("Alert Time", "").isdigit() else "not recorded"

SECRET = [(re.compile(p, re.I), x) for p, x in ((r"(\buser\s+\S+\s+)(?![/*])\S+(?=\s+/add)", r"\1[masked]"), (r"(/(?:ntlm|rc4|aes128|aes256|password|pass|p):)\S+", r"\1[masked]"), (r"(\bpass(?:word|wd)?\s*[=:]\s*)(?:\"[^\"]*\"|'[^']*'|\S+)", r"\1[masked]"), (r"\bS-1-\d+(?:-\d+)+\b|\b\d(?:[ -]?\d){12,18}\b", lambda m: m[0] if m[0].upper().startswith("S-1-") else "[number masked]"))]
def mask(s):
    """Passwords, hashes used as passwords and card-length numbers in original commands or mail subjects never reach a report."""
    for p, x in SECRET: s = p.sub(x, s)
    return s

def key_fields(r, width=120):
    """The fields an analyst needs to find and re-check the original record."""
    g = lambda k: re.sub(r"\s+", " ", r.get(k, "")).strip(); cut = lambda s: s if len(s) <= width else s[:width - 1] + "\u2026"; o = []
    if g("Event ID"): o.append("Event " + g("Event ID"))
    if g("Event ID") in ("4624", "4625"):  # what the record says about the logon, not what the platform concluded
        o += ["logon succeeded" if g("Event ID") == "4624" else "logon FAILED " + " ".join(x for x in (g("Event Data Status"), g("Event Data Substatus")) if x), "account " + mask(g("Event Data Targetusername") or g("Target Username")), "type " + g("Event Data Logontype"), "from " + (g("Event Data Ipaddress") or "-") + (f" ({g('Event Data Workstationname')})" if g("Event Data Workstationname").strip('"-') else ""), "record " + g("Record Number")]
    src, dst = g("Source IP") or g("Host IP"), g("Destination IP")
    o.append(src + (f" > {dst}" + (":" + g("Destination Port") if g("Destination Port") not in ("", "0") else "") if dst and dst != src else ""))
    if g("Office365 Data Obj An"): r = {**r, "Office365 Operation": ""}; o.append(" \u00b7 ".join(x for x in (g("Office365 Data Obj An"), g("Office365 Severity"), g("Office365 Data Obj Dprm"), "object " + g("Office365 Objectid")[-12:]) if x))
    body = next((g(k) for k in ("Command Line", "Command", "Eset Command Line", "Script", "IDS Signature", "Malicious Activity", "Eset Object Uri", "Eset Trigger Event", "Office365 Operation", "URL", "Dns Query", "Dns Domain", "File Name", "Event Data Sourceimage", "Process Name") if g(k)), "") or ("" if g("Event ID") in ("4624", "4625") else "platform text: " + g("Description") if g("Description") else "")
    if g("Event Data Originalfilename"): o.append("original name " + g("Event Data Originalfilename") + (f" ({g('Event Data Company')})" if g("Event Data Company") else ""))
    if body: o.append(cut(mask(body)))
    if g("Eset Action Taken"): o.append(g("Eset Action Taken"))
    if g("Ids Action"): o.append("IDS action " + g("Ids Action"))
    if g("Number Failed") not in ("", "0"): o.append(f"failed {g('Number Failed')} / success {g('Number Successful') or '0'}")
    if g("Session State"): o.append(g("Session State"))
    if g("Total Outbytes") or g("Total Inbytes"): o.append(f"out {g('Total Outbytes') or '0'} / in {g('Total Inbytes') or '0'} bytes")
    if g("SHA256"): o.append("SHA256 " + g("SHA256")[:16] + "\u2026")
    return " \u00b7 ".join(x for x in o if x)

def original_ips(r):
    """Addresses inside the record that differ from the ones the console shows: [(shown, original)]. Demo or replayed data often has its addresses replaced."""
    last = lambda v: (re.search(r"(\d{1,3}(?:\.\d{1,3}){3})$", v or "") or [None, None])[1]; out = []
    for shown, got in ((r.get("Source IP"), last(r.get("Src Tuples"))), (r.get("Destination IP"), last(r.get("Dst Tuples")))):
        if shown and got and got != shown: out.append((shown, got))
    return out

def same_record(rows):
    """Alerts of one case that were raised from one original event: same record number, event ID and process or logon."""
    seen = {}
    for n, r in enumerate(rows, 1):
        if r.get("Record Number", "0") not in ("", "0"): seen.setdefault((r["Record Number"], r.get("Event ID"), r.get("Process Id"), r.get("Event Data Targetlogonid")), []).append(n)
    return [v for v in seen.values() if len(v) > 1]

def span(nums):
    """[1,2,3,7] -> '1\u20133, 7'"""
    out = []; nums = sorted(nums)
    for n in nums:
        if out and n == out[-1][1] + 1: out[-1][1] = n
        else: out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}\u2013{b}" if b - a > 1 else f"{a}, {b}" for a, b in out)

def expand(c):
    """Fill `alerts` and `ledger` from the export so names, times, scores and platform verdicts cannot be mistyped."""
    if "export" not in c or "groups" not in c: return c  # period reports use case-list exports instead
    rows = load(c["export"]); used = [n for g in c["groups"] for n in g["n"]]; want = list(range(1, len(rows) + 1))
    if sorted(used) != want: raise ValueError(f"Every alert belongs to exactly one group; missing {sorted(set(want) - set(used))}, repeated {sorted({n for n in used if used.count(n) > 1})}, unknown {sorted(set(used) - set(want))}")
    if any(g.get("conf") not in CONF for g in c["groups"]): raise ValueError("Each group needs conf H, M or L")
    own = {n: g for g in c["groups"] for n in g["n"]}; one = len({r["Time"][:10] for r in rows}) == 1
    alerts = [(str(n), r["Time"][11:19] if one else r["Time"][5:16], r["Alert Type"], round(float(r["Alert Score"])), VERDICT.get(r.get("Verdict"), "NONE"), own[n]["v"], own[n]["name"]) for n, r in enumerate(rows, 1)]
    same = same_record(rows); moved = [n for n, r in enumerate(rows, 1) if original_ips(r)]; notes = []
    if same: s = "; ".join(span(v) for v in same); notes.append({"KO": f"같은 원본 기록에서 나온 Alert: {s}. 별개의 사건으로 세지 않습니다.", "EN": f"Alerts raised from the same original record: {s}. They are not separate events."})
    if moved: notes.append({"KO": f"화면의 주소와 원본 기록 안의 주소가 다른 Alert: {span(moved)}. 재생 과정에서 주소가 바뀐 것으로 보입니다.", "EN": f"Alerts whose address on screen differs from the one inside the original record: {span(moved)}. The addresses were probably replaced during replay."})
    return {**c, "record_notes": notes, "alerts": alerts, "ledger": [(str(n), key_fields(r), {"KO": "기록 없음", "EN": "Not recorded"} if original_utc(r) == "not recorded" else original_utc(r, c.get("offset", 9))) for n, r in enumerate(rows, 1)]}

TOKEN = re.compile(r"(?<![\w.:])(?:\d{1,2}:\d{2}:\d{2}|\d{1,3}(?:\.\d{1,3}){3}|CVE-\d{4}-\d+|0x[0-9a-fA-F]{4,}|\d{1,3}(?:,\d{3})+|\d{4,}|[\w$-]+\.(?:exe|ps1|bat|zip|dll|vbs|js|docm?|msi|dmp|sys|key|jar|com|net|org|local))(?![\w])", re.I | re.A)
CLOCK = re.compile(r"(?<![\d:.])(?:[01]?\d|2[0-3]):[0-5]\d(?![\d:])")
def verify(c, rows=None):
    """Failures: checks that do not match, and addresses, files or numbers in the text that no original holds. Author must fix the text or explain the value in `derived`."""
    import build_case
    rows = rows or load(c["export"]); bad = []; n_ok = 0
    if not c.get("checks"): bad.append("checks: list the original field behind every key statement")
    for num, field, want in c.get("checks", []):
        got = rows[num - 1].get(field)
        if got is not None and (got == str(want) or (len(str(want)) > 3 and not str(want).isdigit() and str(want).lower() in got.lower())): n_ok += 1
        else: bad.append(f"Alert {num} {field}: expected {want!r}, original has {(got or 'nothing')[:80]!r}")
    n, more = grounded(c, "\n".join(v for r in rows for v in r.values()).lower() + "\n" + "\n".join(original_utc(r, c.get("offset", 9)) for r in rows)); return n_ok + n, bad + more

def grounded(c, pool):
    """Tokens in the reader's text that `pool` (all original values, lower case) does not hold."""
    import build_case
    bad = []; n_ok = 0; known = {"00:00", "24:00"} | {str(k).lower() for k in c.get("derived", {})}; seen = set()
    text = {k: v for k, v in c.items() if k not in ("alerts", "ledger", "export", "capture_dir", "checks", "derived", "logo", "labels", "attack", "file", "compare", "period")}
    for path, t in build_case._texts(text):
        for l in ("KO", "EN"):
            for tok in TOKEN.findall(t[l]) + CLOCK.findall(t[l]):
                low = tok.lower(); plain = low.replace(",", "")
                if low in seen or low in known or plain in known or re.fullmatch(r"20\d\d", low): continue
                seen.add(low)
                if low in pool or plain in pool: n_ok += 1
                else: bad.append(f"{path}: {tok} is in no original record; correct it or explain it in `derived`")
    return n_ok, bad

def shared(paths):
    """Same original record in several cases: replayed or test data, or one event counted more than once. The first 20 characters are the document ID; the rest marks the replay."""
    seen = {}
    for p in paths:
        for n, r in enumerate(load(p), 1):
            if r.get("Original ID"): seen.setdefault(r["Original ID"][:20], []).append((str(p), n, r["Alert Type"]))
    return [v for v in seen.values() if len({x[0] for x in v}) > 1]

if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 2 else ("", [])
    if cmd == "list":
        for n, r in enumerate(load(args[0]), 1): print(f"[{n}] {r['Time']} score {r['Alert Score']} {VERDICT.get(r.get('Verdict'), 'NONE')} | {r['Alert Type']} | {original_utc(r)} UTC | {key_fields(r, 200)}" + "".join(f" | shown {a}, original {b}" for a, b in original_ips(r)))
        for v in same_record(load(args[0])): print("NOTE one original record behind alerts", span(v))
    elif cmd == "shared":
        for v in shared(args): print(" = ".join(f"{pathlib.Path(p).parent.name}/{pathlib.Path(p).name}[{n}]" for p, n, _ in v), "|", v[0][2])
    elif cmd == "verify":
        sys.path.insert(0, str(pathlib.Path(__file__).parent)); import build_case
        ok, bad = verify(build_case.load(args[0])); print(f"{ok} statements found in the originals, {len(bad)} failed"); [print("  FAIL", b) for b in bad]; sys.exit(bool(bad))
    else: sys.exit(__doc__)
