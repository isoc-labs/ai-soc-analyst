"""Pinned Microsoft 365 development export: retain conflicting ID variants.
No live tenant access, fabricated Alerts, confirmed compromise or blind gold.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
from pathlib import Path
from audit_cloudtrail_deletegroup import require
from build_cloudtrail_comparison import enc, loc

DIGEST = '84cadf859c9cb840d348faa598b81f8a664e0061c5854f727ff10f1540c5b4f2'
SIZE = 503182
REV = 'b9dd4333b240f17a61eebbb5dc0c1ff3c66f2237'
OPS = ('FileAccessed', 'FileDownloaded', 'FileSyncDownloadedFull', 'MIXED')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def project(path, digest, size):
    raw = path.read_bytes()
    require(len(raw) == size and sha(raw) == digest, 'source size/digest mismatch')
    groups = {}
    aliases = {k: {} for k in ('actor','object','client')}
    def alias(kind, key):
        if key is None:
            return None
        m = aliases[kind]
        return m.setdefault(key, f'{kind.upper()}-{len(m)+1:03d}')
    def pairs(xs):
        out = {}
        for k,v in xs:
            require(k not in out, 'duplicate JSON field')
            out[k] = v
        return out
    orgs = set()
    for line, data in enumerate(raw.splitlines(), 1):
        r = json.loads(data, object_pairs_hook=pairs)
        require(isinstance(r,dict) and all(isinstance(r.get(k),str) and r[k].strip() for k in
                ('Id','OrganizationId','UserId','ObjectId','CreationTime','Operation','Workload')), 'missing identity/operation')
        require(r['Workload']=='SharePoint' and type(r.get('RecordType')) is int and r['RecordType']==6 and r['Operation'] in OPS[:-1], 'foreign workload/operation')
        require('ResultStatus' not in r and 'TargetUserOrGroupName' not in r, 'outside pinned missing-result/recipient profile')
        datetime.datetime.strptime(r['CreationTime'], '%Y-%m-%dT%H:%M:%S')
        org = r['OrganizationId']; orgs.add(org)
        require(len(orgs)==1, 'mixed organizations')
        client = r.get('ClientIP')
        require(client is None or isinstance(client,str), 'client type')
        g = groups.setdefault((org,r['Id']), [])
        g.append({'line':line,'payload_sha256':sha(enc(r)), 'operation':r['Operation'],
                  'creation_time_raw':r['CreationTime'], 'actor_alias':alias('actor',(org,r['UserId'])),
                  'object_alias':alias('object',(org,r['ObjectId'])), 'client_alias':alias('client',(org,client)) if client else None})
    require(bool(groups), 'empty source')
    observations=[]; totals={k:{'rows':0,'id_groups':0,'conflicting_groups':0} for k in OPS}
    exact_excess=0; actor_conflicts=0
    for i,variants in enumerate(groups.values(),1):
        gid=f'G-{i:03d}'; ops={r['operation'] for r in variants}
        op=next(iter(ops)) if len(ops)==1 else 'MIXED'
        hashes={r['payload_sha256'] for r in variants}; conflict=len(hashes)>1
        exact_excess+=len(variants)-len(hashes)
        actor_conflicts+=len({v['actor_alias'] for v in variants})>1
        c=totals[op];c['rows']+=len(variants);c['id_groups']+=1;c['conflicting_groups']+=conflict
        observations.append({'id':'O-'+gid,'record_id':gid,'field':'O365_ID_GROUP',
          'value':{'source_sha256':digest,'operation_consensus':op,'variants':variants,'conflict':conflict},
          'unit':'source ID group, not verified unique action','entity_id':'EXPORT','coverage_id':'Q-EXPORT',
          'source_type':'EMBEDDED','original_time':None,'display_time':None,'capture_time':None,'evidence_id':None})
    inventory={'source_rows':sum(c['rows'] for c in totals.values()),'id_groups':len(groups),
               'conflicting_groups':sum(c['conflicting_groups'] for c in totals.values()),
               'exact_duplicate_rows':exact_excess,'actor_conflict_groups':actor_conflicts}
    return observations,inventory,totals

def build(path, snapshot, digest=DIGEST, size=SIZE):
    obs,inv,totals=project(path,digest,size)
    n,g,c,e,a=(inv[k] for k in ('source_rows','id_groups','conflicting_groups','exact_duplicate_rows','actor_conflict_groups'))
    cid='LAB-O365-FILE-ACTIVITY'
    l={'version':'0.4','scope_contract':'1.0','scope':{'case_id':cid,'site':'Splunk Attack Data (development export)','tenant':'Research only',
        'source_zone':'UNKNOWN','snapshot':snapshot,'data_kind':'DEMO','status':'PARTIAL','inventory_basis':'LAB_EVENT_EXPORT',
        'event_profile':'O365_FILE_ACTIVITY','expected_real_alert_count':None,'accessible_alert_ids':[],'unavailable_alert_ids':[],
        'expected_total':0,'event_inventory':inv},'entities':[{'id':'EXPORT','label':'Development export'}],
        'evidence':[],'coverage':[],'observations':obs,'claims':[],'decisions':[],'actions':[],'views':{}}
    l['coverage'].append({'id':'Q-EXPORT','source':f'Splunk Attack Data pinned {REV}, o365_sus_file_activity.log',
        'filters':f'SHA-256 {digest}; every JSONL line; group by organization and Id; retain all variants',
        'zone':'UNKNOWN','status':'PERFORMED','start':snapshot,'end':snapshot,'result_count':n,
        'limitations':'Source-file examination, not a live query. Raw CreationTime retained per variant; no inferred timezone. Aliases are local to this export. Publisher delivery and authorization not independently verified.'})
    refs=[o['id'] for o in obs]
    l['observations'].append({'id':'O-SUM','record_id':'SUMMARY','field':'O365_GROUP_SUMMARY',
        'value':{'inventory':inv,'operations':totals},'unit':'source counts','entity_id':'EXPORT',
        'coverage_id':'Q-EXPORT','source_type':'ANALYST_OBSERVATION','original_time':None,'display_time':None,
        'capture_time':None,'evidence_id':None,'derived_from':refs})
    texts={}
    def claim(k,status,t,missing=()):
        texts[k]=t
        l['claims'].append({'id':k,'entity_id':'EXPORT','status':status,'statement':t['EN'],
            'observation_ids':['O-SUM'],'contrary_ids':[],'missing':list(missing),'negative':False})
    claim('C-COUNT','OBSERVED',loc(f'{n} audit rows, {g} ID groups; {c} conflicting groups, {e} exact-duplicate excess rows.',
        f'감사 로그 {n}행, ID 그룹 {g}개. 충돌 그룹 {c}개, 완전 중복 초과 행 {e}개.'))
    claim('C-ACTOR','OBSERVED',loc(f'Actor aliases disagree in {a} groups. Do not select the first or last actor.',
        f'{a}개 그룹의 행위자가 서로 다릅니다. 첫 행이나 마지막 행으로 행위자를 확정하지 않습니다.'))
    claim('C-OPERATIONS','OBSERVED',loc(
        f"ID groups: access {totals['FileAccessed']['id_groups']}, download {totals['FileDownloaded']['id_groups']}, sync {totals['FileSyncDownloadedFull']['id_groups']}, mixed {totals['MIXED']['id_groups']}.",
        f"ID 그룹: 파일 접근 {totals['FileAccessed']['id_groups']}개, 다운로드 {totals['FileDownloaded']['id_groups']}개, 동기화 {totals['FileSyncDownloadedFull']['id_groups']}개, 혼합 {totals['MIXED']['id_groups']}개."))
    claim('C-GAP','UNKNOWN',loc('External disclosure, actual actor and authorization remain unverified. No Alert inventory supplied.',
        '외부 유출, 실제 행위자와 업무 승인 여부는 미확인입니다. Alert 목록은 제공되지 않았습니다.'),
        ['Independent scoped activity and session audit','Actual destination/recipient, transfer and authorization evidence'])
    claim('C-RESULT','OBSERVED',loc('All source rows omit ResultStatus and TargetUserOrGroupName. Missing fields do not establish success or failure.',
        '모든 원본 행에 ResultStatus 및 TargetUserOrGroupName 필드가 없습니다. 공란만으로 성공·실패를 판정하지 않습니다.'))
    claim('C-COMPARE','UNKNOWN',loc(
        'No comparable prior update supplied. Change in activity, risk or response status cannot be assessed.',
        '비교 가능한 이전 보고가 제공되지 않았습니다. 행위량·위험·대응 상태의 변화는 판단할 수 없습니다.'),
        ['Prior report or source receipt with matching scope and clock'])
    claim('C-ALTERNATIVES','UNKNOWN',loc(
        'Alternatives: approved access/download/sync or unauthorized transfer; source identity conflict can mislead attribution. Verify session, destination, recipient and business approval. Neither hypothesis is established.',
        '대안 가설: 승인된 접근·다운로드·동기화 또는 비인가 전송. 원본 식별정보 충돌은 행위자 귀속을 왜곡할 수 있습니다. 세션·목적지·수신자·업무 승인을 검증해야 하며 어느 가설도 확정되지 않았습니다.'),
        ['Authenticated actor/session and reconciled source variants','Independent destination/recipient and transfer result','Approved business activity or change record'])
    l['decisions'].append({'id':'D-CASE','scope_type':'CASE','scope_id':cid,'entity_id':'EXPORT',
        'verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'LOW','claim_ids':list(texts),
        'rationale':texts['C-GAP']['EN'],'local_effect_decision_ids':[]})
    for k,source,question in [('Q-ACTOR','Independent workload/session audit','Reconcile event variants and authenticated actor/session'),
                              ('Q-TRANSFER','Object, recipient and authorization evidence','Verify actual transfer, recipient, data sensitivity and approval')]:
        l['coverage'].append({'id':k,'source':source,'filters':question,'zone':'UNKNOWN','status':'NOT_PERFORMED',
            'result_count':None,'limitations':'Historical development export; independent authorized evidence unavailable.'})
    instruction=loc('Cloud/data owner and SOC: reconcile conflicting actor records; verify transfer and approval.',
        '클라우드·데이터 담당 및 SOC: 행위자 충돌을 대조하고 실제 전송과 승인을 확인합니다.')
    completion=loc('Record reconciled identity, object, recipient, outcome and approval or explicit gaps.',
        '행위자·객체·수신자·결과·승인을 대조하거나 증거 공백을 기록합니다.')
    escalation=loc('In operational use, escalate suspected material harm promptly; no response in this exercise.',
        '실제 운영에서 중대한 피해 의심 시 즉시 상향 보고합니다. 본 실습에서 대응 미실행.')
    l['actions']=[{'id':'A-CLOUD','priority':'P2','role_id':'CLOUD-SOC','target_id':'EXPORT',
        'reason_claim_ids':['C-ACTOR','C-GAP'],'completion_id':'CR-CLOUD','escalation_id':'ER-CLOUD',
        'completion':completion['EN'],'escalation':escalation['EN'],'state':'RECOMMENDED_NOT_EXECUTED',
        'localized':{lang:{'instruction':instruction[lang],'completion':completion[lang],'escalation':escalation[lang]} for lang in ('EN','KO')}}]
    for lang in ('EN','KO'):
        l['views'][lang]={}
        for aud in ('analyst','customer','executive'):
            ids=list(texts)
            l['views'][lang][aud]={'claim_ids':ids,'decision_ids':['D-CASE'],'action_ids':['A-CLOUD'],
                'priority_action_ids':['A-CLOUD'],'summary_claim_ids':['C-COUNT','C-ACTOR','C-GAP'],'evidence_ids':[],
                'decision_request':loc('Assign evidence review; do not declare a breach from this export.',
                    '증거 검토 담당을 지정하고 배포 로그만으로 침해를 확정하지 않습니다.')[lang],
                'claim_text':{k:texts[k][lang] for k in ids},'action_text':{'A-CLOUD':instruction[lang]}}
    return l

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    os.umask(0o077)
    l=build(a.source,datetime.datetime.now(datetime.UTC).isoformat(timespec='seconds').replace('+00:00','Z'))
    a.output.mkdir(mode=0o700,exist_ok=False);b=enc(l);(a.output/'ledger.json').write_bytes(b)
    print(json.dumps({'inventory':l['scope']['event_inventory'],'observations':len(l['observations']),
        'claims':len(l['claims']),'sha256':sha(b)}))
