"""Read the console's Case "Export CSV > All Columns" file and tie a report to it.
usage: python case_export.py list EXPORT.csv            one line per alert, for analysis
       python case_export.py shared A.csv B.csv ...     original records that appear in more than one case
       python case_export.py verify CONTENT.py          compare a content file with its export
Row order in the export is the console order (highest score first), so row 7 is "Alert 7 of N"."""
import base64, csv, datetime as D, io, pathlib, re, sys
csv.field_size_limit(10 ** 8)
VERDICT = {"True Positive": "TP", "Benign True Positive": "BP", "False Positive": "FP", "Inconclusive": "INC"}
CONF = ("H", "M", "L")

def load(path):
    """Rows as dicts without empty fields. The file is private evidence; it never goes into the repository."""
    text = pathlib.Path(path).read_text(encoding="utf-8-sig"); rows = [{k: v for k, v in r.items() if v not in ("", None)} for r in csv.DictReader(io.StringIO(text, newline=""))]
    if not rows or not {"Time", "Alert Score", "Alert Type"} <= set(rows[0]): raise ValueError("Not an 'All Columns' case export: " + str(path))
    return rows

def indexed_utc(ident):
    """When a record was first stored, read from a 20-character document ID. Not the time of the event, only a latest possible time; None for other IDs."""
    try: b = base64.urlsafe_b64decode(ident[:20] + "=" * (-20 % 4)); ms = int.from_bytes(bytes((b[5], b[4], b[3], b[2], b[12], b[14])), "big"); d = D.datetime.fromtimestamp(ms / 1000, D.timezone.utc)
    except (ValueError, IndexError, OverflowError, OSError): return None
    return d.strftime("%Y-%m-%d %H:%M") if 2015 <= d.year <= D.datetime.now().year + 1 else None

def replayed(r, offset=9):
    """True when the ID carries the stamp of an earlier replay and the readable time lies within a day of it: that time is the replay's, not the event's."""
    m = re.match(r"[\w-]{20}(1[4-9]\d{11})\d{3}", r.get("Original ID", "")); v = r.get("Timestamp Utc") or r.get("Receive Time") or ""
    return bool(m and v[:2] == "20" and abs((D.datetime.fromisoformat(v[:19]) - D.timedelta(hours=offset)).replace(tzinfo=D.timezone.utc).timestamp() - int(m[1]) / 1000) < 86400)

