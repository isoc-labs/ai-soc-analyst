"""Private development-only CloudTrail API outcome contrast.
No live AWS actions, no fabricated alert, no incident or independent state proof.
Source-format publisher export is EMBEDDED, not independently authenticated ORIGINAL.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
from pathlib import Path
from audit_cloudtrail_deletegroup import scan, outcome, canonical, require

SOURCES=[
 ('failure','3dae36751402bc19f86cecfac3f622ac41ef6d4c4ede6f334e3b7fbcde35a991',47083,'G-FAIL'),
 ('successful','6f526a69b82e0d53ef733e79f44e6422bd599af51d2f31896b853ded069c3396',77518,'G-NOERR')]
REV='b9dd4333b240f17a61eebbb5dc0c1ff3c66f2237'
def enc(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def loc(en,ko):return {'EN':en,'KO':ko}
def read_group(path,digest,size,gid,expected_result):
    stats,_=scan(path,digest,size)
    raw=path.read_bytes()
    require(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,'source changed')
    groups=collections.defaultdict(list)
    for i,line in enumerate(raw.splitlines(),1):
        if line.strip():
            r=json.loads(line);groups[r['eventID']].append((i,r))
    result=[];aliases={k:{} for k in ('target','principal','request')}
    def alias(kind,key):
        if key is None:return None
        d=aliases[kind]
        if key not in d:d[key]=f'{gid}-{kind.upper()}-{len(d)+1:03d}'
        return d[key]
    for i,(event_id,group) in enumerate(groups.items(),1):
        r=group[0][1]
        require(all(canonical(x)==canonical(r) for _,x in group),'conflicting duplicates')
        require(outcome(r)==expected_result,'unexpected operation result in cohort')
        ts=r['eventTime'];require(isinstance(ts,str) and ts.endswith('Z'),'source timestamp')
        datetime.datetime.fromisoformat(ts.replace('Z','+00:00'))
        target=(r.get('requestParameters') or {}).get('groupName')
        acct=r.get('recipientAccountId')
        ident=r.get('userIdentity') or {}
        ref=f'{gid}-E{i:03d}'
        v={'source_sha256':digest,'source_lines':[n for n,_ in group],
           'event_source':r['eventSource'],'event_name':r['eventName'],
           'api_result':outcome(r),'error_code':r.get('errorCode') or None,
           'response_elements_null':'responseElements' in r and r['responseElements'] is None,
           'target_alias':alias('target',(acct,target) if acct and target else None),
           'principal_alias':alias('principal',(ident['accountId'],ident['principalId']) if ident.get('accountId') and ident.get('principalId') else None),
           'request_alias':alias('request',r.get('requestID'))}
        result.append({'id':'O-'+ref,'record_id':ref,'field':'CLOUDTRAIL_DELETEGROUP','value':v,'unit':'unique event','entity_id':gid,'coverage_id':'Q-'+gid,'source_type':'EMBEDDED','original_time':ts,'display_time':None,'capture_time':None,'evidence_id':None})
    require(len(result)==stats['unique_event_ids'] and sum(len(x['value']['source_lines']) for x in result)==stats['rows'],'group accounting')
    return result,stats

def build(directory,snapshot):
    cid='LAB-CLOUDTRAIL-COMPARISON'
    l={'version':'0.4','scope_contract':'1.0','scope':{'case_id':cid,'site':'Splunk Attack Data (lab export)','tenant':'Research only','source_zone':'UTC','snapshot':snapshot,'data_kind':'DEMO','status':'PARTIAL','inventory_basis':'LAB_EVENT_EXPORT','expected_real_alert_count':None,'accessible_alert_ids':[],'unavailable_alert_ids':[],'expected_total':0,'event_inventory':{}},'entities':[{'id':'COMPARISON','label':'Development comparison, not a customer case'}],'evidence':[],'coverage':[],'observations':[],'claims':[],'decisions':[],'actions':[],'views':{}}
    texts={}; summaries=[];counts=collections.Counter()
    def claim(id,gid,status,t,refs,missing):
        l['claims'].append({'id':id,'entity_id':gid,'status':status,'statement':t['EN'],'observation_ids':refs,'contrary_ids':[],'missing':missing,'negative':False})
        texts[id]=t
    for name,digest,size,gid in SOURCES:
        typ='REJECTED_OR_FAILED' if name=='failure' else 'NO_ERROR_RECORDED'
        path=directory/f'aws_iam_{name}_group_deletion.json';events,stats=read_group(path,digest,size,gid,typ)
        refs=[e['id'] for e in events]
        l['entities'].append({'id':gid,'label':('Explicit error cohort' if name=='failure' else 'No recorded error cohort')})
        l['coverage'].append({'id':'Q-'+gid,'source':f'Splunk Attack Data pinned {REV}: {path.name}','filters':'SHA-256 '+digest+'; all nonblank JSONL source rows; deduplicate identical event ID/body','zone':'UTC','status':'PERFORMED','start':snapshot,'end':snapshot,'result_count':stats['rows'],'limitations':'Publisher-exported lab records, source times retained. Not authenticated AWS delivery or a live resource-state query.'})
        l['observations'].extend(events)
        val={'source_rows':stats['rows'],'unique_events':stats['unique_event_ids'],'duplicate_rows':stats['duplicate_rows'],'api_result':typ,'error_codes':stats['error_codes'],'null_response_elements':stats['null_response_elements'],'missing_target_records':stats['missing_target_records']}
        sid='O-SUM-'+gid
        l['observations'].append({'id':sid,'record_id':'SUMMARY-'+gid,'field':'API_RESULT_SUMMARY','value':val,'unit':'cohort counts','entity_id':gid,'coverage_id':'Q-'+gid,'source_type':'ANALYST_OBSERVATION','original_time':None,'display_time':None,'capture_time':None,'evidence_id':None,'derived_from':refs})
        counts.update({k:val[k] for k in ('source_rows','unique_events','duplicate_rows')})
        if name=='failure':
            t=loc(f"{val['unique_events']} explicit failures/rejections: {val['error_codes']['NoSuchEntityException']} missing group, {val['error_codes']['DeleteConflictException']} conflict, {val['error_codes']['AccessDenied']} denied.",f"명시적 실패·거부 {val['unique_events']}건: 그룹 없음 {val['error_codes']['NoSuchEntityException']}, 삭제 충돌 {val['error_codes']['DeleteConflictException']}, 접근 거부 {val['error_codes']['AccessDenied']}.")
            g=loc('These recorded requests failed or were rejected. Missing group does not prove who deleted it; one target is missing. Approval and actual prior/current state unknown.','기록된 요청은 실패 또는 거부. 그룹 없음은 삭제 주체를 증명하지 않으며 대상 미기록 1건. 승인 및 실제 전후 상태 미확인.')
        else:
            t=loc(f"{val['unique_events']} events with no recorded error; {val['duplicate_rows']} repeated rows excluded from unique count.",f"오류 기록 없는 이벤트 {val['unique_events']}건; 중복 행 {val['duplicate_rows']}개는 고유 건수에서 제외.")
            g=loc('No recorded error is consistent with a successful API response; independent resource state and authorization are missing. No confirmed unauthorized deletion.','오류 기록 없음은 API 성공 응답과 일치하나 독립 자원 상태 및 승인 증거 없음. 비인가 삭제 확정 불가.')
        c='C-API-'+gid;gap='C-GAP-'+gid
        claim(c,gid,'OBSERVED',t,[sid],[])
        claim(gap,gid,'UNKNOWN',g,[sid],['Independent account-scoped IAM state or subsequent audit','Approved change and principal/session context'])
        l['decisions'].append({'id':'D-'+gid,'scope_type':'ENTITY_ACTION','scope_id':gid,'entity_id':gid,'verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'LOW','claim_ids':[c,gap],'rationale':g['EN'],'api_result_summary_id':sid})
        summaries.append(sid)
    l['scope']['event_inventory']=dict(counts)
    claim('C-NULL','COMPARISON','OBSERVED',loc(f"All {counts['unique_events']} unique events have null responseElements; this field alone cannot distinguish results.",f"고유 이벤트 {counts['unique_events']}건 모두 responseElements=null. 이 필드만으로 결과 구별 불가."),summaries,[])
    gap=loc('Neither cohort establishes unauthorized activity, verified deletion or compromise. Separate API result, resource state, authorization and security impact.','두 집단 모두 비인가 행위·검증된 삭제·침해를 입증하지 못함. API 결과, 자원 상태, 승인 여부, 보안 영향을 분리 판단.')
    claim('C-CASE-GAP','COMPARISON','UNKNOWN',gap,summaries,['Independent resource-state evidence','Authorized change and actor/session evidence','Downstream access/availability evidence'])
    l['decisions'].append({'id':'D-CASE','scope_type':'CASE','scope_id':cid,'entity_id':'COMPARISON','verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'LOW','claim_ids':['C-NULL','C-CASE-GAP','C-API-G-FAIL','C-API-G-NOERR'],'rationale':gap['EN'],'local_effect_decision_ids':[]})
    for id,source,question in [('Q-STATE','Independent IAM state / subsequent audit','IAM owner: actual account/group state, deletion and downstream access effect'),('Q-APPROVAL','Approved change and authentication audit','IAM/SOC: actual principal, session, ticket and authorization')]:
        l['coverage'].append({'id':id,'source':source,'filters':question,'zone':'UNKNOWN','status':'NOT_PERFORMED','result_count':None,'limitations':'Historical lab export; no authorized live resource query. Independent corroboration absent.'})
    instruction=loc('IAM owner with SOC: verify account-scoped state, change approval and downstream access before classifying unauthorized activity.','IAM 담당 및 SOC: 계정별 상태·변경 승인·후속 접근을 확인한 뒤 비인가 여부 재판정.')
    completion=loc('Reconcile target, API result, independent state and approval; preserve explicit unknowns.','대상·API 결과·독립 상태·승인 근거를 대조하고 미확인 사항 명시.')
    escalation=loc('Escalate only when unauthorized change or adverse effect is corroborated; no live action in this study.','비인가 변경 또는 악영향이 교차 확인되면 에스컬레이션. 이 연구에서는 실제 조치 미실행.')
    a={'id':'A-IAM','priority':'P2','role_id':'IAM','target_id':'COMPARISON','reason_claim_ids':['C-CASE-GAP'],'completion_id':'CR-IAM','escalation_id':'ER-IAM','completion':completion['EN'],'escalation':escalation['EN'],'state':'RECOMMENDED_NOT_EXECUTED','localized':{lang:{'instruction':instruction[lang],'completion':completion[lang],'escalation':escalation[lang]} for lang in ('EN','KO')}}
    l['actions']=[a]
    summary_claims=['C-API-G-FAIL','C-API-G-NOERR','C-CASE-GAP']
    for lang in ('EN','KO'):
        l['views'][lang]={}
        for audience in ('analyst','customer','executive'):
            ids=list(texts) if audience=='analyst' else summary_claims+['C-NULL']
            l['views'][lang][audience]={'claim_ids':ids,'decision_ids':[d['id'] for d in l['decisions']],'action_ids':['A-IAM'],'priority_action_ids':['A-IAM'],'summary_claim_ids':summary_claims,'evidence_ids':[],'decision_request':('Assign IAM and SOC to verify original state and approval.' if lang=='EN' else 'IAM 및 SOC 담당자 지정: 실제 상태와 승인 근거 검증.'),'claim_text':{c:texts[c][lang] for c in ids},'action_text':{'A-IAM':instruction[lang]}}
    require(dict(counts)=={'source_rows':143,'unique_events':135,'duplicate_rows':8},'unexpected pinned inventory')
    return l

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    os.umask(0o077)
    l=build(a.source,datetime.datetime.now(datetime.UTC).isoformat(timespec='seconds').replace('+00:00','Z'))
    a.output.mkdir(mode=0o700,exist_ok=False)
    b=enc(l);(a.output/'ledger.json').write_bytes(b)
    print(json.dumps({'inventory':l['scope']['event_inventory'],'observations':len(l['observations']),'claims':len(l['claims']),'decisions':len(l['decisions']),'sha256':hashlib.sha256(b).hexdigest()}))
