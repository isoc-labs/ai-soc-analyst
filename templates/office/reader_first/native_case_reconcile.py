"""Reconcile a case CSV with exact native inventory and alert-detail artifacts.
This checks observed source fields, never a malicious verdict or completeness.
Keep input files private, with original receipt bytes verified before use.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path

FIELDS = (
    ("Source IP", "srcip"), ("Destination IP", "dstip"),
    ("Source Port", "srcport"), ("Destination Port", "dstport"),
    ("Login Result", "login_result"), ("IDS Signature", "ids.signature"),
    ("Ids Action", "ids.action"), ("Source Reputation", "srcip_reputation"),
    ("Protocol", "proto_name"),
    ("Computer Name", "computer_name"), ("Host IP", "hostip"),
    ("Program Name", "program_name"), ("File Name", "file.name"),
    ("Username", "username"), ("Sentinelone Id", "sentinelone_id"),
    ("Sentinelone Threatinfo Threatid", "sentinelone.threatInfo.threatId"),
    ("Sentinelone Threatinfo Classification", "sentinelone.threatInfo.classification"),
    ("Sentinelone Threatinfo Confidencelevel", "sentinelone.threatInfo.confidenceLevel"),
    ("Sentinelone Threatinfo Mitigationstatus", "sentinelone.threatInfo.mitigationStatus"),
    ("Sentinelone Threatinfo Analystverdict", "sentinelone.threatInfo.analystVerdict"),
    ("Sentinelone Threatinfo Incidentstatus", "sentinelone.threatInfo.incidentStatus"),
    ("Sentinelone Threatinfo Threatname", "sentinelone.threatInfo.threatName"),
    ("Sentinelone Threatinfo Sha256", "sentinelone.threatInfo.sha256"),
    ("Sentinelone Threatinfo Originatorprocess", "sentinelone.threatInfo.originatorProcess"),
)

def get_field(row, path):
    for part in path.split("."):
        if not isinstance(row, dict) or part not in row:
            return None
        row = row[part]
    return row

def require(ok, why):
    if not ok:
        raise ValueError(why)

def reconcile(csv_path, inventory_path, manifest_path, expected_tenant, offset=9):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        reader=csv.DictReader(f)
        required={"Stellar Uuid","Stellar Index Id","Tenant ID","Original ID","Original Index","Timestamp Utc"}
        require(required.issubset(reader.fieldnames or []),"missing CSV identity columns")
        rows=list(reader)
    manifest_path=Path(manifest_path)
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    inv_raw=Path(inventory_path).read_bytes()
    inv=json.loads(inv_raw)
    inventory_receipt_verified=False
    if inv.get("format")=="reach-native-soc-report-v1":
        require(inv.get("operation")=="internal.soc.selected_case_inventory","wrong inventory operation")
        require(hashlib.sha256(inv_raw).hexdigest()==manifest.get("inventory_sha256"),"inventory receipt digest mismatch")
        par=inv["parameters"]
        require(par.get("selected_tenant_id")==expected_tenant,"inventory receipt tenant mismatch")
        require(par.get("id")==inv["result"]["data"].get("id"),"inventory receipt case mismatch")
        inv=inv["result"]
        inventory_receipt_verified=True
    require(inv.get("status")=="OK","native inventory not OK")
    info=inv["data"]
    require(info.get("selected_tenant_id")==expected_tenant,"inventory tenant mismatch")
    ids=[(a["id"],a["index"]) for p in info["pages"] for a in p["associated_alerts"]]
    require(len(ids)==len(set(ids)),"duplicate inventory alert identity")
    require(all(a.get("tenantid")==expected_tenant for p in info["pages"] for a in p["associated_alerts"]),"inventory association tenant mismatch")
    by_csv={(r["Stellar Uuid"],r["Stellar Index Id"]):r for r in rows}
    require(len(rows)==len(by_csv),"duplicate CSV alert identity")
    require(all(r["Tenant ID"]==expected_tenant for r in rows),"CSV tenant mismatch")
    details={}
    for receipt in manifest["receipts"]:
        name=receipt["file"]
        require(Path(name).name==name and name not in ("",".",".."),"receipt path must be local basename")
        f=manifest_path.parent/name
        require(f.is_file() and not f.is_symlink(),"missing or non-regular receipt")
        raw=f.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==receipt["sha256"],"receipt digest mismatch")
        if "bytes" in receipt: require(len(raw)==receipt["bytes"],"receipt size mismatch")
        doc=json.loads(raw)
        require(doc.get("format")=="reach-native-soc-report-v1","wrong receipt format")
        require(doc.get("operation")=="internal.soc.selected_alert","wrong operation")
        par=doc["parameters"]; ref=(par["id"],par["index"])
        require(ref not in details,"duplicate alert receipt")
        require(par.get("selected_tenant_id")==expected_tenant,"receipt tenant mismatch")
        require(par.get("include_source") is True,"receipt did not request original source")
        result=doc["result"]
        require(result.get("status")=="OK","alert detail not OK")
        d=result["data"]
        require((d["id"],d["index"])==ref and d.get("selected_tenant_id")==expected_tenant,"detail target mismatch")
        details[ref]=d
    require(set(details).issubset(set(ids)),"unassociated alert receipt")
    results=[];orig=set();checked=0
    for ref in sorted(set(ids)|set(by_csv)):
        r=by_csv.get(ref);d=details.get(ref)
        entry={"alert_id":ref[0],"alert_index":ref[1],"fields_checked":[],"conflicts":[],"unprojected_fields":[],"unverified_alert_fields":[],"normalizations":[]}
        if r is None or d is None:
            entry["status"]="missing_csv" if r is None else "missing_detail"
        elif ref not in set(ids):
            entry["status"]="not_in_inventory"
        else:
            e=d.get("original_event") or {}
            key=(e.get("id"),e.get("index"))
            if e.get("state")!="read" or not isinstance(e.get("source"),dict):
                entry["status"]="source_unavailable"
            else:
                o=e["source"]
                require(e.get("tenantid")==expected_tenant and o.get("tenantid")==expected_tenant,"original tenant mismatch")
                csv_original_id=r["Original ID"]
                # The DP CSV protects a leading '-' ID with literal outer quotes.
                # Remove only this observed export escape, only if the native alert
                # reference independently identifies the same original record.
                native_id=e.get("id")
                ref_source=d.get("source") or {}
                if (isinstance(native_id,str) and native_id.startswith("-")
                        and all(ch.isalnum() or ch in "-_+=/" for ch in native_id)
                        and csv_original_id=='"'+native_id+'"'
                        and ref_source.get("orig_id")==native_id
                        and ref_source.get("orig_index")==e.get("index")):
                    csv_original_id=native_id
                    entry["normalizations"].append("csv_safe_quoted_identifier")
                if key!=(csv_original_id,r["Original Index"]):
                    entry["conflicts"].append("original_identity")
                else:
                    orig.add(key)
                for column,field in FIELDS:
                    v=get_field(o,field)
                    if column not in r or r[column]=="":
                        if v not in (None,""):entry["unprojected_fields"].append(column)
                        continue
                    if v in (None,""):
                        entry["unverified_alert_fields"].append(column)
                        continue
                    entry["fields_checked"].append(column)
                    if r[column]!=str(v):
                        # Observed DP export display label. Accept only the exact pair
                        # when both native alert and source independently agree on
                        # the raw label and the alert references this original.
                        display_brute_forcer=(
                            column=="Source Reputation" and r[column]=="Brute Forcer"
                            and v=="Brute_Forcer"
                            and get_field(ref_source,field)==v
                            and ref_source.get("orig_id")==native_id
                            and ref_source.get("orig_index")==e.get("index")
                            and key==(csv_original_id,r["Original Index"]))
                        if display_brute_forcer:
                            entry["normalizations"].append("dp_csv_reputation_display_brute_forcer")
                        else:
                            entry["conflicts"].append(column)
                if o.get("timestamp") is not None and r["Timestamp Utc"]:
                    entry["fields_checked"].append("Timestamp Utc")
                    stamp=dt.datetime.fromtimestamp(o["timestamp"]/1000,dt.timezone(dt.timedelta(hours=offset))).strftime("%Y-%m-%d %H:%M:%S")
                    if stamp!=r["Timestamp Utc"]:entry["conflicts"].append("Timestamp Utc")
                checked+=len(entry["fields_checked"])
                entry["status"]="field_conflict" if entry["conflicts"] else ("field_gap" if entry["unverified_alert_fields"] else ("field_matched" if any(k!="Timestamp Utc" for k in entry["fields_checked"]) else "id_only"))
        results.append(entry)
    counts={s:sum(x["status"]==s for x in results) for s in sorted({x["status"] for x in results})}
    snapshot_matched=(len(ids)==info.get("reported_alert_count")==len(rows)==len(details) and set(ids)==set(by_csv)==set(details))
    return {"status":"OBSERVED_FIELDS_MATCHED" if snapshot_matched and counts.get("field_matched",0)==len(rows) and rows else "PARTIAL",
            "association_count_matched":snapshot_matched,"inventory_receipt_verified":inventory_receipt_verified,"upstream_completeness":"unverified","alert_rows":len(rows),
            "inventory_alerts":len(ids),"receipts":len(details),"distinct_originals":len(orig),
            "field_checks":checked,"unverified_alert_fields":sum(len(v["unverified_alert_fields"]) for v in results),"counts":counts,"details":results,"independent_verdict_verified":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("csv");p.add_argument("inventory");p.add_argument("manifest")
    p.add_argument("--tenant",required=True);p.add_argument("--offset",type=int,default=9);p.add_argument("--output")
    a=p.parse_args()
    report=reconcile(a.csv,a.inventory,a.manifest,a.tenant,a.offset)
    if a.output:
        Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},ensure_ascii=False))
    return 0 if report["status"]=="OBSERVED_FIELDS_MATCHED" else 2
if __name__=="__main__":
    raise SystemExit(main())