def original_utc(r, offset=9):
    """When the event really happened. Readable time columns, 'Timestamp Utc' included, are in the BROWSER's time zone; epochs and Sysmon UtcTime are UTC."""
    if r.get("Event Data Utctime"): return r["Event Data Utctime"][:19]
    epoch = lambda v: D.datetime.fromtimestamp(int(v) / 1000, D.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    if r.get("Process Time", "").isdigit(): return epoch(r["Process Time"])
    if r.get("Office365 Creationtime", "")[:2] == "20": return r["Office365 Creationtime"][:19].replace("T", " ")  # already UTC; its Start Time epoch agrees
    if replayed(r, offset): return "not recorded"
    first = ("File Timestamp",) if "aella-maltrace" in r.get("Original Index", "") else ()  # an IDS or file record is written when seen; it can arrive minutes or hours later
    for k in first + ("Sentinelone Threatinfo Createdat", "Timestamp Utc", "Receive Time", "File Timestamp"):
        if r.get(k, "")[:2] == "20": return (D.datetime.fromisoformat(r[k][:19]) - D.timedelta(hours=offset)).strftime("%Y-%m-%d %H:%M:%S")
    return epoch(r["Alert Time"]) if r.get("Alert Time", "").isdigit() else "not recorded"

def arrival(r, offset=9):
    """True for a traffic record that holds no start time: the readable time is when the record arrived, after the connection, sometimes by more than a minute."""
    i = r.get("Original Index", ""); return ("aella-adr" in i or "aella-maltrace" in i and not r.get("File Timestamp")) and not r.get("Event Data Utctime") and original_utc(r, offset) != "not recorded"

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
    if g("Event ID") in ("4768", "4769", "4771"): o += ["Kerberos status " + (g("Event Data Status") or "-") + {"0x0": " (issued)", "0x6": " (no such account)", "0x18": " (wrong password)"}.get(g("Event Data Status"), ""), "account " + mask(g("Event Data Targetusername") or g("Target Username")), "record " + g("Record Number")]
    if g("Activitydisplayname"): o += [g("Activitydisplayname"), g("Result"), cut(g("Resultreason")), "by actor ID " + g("Initiatedby User Id")[-12:] if g("Initiatedby User Id") else ""]  # an identity audit entry: the ID, not the display name, tells accounts apart
    elif g("Azure Ad Status Errorcode"): o += ["sign-in error code " + g("Azure Ad Status Errorcode") + (" (success)" if g("Azure Ad Status Errorcode") == "0" else ""), cut(" / ".join(x for x in (g("Azure Ad Status Failurereason"), g("Azure Ad Status Additionaldetails")) if x and x != "Other."))]
    src, dst = g("Source IP") or g("Host IP"), g("Destination IP")
    o.append(src + (f" > {dst}" + (":" + g("Destination Port") if g("Destination Port") not in ("", "0") else "") if dst and dst != src else ""))
    if g("Office365 Data Obj An"): r = {**r, "Office365 Operation": ""}; o.append(" \u00b7 ".join(x for x in (g("Office365 Data Obj An"), g("Office365 Severity"), g("Office365 Data Obj Dprm"), "object " + g("Office365 Objectid")[-12:]) if x))
    body = next((g(k) for k in ("Command Line", "Command", "Eset Command Line", "Script", "IDS Signature", "Metadata Request Filter", "Malicious Activity", "Eset Object Uri", "Eset Trigger Event", "Office365 Operation", "URL", "Dns Query", "Dns Domain", "File Name", "Event Data Sourceimage", "Process Name") if g(k)), "") or ("" if g("Event ID") in ("4624", "4625", "4768", "4769", "4771") or g("Activitydisplayname") or g("Azure Ad Status Errorcode") else "platform text: " + g("Description") if g("Description") else "")
    if g("Event ID") == "4688" and g("Event Data Newprocessname"):  # the platform sentence is cut before the program name
        o += ["started " + cut(g("Event Data Newprocessname").split("\\")[-1] if len(g("Event Data Newprocessname")) > 60 else g("Event Data Newprocessname")), "by " + g("Event Data Parentprocessname").split("\\")[-1] if g("Event Data Parentprocessname") else "", "process " + g("Event Data Newprocessid") if g("Event Data Newprocessid") else "", "record " + g("Record Number") if g("Record Number") else ""]
        body = "" if body.startswith("platform text: ") else body
    was = [x.strip() for x in g("Correlation Info Original Event Ids Signature").split(",")][0]
    if was and body.startswith(was[:40]): s, d = (g(f"Correlation Info Original Event {k}").split(", ")[-1] for k in ("Srcip", "Dstip")); body = f"correlated with an earlier event {s} > {d}: " + body + (f" ({g('Correlation Info Original Event Ids Action')})" if g("Correlation Info Original Event Ids Action") else ""); r = {**r, "Ids Action": ""}  # signature and action belong to that event, not to this connection
    if g("Event Data Original File Name"): o.append("original name " + g("Event Data Original File Name") + (f" ({g('Event Data Company')})" if g("Event Data Company") else ""))
    if body: o.append(cut(mask(body)))
    if g("Eset Action Taken"): o.append(g("Eset Action Taken"))
    if g("Ids Action"): o.append("IDS action " + g("Ids Action"))
    if g("Number Failed") not in ("", "0"): o.append(f"failed {g('Number Failed')} / success {g('Number Successful') or '0'}")
    if g("Session State"): o.append(g("Session State"))
    if g("Total Outbytes") or g("Total Inbytes"): o.append(f"out {g('Total Outbytes') or '0'} / in {g('Total Inbytes') or '0'} bytes")
    if g("SHA256"): o.append("SHA256 " + g("SHA256")[:16] + "\u2026")
    return " \u00b7 ".join(x for x in o if x)

def original_ips(r):
    """Addresses left inside the record that differ from the ones the console shows: [(shown, inside)]. Demo or replayed data often has its addresses replaced, sometimes in both places: only the event store shows the real one."""
    last = lambda v: (re.search(r"(\d{1,3}(?:\.\d{1,3}){3})$", v or "") or [None, None])[1]; out = []
    for shown, got in ((r.get("Source IP"), last(r.get("Src Tuples"))), (r.get("Destination IP"), last(r.get("Dst Tuples")))):
        if shown and got and got != shown: out.append((shown, got))
    return [] if len(out) == 2 and out[0] == out[1][::-1] else out  # only the direction differs: nothing was replaced

def event_keys(r):
    """Values that stay the same when a demo replay gives one original event a new document ID, host, address or time."""
    g = lambda k: "" if r.get(k) in (None, "", "0", "-", '"-"', "null") else r[k]; k = []
    if g("Original ID"): k.append(("document ID", (re.search(r"aella-([a-z]+)", g("Original Index")) or ["", ""])[1], g("Original ID")[:20]))  # two stores can use one ID for different records
    if g("Stellar Uuid"): k.append(("record UUID", g("Stellar Uuid")))
    if g("Record Number"): k.append(("log record number", g("Record Number"), g("Event ID"), g("Process Id"), g("Thread Id")))
    if g("Event ID") == "1" and g("Event Data Processguid"): k.append(("process GUID", g("Event Data Processguid").lower()))
    a, b = g("Ids Payload Details Flow Bytes Toclient"), g("Ids Payload Details Flow Bytes Toserver")
    if a.isdigit() and b and int(a) > 1000: k.append(("flow byte counts", a, b, g("IDS Signature ID")))
    if g("Metadata Request Transaction Id") and g("Request Query"): k.append(("DNS transaction", g("Metadata Request Transaction Id"), g("Request Query")))
    if g("Office365 Id"): k.append(("Office 365 record", g("Office365 Id")))
    return k

def same_event(rows):
    """[(positions, reasons)] for alerts raised from one original event. Positions count from 1."""
    top = list(range(len(rows))); by, why = {}, {}
    def root(x):
        while top[x] != x: x = top[x]
        return x
    for i, r in enumerate(rows):
        for k in event_keys(r):
            if k in by: why.setdefault(i, set()).add(k[0]); why.setdefault(by[k], set()).add(k[0]); top[root(i)] = root(by[k])
            else: by[k] = i
    out = {}
    for i in range(len(rows)): out.setdefault(root(i), []).append(i)
    return sorted((([i + 1 for i in v], sorted(set().union(*(why.get(i, set()) for i in v)))) for v in out.values() if len(v) > 1), key=lambda x: x[0])

def counted(r):
    """True when the claim is a number the platform worked out (failures, volume, ports). The alert holds one sample; the single events are not in the export."""
    num = lambda k: float(r[k]) if re.fullmatch(r"[\d.]+", r.get(k, "")) else 0
    return max(num("Actual"), num("Number Failed"), num("Total Number Failed")) > 1 or max(num("Login Failure Rate (Count/Min)"), num("Unknown User Rate (Count/Min)")) > 0

def other_domains(r):
    """Mail or cloud domains in the record that do not belong to the account on screen. A replay that renames the user often leaves the first owner in other fields."""
    own = next((r[k].rsplit("@", 1)[1].lower() for k in ("Source Username", "User Email", "Username", "Initiatedby User Userprincipalname") if "@" in r.get(k, "")), ""); base = own.rsplit(".", 1)[0]
    if not own: return []
    got = {m.lower() for k in ("Detected Values", "Wineventlog User Name", "Wineventlog User Email", "Targetresources Userprincipalname", "User Name") for m in re.findall(r"@([\w-]+(?:\.[\w-]+)+)", r.get(k, ""))} | {m.lower() for m in re.findall(r"https://([\w-]+?)(?:-my)?\.sharepoint\.com", r.get("Objectid", "") + " " + r.get("Office365 Objectid", ""))}
    return sorted(d for d in got if d != own and d != base and d.rsplit(".", 1)[0] != base)

def actor_ids(rows):
    """{account name: IDs} where one name stands for several cloud accounts."""
    by = {}
    for r in rows:
        who = r.get("Initiatedby User Userprincipalname") or r.get("Source Username", ""); i = r.get("Initiatedby User Id") or r.get("Source User ID") or ""
        if "@" in who and i: by.setdefault(who.lower(), set()).add(i)
    return {k: v for k, v in by.items() if len(v) > 1}

def inferred_logon(r):
    """The platform calls the logon successful, but no Windows success event (4624) is in the record."""
    return "Log" in r.get("Alert Type", "") and r.get("Login Result", "").lower().startswith("success") and r.get("Event ID") != "4624"

def span(nums):
    """[1,2,3,7] -> '1\u20133, 7'"""
    out = []; nums = sorted(nums)
    for n in nums:
        if out and n == out[-1][1] + 1: out[-1][1] = n
        else: out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}\u2013{b}" if b - a > 1 else f"{a}, {b}" for a, b in out)

