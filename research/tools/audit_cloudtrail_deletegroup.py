"""Read-only audit of publisher-exported CloudTrail DeleteGroup JSONL.

No AWS calls. Never emit raw identity, account, IP, credential or event IDs.
The API result classification is not an incident verdict or independent state proof.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path

def require(ok,msg):
    if not ok:raise ValueError(msg)

def canonical(r):
    return json.dumps(r,sort_keys=True,separators=(',',':'))

def outcome(r):
    require(r.get('eventSource')=='iam.amazonaws.com' and r.get('eventName')=='DeleteGroup','foreign operation')
    code=r.get('errorCode')
    if isinstance(code,str) and code.strip():return 'REJECTED_OR_FAILED'
    if 'errorCode' in r and code is not None:return 'UNRESOLVED'
    if r.get('errorMessage'):return 'UNRESOLVED'
    # Null response is legitimate for DeleteGroup; absent error is not state proof.
    if 'responseElements' in r and r['responseElements'] is None and r.get('requestID') and isinstance(r.get('requestParameters'),dict) and r['requestParameters'].get('groupName'):
        return 'NO_ERROR_RECORDED'
    return 'UNRESOLVED'

def scan(path,expected_sha,expected_size):
    raw=path.read_bytes()
    require(len(raw)==expected_size and hashlib.sha256(raw).hexdigest()==expected_sha,'file integrity mismatch')
    rows=[json.loads(x) for x in raw.splitlines() if x.strip()]
    require(rows,'empty export')
    groups=collections.defaultdict(list)
    for r in rows:
        require(isinstance(r,dict) and isinstance(r.get('eventID'),str) and bool(r['eventID'].strip()),'event ID missing')
        outcome(r);groups[r['eventID']].append(r)
    require(all(len({canonical(r) for r in g})==1 for g in groups.values()),'conflicting event ID payloads')
    unique=[g[0] for g in groups.values()]
    targets=set();principals=set();request_ids=set();missing_target=0
    for r in unique:
        target=(r.get('requestParameters') or {}).get('groupName')
        account=r.get('recipientAccountId')
        if target and account:targets.add((account,target))
        else:missing_target+=1
        identity=r.get('userIdentity') or {}
        if identity.get('accountId') and identity.get('principalId'):
            principals.add((identity['accountId'],identity['principalId']))
        if r.get('requestID'):request_ids.add(r['requestID'])
    result={'rows':len(rows),'unique_event_ids':len(unique),'duplicate_rows':len(rows)-len(unique),
        'api_results':dict(collections.Counter(outcome(r) for r in unique)),
        'error_codes':dict(collections.Counter(r.get('errorCode') or 'ABSENT_OR_NULL' for r in unique)),
        'null_response_elements':sum('responseElements' in r and r['responseElements'] is None for r in unique),
        'distinct_scoped_targets':len(targets),'missing_target_records':missing_target,
        'distinct_scoped_principals':len(principals),'distinct_request_ids':len(request_ids),
        'missing_request_ids':sum(not r.get('requestID') for r in unique),
        'independent_resource_state_verified':False,'incident_verdict':'INCONCLUSIVE','source_sha256':expected_sha,'bytes':expected_size}
    return result,{'event':set(groups),'request':request_ids,'target':targets,'principal':principals}

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    cases=[('failure','3dae36751402bc19f86cecfac3f622ac41ef6d4c4ede6f334e3b7fbcde35a991',47083),
           ('successful','6f526a69b82e0d53ef733e79f44e6422bd599af51d2f31896b853ded069c3396',77518)]
    result={};ids=[]
    for name,digest,size in cases:
        stat,keys=scan(a.directory/f'aws_iam_{name}_group_deletion.json',digest,size);result[name]=stat;ids.append(keys)
    result['cross_export_overlap']={k:len(ids[0][k]&ids[1][k]) for k in ids[0]}
    result['qualified_heldout']=0
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
