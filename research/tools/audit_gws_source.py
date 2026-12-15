"""Audit published Google Workspace exports; output aggregates only, never identity values."""
import argparse, collections as C, hashlib, json
from pathlib import Path
from datetime import datetime

FILES=('admin','calendar','drive','groups_enterprise','login','token','user_accounts')

def encoded(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))

def key(row):
    i=row['id']
    k=tuple(i[n] for n in ('customerId','applicationName','time','uniqueQualifier'))
    if not all(isinstance(v,str) and v.strip() for v in k):raise ValueError('Missing or invalid scoped identity')
    stamp(k[2])
    return k

def stamp(value):
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.utcoffset() is None:raise ValueError('Missing event timezone')
    return t

def params(event):
    return {p['name']:p for p in event.get('parameters',[])}

def audit(root):
    rows=[]; inventory={}
    for app in FILES:
        p=root/(app+'.json'); raw=p.read_bytes()
        activities=json.loads(raw)['activities']
        if not isinstance(activities,list):raise ValueError('Invalid activities container')
        if any(key(r)[1]!=app or not isinstance(r['events'],list) or not r['events'] for r in activities):
            raise ValueError('Source application or event array mismatch')
        rows.extend(activities)
        inventory[app]={'sha256':hashlib.sha256(raw).hexdigest(),'activities':len(activities),
            'event_elements':sum(len(r['events']) for r in activities),
            'multi_event_rows':sum(len(r['events'])>1 for r in activities)}
    scoped=C.defaultdict(list); cross=C.defaultdict(list)
    for r in rows:
        k=key(r);scoped[k].append(r);cross[(k[0],k[2],k[3])].append(r)
    repeated=[v for v in scoped.values() if len(v)>1]
    cross_app=[v for v in cross.values() if len({key(r)[1] for r in v})>1]
    matching=[v for v in cross_app if all(r.get('actor') for r in v) and len({encoded([r.get('actor'),r['events']]) for r in v})==1]
    login=[(r,e) for r in rows if key(r)[1]=='login' for e in r['events']]
    drive=[(r,e) for r in rows if key(r)[1]=='drive' for e in r['events']]
    operations=lambda items:dict(sorted(C.Counter(e['name'] for _,e in items).items()))
    paired_login=0
    for v in repeated:
        if key(v[0])[1]=='login' and len(v)==2:
            names={e['name'] for r in v for e in r['events']}
            if names in ({'login_success','login_verification'},{'login_success','login_challenge'}) and all(r.get('actor') for r in v) and len({encoded(r.get('actor')) for r in v})==1:paired_login+=1
    downloads=[]
    for r,e in drive:
        if e['name']!='download':continue
        p=params(e); doc=p.get('doc_id',{}).get('value')
        matches=[(a,b) for a,b in drive if doc and key(a)[0]==key(r)[0] and
                 params(b).get('doc_id',{}).get('value')==doc and
                 b['name'] in ('change_document_visibility','change_document_access_scope')]
        downloads.append({'matching_change_elements':len(matches),
            'matching_change_activity_keys':len({key(a) for a,b in matches}),
            'earlier_same_actor_change_elements':sum(stamp(key(a)[2])<stamp(key(r)[2]) and bool(r.get('actor')) and a.get('actor')==r.get('actor') for a,b in matches),
            'download_ip_present':bool(r.get('ipAddress')),
            'size_field_present':any(n in p for n in ('size','file_size','bytes_transferred','file_size_bytes'))})
    return {'files':inventory,'activity_rows':len(rows),'event_elements':sum(len(r['events']) for r in rows),
        'customer_groups':len({key(r)[0] for r in rows}),'scoped_identity_groups':len(scoped),
        'repeated_scoped_groups':len(repeated),'nonidentical_scoped_groups':sum(len({encoded(r) for r in v})>1 for v in repeated),
        'login_success_challenge_pairs':paired_login,'cross_app_candidate_groups':len(cross_app),
        'cross_app_matching_actor_event_groups':len(matching),
        'cross_app_matching_operation_names':dict(sorted(C.Counter(e['name'] for v in matching for e in v[0]['events']).items())),
        'login_operations':operations(login),'drive_operations':operations(drive),
        'suspicious_success_flags':dict(sorted(C.Counter(str(params(e).get('is_suspicious',{}).get('boolValue')) for r,e in login if e['name']=='login_success').items())),
        'token_operations':operations([(r,e) for r in rows if key(r)[1]=='token' for e in r['events']]),
        'download_contrasts':downloads}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
    print(json.dumps(audit(p.parse_args().root),indent=2,sort_keys=True))