def hide(rows, words):
    """`mask` in the content file: names or addresses of people outside the case. They are replaced before anything reaches a report; the export itself is not changed."""
    for w in sorted(map(str, words or ()), key=len, reverse=True):
        if len(w) < 3: raise ValueError(f"mask: {w!r} is too short")
        p = re.compile(re.escape(w), re.I); rows = [{k: p.sub("[name masked]", v) for k, v in r.items()} for r in rows]
    return rows

def store_text(c):
    """All values of the event-store files in `store` (console CSV exports or saved JSON), so statements taken from the store are checked too."""
    out = []; csv.field_size_limit(10 ** 8)
    for p in c.get("store", []):
        t = pathlib.Path(p).read_text(encoding="utf-8-sig"); out.append(t)
        if str(p).lower().endswith(".csv"):
            for r in csv.DictReader(io.StringIO(t, newline="")):
                if r: out += [original_utc(r, c.get("offset", 9))] + [(D.datetime.fromisoformat(v[:19]) - D.timedelta(hours=c.get("offset", 9))).strftime("%Y-%m-%d %H:%M:%S") for v in r.values() if isinstance(v, str) and re.fullmatch(r"20\d\d-\d\d-\d\d \d\d:\d\d:\d\d", v)]  # readable columns are in browser time
    for w in c.get("mask") or (): out = [re.sub(re.escape(str(w)), "[name masked]", t, flags=re.I) for t in out]
    return "\n".join(out)

def not_recorded(r):
    d = indexed_utc(r.get("Original ID", "")) if re.match(r"[\w-]{20}(?:1[4-9]\d{8}|$)", r.get("Original ID", "")) else None
    return {"KO": "기록 없음" + (f" (처음 저장 {d})" if d else ""), "EN": "Not recorded" + (f" (first stored {d})" if d else "")}

FAILED = re.compile(r"log[io]n fail|brute.?force|credential stuffing|password spray", re.I)
GUESS = re.compile(r"(?<!#)(?<!# )\bcmd\b[^#]{0,80}\bin \(\s*\S*pass\w*\.\w+\s*\)", re.I)  # a commented-out line did not run
def attempts(rows):
    """Alert numbers that show or claim failed logons. What came after them decides the case, and no alert may mention it."""
    bad = lambda r: r.get("Event ID") in ("4625", "4771") or r.get("Event ID") in ("4768", "4776") and (r.get("Event Data Status") or "0x0") not in ("0x0", "-") or re.match(r"(mfa_)?fail", r.get("Login Result", ""), re.I) or FAILED.search(r.get("Alert Type", "")) or GUESS.search(r.get("Script", ""))
    return [n for n, r in enumerate(rows, 1) if bad(r)]

NONE_SAID = {"KO": re.compile(r"모두 실패|전부 실패|성공(?:은|한 기록은|한 적은|한 로그인은)? ?(?:0|없)"), "EN": re.compile(r"\ball (?:logons? |attempts? |of them )?failed|every (?:logon|attempt) failed|\bno (?:successful|success)|never succeeded|0 successes", re.I)}
SEQUENCE = {"KO": re.compile(r"이어서|이어졌|뒤이어|직후|그 뒤|[한된온난린] 뒤|끝에|만에"), "EN": re.compile(r"\bthen\b|after that|followed by|(?:seconds?|minutes?|hours?) (?:later|after)|right after|\bafter \d", re.I)}
def said(c, pattern):
    """[(field, sentence)] in the reader's text that matches, both languages."""
    import build_case
    keep = {k: c[k] for k in ("headline", "summary", "exec_summary", "qa", "confirmed") if k in c}; keep["findings"] = [{k: f[k] for k in ("title", "text")} for f in c.get("findings", [])]
    return [(path, x.strip()) for path, t in build_case._texts(keep) for l in ("KO", "EN") for x in re.split(r"(?<=[.!?])\s+", t[l]) if pattern[l].search(x) and not (pattern is NONE_SAID and re.search(r"플랫폼|platform", x, re.I))]

def outcome_errors(c, rows):
    """A failed logon is never the end of the story: each one needs a search for what came after it (`outcomes`)."""
    bad = []; o = c.get("outcomes", []); done = {n for x in o for n in x["n"]}; miss = [n for n in attempts(rows) if n not in done]
    if miss: bad.append(f"outcomes: alerts {span(miss)} show failed logons; search the event store for a later success of the same source or account and record it")
    for x in o:
        w = f"outcomes {span(x['n'])}"
        if "tenant_name:" not in x.get("query", ""): bad.append(w + ": the query must name the tenant (tenant_name:...)")
        if re.search(r"\w-[\w.]*\*", x.get("query", "")): bad.append(w + ": a wildcard after a hyphen (pc-1*) matches nothing in the store; write the full name in quotes, or search by address")
        if not isinstance(x.get("hits"), int) or not isinstance(x.get("success"), bool) or not x.get("found"): bad.append(w + ": needs hits (number), success (True or False) and found (text)")
        elif not x["hits"] and not x.get("control"): bad.append(w + ": 0 hits proves nothing without `control`, the rows a query that must return something gave in the same store")
    if any(x.get("success") for x in o):
        bad += [f"{p}: '{x[:90]}' although a later success was found" for p, x in said(c, NONE_SAID)]
        if not any(re.search(r"성공", str(c.get(k))) for k in ("headline", "summary")): bad.append("outcomes: a success after failures must be in the headline or summary")
    return bad

LINK = ("Computer Name", "Host Name", "Hostname", "Source Host", "Destination Host", "Source IP", "Destination IP", "Host IP", "Source Username", "Username", "Event Data Processguid", "Event Data Parentprocessguid", "Event Data Logonid")
def chain_errors(c, rows):
    """`chains`: the steps the report tells as one sequence. Order, distance in time and a shared host, address, account or process come from the originals."""
    if "chains" not in c: return [f"chains: '{x[:90]}' ({p}) tells a sequence; list its steps in `chains`, or set chains=[] when none is claimed" for p, x in said(c, SEQUENCE)[:3]]
    bad = []; extra = store_text(c); given = {int(k): v[0] for k, v in c.get("original", {}).items()}
    link = lambda r: {str(v).strip().lower().split(".")[0] if not re.fullmatch(r"[\d.]+", str(v).strip()) else v.strip() for k, v in r.items() if k in LINK and str(v).strip() not in ("", "-", "0", '"-"')}
    for ch in c["chains"]:
        got = []; why = ch.get("why")
        for x in ch["steps"]:
            if isinstance(x, int): r = rows[x - 1]; t = given.get(x) or original_utc(r, c.get("offset", 9)); got.append((f"alert {x}", t, link(r))); (arrival(r, c.get("offset", 9)) and x not in given and not why) and bad.append(f"chains: alert {x} has only an arrival time; give its start in `original` or say in `why` how it was placed")
            elif isinstance(x[0], int): got.append((f"alert {x[0]}", x[1], link(rows[x[0] - 1]))); (len(x) > 2 and x[2]) or bad.append(f"chains: alert {x[0]} is placed at {x[1]}; say how you got that time")
            else: got.append((x[1], x[0], None)); x[0] in extra or x[0][11:] in c.get("derived", {}) or bad.append(f"chains: {x[0]} ({x[1]}) is in no `store` file")
        for (a, t, h), (b, u, i) in zip(got, got[1:]):
            if "not recorded" in (t, u): bad.append(f"chains: {a if t == 'not recorded' else b} has no original time, so it has no place in a sequence"); continue
            gap = (D.datetime.fromisoformat(u) - D.datetime.fromisoformat(t)).total_seconds() / 3600
            if gap < 0: bad.append(f"chains: {b} ({u}) happened before {a} ({t})")
            elif gap > ch.get("within", 24): bad.append(f"chains: {gap:,.0f} hours between {a} and {b}; that is not one sequence")
            if h is not None and i is not None and not h & i and not why: bad.append(f"chains: {a} and {b} share no host, address, account or process; explain the link in `why`")
    return bad

SHELL = re.compile(r"(powershell|pwsh|powershell_ise|cmd|cscript|wscript|mshta|wsmprovhost|psexesvc|python\d?|bash)(\.exe)?$", re.I)
def parents(rows):
    """{parent process: alert numbers} for programs started from a window, script or remote session. What else it started may have raised no alert."""
    out = {}
    for n, r in enumerate(rows, 1):
        g = r.get("Event Data Parentprocessguid", "").strip(); once = re.search(r"cmd(\.exe)?\"?\s+/c\s", r.get("Parent Command Line", ""), re.I)
        if r.get("Event ID") == "1" and g and not once and SHELL.search(r.get("Event Data Parentimage", "").strip()): out.setdefault(g, []).append(n)
    return out

def sibling_errors(c, rows):
    """`siblings`: for each window or script behind a true positive, the search for everything else it started. The step that matters may have raised no alert."""
    true = {n for g in c.get("groups", []) if g["v"] == "TP" for n in g["n"]}; s = c.get("siblings", []); done = {n for x in s for n in x["n"]}; bad = []
    for g, ns in parents(rows).items():
        if set(ns) & true and not set(ns) & done: bad.append(f"siblings: alerts {span(ns)} were started by one window or script ({g}); search the store for everything else it started and record it")
    said_all = " ".join(str(v) for k in ("summary", "confirmed", "findings", "qa") for v in [c.get(k, "")])
    for x in s:
        w = f"siblings {span(x['n'])}"
        if "tenant_name:" not in x.get("query", ""): bad.append(w + ": the query must name the tenant (tenant_name:...)")
        if not isinstance(x.get("hits"), int) or x["hits"] < 1 or not x.get("found"): bad.append(w + ": needs hits (at least the alert's own record) and found (text)")
        bad += [f"{w}: {when} ({what}) raised no alert and is not in the report; name it with its time" for when, what in x.get("extra", []) if when[-8:] not in said_all]
    return bad

MALICIOUS = re.compile(r"C&C|C2|Malware|Trojan|Emerging Threat|Ransomware", re.I)
def spread_errors(c, rows):
    """`spread`: who else reached the attacker's address, and what an entered machine did next. A case shows one machine; the attack may hold several."""
    own = {n: g["v"] for g in c.get("groups", []) for n in g["n"]}; need = [n for n, r in enumerate(rows, 1) if own.get(n) == "TP" and MALICIOUS.search(r.get("Alert Type", "")) and (r.get("Destination IP") or r.get("Source IP"))]
    entered = [n for x in c.get("outcomes", []) if x.get("success") for n in x["n"]]; s = c.get("spread", []); done = {n for x in s for n in x["n"]}; bad = []
    if need and not set(need) & done: bad.append(f"spread: alerts {span(need)} name an attacker's address; search the traffic for every other machine that reached it and record it")
    if entered and not set(entered) & done: bad.append(f"spread: a logon succeeded after alerts {span(entered)}; read the entered machine's own log for what ran and where it went next, and record it")
    for x in s:
        w = f"spread {span(x['n'])}"
        if "tenant_name:" not in x.get("query", ""): bad.append(w + ": the query must name the tenant (tenant_name:...)")
        if not isinstance(x.get("hits"), int) or not x.get("found") or not x["hits"] and not x.get("control"): bad.append(w + ": needs hits (with `control` when 0) and found (text)")
    names = [str(x.get("what", "")) for x in s]
    if len(set(names)) < len(names): bad.append("spread: with several searches each needs its own `what`, the row title that says what was asked")
    return bad

STORES = (("wineventlog", "Windows Events"), ("adr", "Traffic"), ("maltrace", "IDPS/Malware Sandbox Events"), ("syslog", "Syslog"))
def searches(rows, size=8):
    """[(store, query)] that find the originals by what a replay keeps, one store at a time and short enough for the console's address line."""
    out = []
    for key, name in STORES:
        mine = [r for r in rows if f"aella-{key}" in r.get("Original Index", "")]; port = lambda r: max((r.get(k, "") for k in ("Source Port", "Destination Port")), key=lambda v: int(v) if v.isdigit() else 0)
        for field, get in (("record_number", lambda r: r.get("Record Number", "")), ("srcport", lambda r: port(r) if key in ("adr", "maltrace") else "")):
            v = list(dict.fromkeys(x for x in map(get, mine) if x and x != "0")); q = lambda b: f"{field}:({' OR '.join(b)})" + (f" OR dstport:({' OR '.join(b)})" if field == "srcport" else "")
            out += [(name, q(v[i:i + size])) for i in range(0, len(v), size)]
    return out

def expand(c):
    """Fill `alerts` and `ledger` from the export so names, times, scores and platform verdicts cannot be mistyped."""
    if "export" not in c or "groups" not in c: return c  # period reports use case-list exports instead
    rows = hide(load(c["export"]), c.get("mask")); used = [n for g in c["groups"] for n in g["n"]]; want = list(range(1, len(rows) + 1))
    if sorted(used) != want: raise ValueError(f"Every alert belongs to exactly one group; missing {sorted(set(want) - set(used))}, repeated {sorted({n for n in used if used.count(n) > 1})}, unknown {sorted(set(used) - set(want))}")
    if any(g.get("conf") not in CONF for g in c["groups"]): raise ValueError("Each group needs conf H, M or L")
    own = {n: g for g in c["groups"] for n in g["n"]}; one = len({r["Time"][:10] for r in rows}) == 1
    alerts = [(str(n), r["Time"][11:19] if one else r["Time"][5:16], r["Alert Type"], round(float(r["Alert Score"])), VERDICT.get(r.get("Verdict"), "NONE"), own[n]["v"], own[n]["name"]) for n, r in enumerate(rows, 1)]
    same = [v for v, _ in same_event(rows)]; moved = [n for n, r in enumerate(rows, 1) if original_ips(r)]; notes = []
    if same: s = "; ".join(span(v) for v in same); notes.append({"KO": f"Alert {len(rows)}건은 서로 다른 원본 이벤트 {len(rows) - sum(len(v) - 1 for v in same)}건에서 나왔습니다. 같은 이벤트에서 나온 Alert: {s}.", "EN": f"The {len(rows)} alerts come from {len(rows) - sum(len(v) - 1 for v in same)} different original events. Raised from one event: {s}."})
    elif len(rows) > 1 and all(r.get("Original ID") for r in rows): notes.append({"KO": f"Alert {len(rows)}건은 모두 서로 다른 원본 이벤트에서 나왔습니다.", "EN": f"The {len(rows)} alerts all come from different original events."})
    if moved: notes.append({"KO": f"화면의 주소와 Alert 안에 남은 다른 주소가 서로 맞지 않는 Alert: {span(moved)}. 재생 과정에서 바뀐 것으로 보이며, 실제 주소는 이벤트 저장소의 원본으로 확인해야 합니다.", "EN": f"Alerts whose address on screen differs from another one left inside the alert: {span(moved)}. They were probably replaced during replay; only the original in the event store shows the real address."})
    count = [n for n, r in enumerate(rows, 1) if counted(r) and n not in c.get("recounted", ())]; logon = [n for n, r in enumerate(rows, 1) if inferred_logon(r)]
    if count: notes.append({"KO": f"횟수나 전송량은 플랫폼이 계산한 값입니다. 이벤트 하나하나는 확보하지 못했습니다: Alert {span(count)}.", "EN": f"The counts or volumes are the platform's own totals; we do not hold the single events: alerts {span(count)}."})
    late = [n for n, r in enumerate(rows, 1) if arrival(r) and n not in c.get("original", {})]
    if late: notes.append({"KO": f"통신 기록의 원본 시각은 센서 기록이 도착한 시각입니다. 실제 통신은 그보다 먼저 시작됐습니다: Alert {span(late)}.", "EN": f"For network records the original time is when the sensor record arrived; the traffic itself began earlier: alerts {span(late)}."})
    foreign = [n for n, r in enumerate(rows, 1) if other_domains(r)]
    if foreign: notes.append({"KO": f"원본 기록에 다른 조직의 계정이나 저장소가 남아 있는 Alert: {span(foreign)}. 화면의 사용자 이름은 재생 과정에서 바뀐 것일 수 있습니다.", "EN": f"Alerts whose record still names an account or storage of another organization: {span(foreign)}. The user on screen may have been put in during replay."})
    if logon: notes.append({"KO": f"로그인 성공은 플랫폼의 추정이며 성공 기록이 없습니다: Alert {span(logon)}.", "EN": f"The successful logon is the platform's inference; no success record is present: alerts {span(logon)}."})
    if c.get("outcomes"): c = {**c, "searched": [*c.get("searched", []), *(({"KO": f"실패한 로그인 뒤의 성공 여부 (Alert {span(x['n'])})", "EN": f"Success after the failed logons ({'alert' if len(x['n']) == 1 else 'alerts'} {span(x['n'])})"}, x["found"]) for x in c["outcomes"])]}
    if c.get("siblings"): c = {**c, "searched": [*c.get("searched", []), *(({"KO": f"같은 창이나 스크립트가 실행한 다른 프로그램 (Alert {span(x['n'])})", "EN": f"Other programs the same window or script started ({'alert' if len(x['n']) == 1 else 'alerts'} {span(x['n'])})"}, x["found"]) for x in c["siblings"])]}
    if c.get("spread"): c = {**c, "searched": [*c.get("searched", []), *(({"KO": f"{x.get('what', {}).get('KO', '공격 주소에 접속한 다른 장비와 다음 행동')} (Alert {span(x['n'])})", "EN": f"{x.get('what', {}).get('EN', 'Other machines that reached the attacker, and what came next')} ({'alert' if len(x['n']) == 1 else 'alerts'} {span(x['n'])})"}, x["found"]) for x in c["spread"])]}
    return {**c, "record_notes": notes, "alerts": alerts, "ledger": [(str(n), key_fields(r), not_recorded(r) if original_utc(r, c.get("offset", 9)) == "not recorded" else original_utc(r, c.get("offset", 9))) if n not in c.get("original", {}) else (str(n), c["original"][n][1] or key_fields(r), c["original"][n][0]) for n, r in enumerate(rows, 1)]}

TOKEN = re.compile(r"(?<![\w.:])(?:\d{1,2}:\d{2}:\d{2}|\d{1,3}(?:\.\d{1,3}){3}|CVE-\d{4}-\d+|0x[0-9a-fA-F]{4,}|\d{1,3}(?:,\d{3})+|\d{4,}|[\w$-]+\.(?:exe|ps1|bat|zip|dll|vbs|js|docm?|msi|dmp|sys|key|jar|com|net|org|local))(?![\w])", re.I | re.A)
CLOCK = re.compile(r"(?<![\d:.])(?:[01]?\d|2[0-3]):[0-5]\d(?![\d:])")
def verify(c, rows=None):
    """Failures: checks that do not match, and addresses, files or numbers in the text that no original holds. Author must fix the text or explain the value in `derived`."""
    import build_case
    rows = rows or hide(load(c["export"]), c.get("mask")); bad = []; n_ok = 0
    if not c.get("checks"): bad.append("checks: list the original field behind every key statement")
    for num, field, want in c.get("checks", []):
        got = rows[num - 1].get(field)
        if got is not None and (got == str(want) or (len(str(want)) > (7 if str(want).isdigit() else 3) and str(want).lower() in got.lower())): n_ok += 1
        else: bad.append(f"Alert {num} {field}: expected {want!r}, original has {(got or 'nothing')[:80]!r}")
    extra = store_text(c)
    for k, (when, _) in c.get("original", {}).items():
        if not extra or when not in extra: bad.append(f"original[{k}]: {when} is in no event-store file; name the file in `store`")
    n, more = grounded(c, extra.lower() + "\n" + "\n".join(v for r in rows for v in r.values()).lower() + "\n" + "\n".join(original_utc(r, c.get("offset", 9)) for r in rows)); return n_ok + n, bad + more + outcome_errors(c, rows) + chain_errors(c, rows) + sibling_errors(c, rows) + spread_errors(c, rows)

def grounded(c, pool):
    """Tokens in the reader's text that `pool` (all original values, lower case) does not hold."""
    import build_case
    bad = []; n_ok = 0; known = {"00:00", "24:00"} | {str(k).lower() for k in c.get("derived", {})}; seen = set()
    text = {k: v for k, v in c.items() if k not in ("alerts", "ledger", "export", "capture_dir", "checks", "derived", "logo", "labels", "attack", "file", "compare", "period", "mask", "store", "original", "outcomes", "chains", "siblings", "spread")}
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
    """[(alerts, reasons)]: one original event in several cases, also when the replay changed its ID, host or address. Give such alerts one verdict."""
    rows = [(str(p), n, r) for p in paths for n, r in enumerate(load(p), 1)]
    return [([(rows[i - 1][0], rows[i - 1][1], rows[i - 1][2]["Alert Type"]) for i in v], w) for v, w in same_event([r for _, _, r in rows]) if len({rows[i - 1][0] for i in v}) > 1]

if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 2 else ("", [])
    if cmd == "list":
        for n, r in enumerate(load(args[0]), 1): print(f"[{n}] {r['Time']} score {r['Alert Score']} {VERDICT.get(r.get('Verdict'), 'NONE')} | {r['Alert Type']} | {original_utc(r)} UTC{' (ARRIVAL)' if arrival(r) else ''} | {key_fields(r, 200)}" + "".join(f" | shown {a}, inside the alert {b} (check the store)" for a, b in original_ips(r)))
        for v, w in same_event(load(args[0])): print("NOTE one original event behind alerts", span(v), "-", ", ".join(w))
        for n, r in enumerate(load(args[0]), 1):
            if other_domains(r): print(f"NOTE alert {n}: the record also names another organization ({', '.join(other_domains(r))}); the user on screen may be a replacement. Put names of outside people in `mask`.")
        late = [n for n, r in enumerate(load(args[0]), 1) if arrival(r)]
        if late: print("NOTE network records, alerts", span(late) + ": the time printed is when the sensor record arrived, not when the traffic began. Do not order them against process or logon events by it. Find the start in the event store or in the other side's log, and give it in `original`.")
        for k, v in actor_ids(load(args[0])).items(): print(f"NOTE {k} stands for {len(v)} different account IDs")
        old = [n for n, r in enumerate(load(args[0]), 1) if replayed(r)]
        if old: print("NOTE the readable time of alerts", span(old), "is that of an earlier replay, not of the event:", "; ".join(f"{n} first stored {indexed_utc(load(args[0])[n - 1]['Original ID']) or 'unknown'}" for n in old))
        if attempts(load(args[0])): print("NOTE alerts", span(attempts(load(args[0]))), "show or claim failed logons: search the store for a later success of the same source, account and target, and record it in `outcomes`.")
        for g, ns in parents(load(args[0])).items(): print(f"NOTE alerts {span(ns)} were started by one window or script; search what else it started: event_id:1 AND event_data.ParentProcessGuid:\"{g}\", and record it in `siblings`.")
        for name, q in searches(load(args[0])): print(f"SEARCH in {name}: {q}")
        other = [n for n, r in enumerate(load(args[0]), 1) if not any(f"aella-{k}" in r.get("Original Index", "") for k, _ in STORES[:3])]
        if other: print("SEARCH for alerts", span(other), "by the vendor's own event ID, file name, command or mail ID, in the store that \"Original Index\" names (audit = Linux Events, syslog = Syslog).")
        bad = [n for n, r in enumerate(load(args[0]), 1) if MALICIOUS.search(r.get("Alert Type", ""))]
        if bad: print("NOTE alerts", span(bad), "may name an attacker's address: search Traffic for every other machine that reached it, and record it in `spread`.")
        print("NOTE the export's Stellar Uuid is often the alert's own and not the record's. A search by UUID can find a record, but finding nothing proves nothing.")
        for name, f in (("a platform total; single events not in the export", counted), ("logon success inferred by the platform, no event 4624", inferred_logon)): print("NOTE", name + ":", span([n for n, r in enumerate(load(args[0]), 1) if f(r)]) or "none")
    elif cmd == "shared":
        for v, w in shared(args): print(" = ".join(f"{pathlib.Path(p).parent.name}/{pathlib.Path(p).name}[{n}]" for p, n, _ in v), "|", v[0][2], "|", ", ".join(w))
    elif cmd == "verify":
        sys.path.insert(0, str(pathlib.Path(__file__).parent)); import build_case
        ok, bad = verify(build_case.load(args[0])); print(f"{ok} statements found in the originals, {len(bad)} failed"); [print("  FAIL", b) for b in bad]; sys.exit(bool(bad))
    else: sys.exit(__doc__)
