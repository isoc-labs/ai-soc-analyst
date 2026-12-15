"""Build a bounded comparative report from the verified selected source receipt.
No incident labels, customer identities, original screenshots or real Alert inventory.
"""
import argparse, hashlib, json, datetime
from pathlib import Path
RECEIPT_SHA='c9ac2873a0d4add3d05db9388873d9c6c99d445411403bd17a5d1d1b7dba900a'

def build(receipt,snapshot):
    raw=receipt.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RECEIPT_SHA:raise ValueError('Unverified selected receipt')
    x=json.loads(raw); cid='LAB-GWS-AUDIT-COMPARISON'; entity='EXPORT'
    l={'version':'0.4','scope_contract':'1.0','scope':{'case_id':cid,'site':'Invictus IR public Workspace export','tenant':'Development study only','source_zone':'UTC','snapshot':snapshot,'data_kind':'UNKNOWN','status':'PARTIAL','inventory_basis':'PUBLISHED_EXPORT','expected_real_alert_count':None,'expected_total':0,'accessible_alert_ids':[],'unavailable_alert_ids':[]},'entities':[{'id':entity,'label':'Workspace published export'}],'evidence':[],'coverage':[],'observations':[],'claims':[],'decisions':[],'actions':[],'views':{}}
    def cov(id,source,filters,count,limits):
        l['coverage'].append(dict(id=id,source=source,filters=filters,zone='UTC',status='PERFORMED',start=snapshot,end=snapshot,result_count=count,limitations=limits))
    cov('Q-FULL','Pinned seven-file public export',f"Revision {x['revision']}; all activities arrays parsed",x['inventory']['activity_rows'],'Source-file examination; 2022 historical events, not a live query or complete incident inventory. No independent business authorization or case labels.')
    cov('Q-SELECT','Selected source element receipt',f'SHA256 {RECEIPT_SHA}; 1-based activity and event positions',len(x['events']),'Purposive comparisons; not random sample, independent ground truth or complete events per incident. Aliases preserve selected scoped equality only.')
    def obs(id,record,field,value,q,typ,t=None):
        l['observations'].append(dict(id=id,record_id=record,entity_id=entity,field=field,value=value,unit='Published audit record or bounded source summary',coverage_id=q,source_type=typ,original_time=t,display_time=None,capture_time=None,evidence_id=None))
    obs('O-SCOPE','SOURCE-MANIFEST','Published export inventory',{'revision':x['revision'],'source_sha256':x['source_sha256'],'counts':x['inventory'],'selected_elements':len(x['events'])},'Q-FULL','ANALYST_OBSERVATION')
    groups={}
    for i,e in enumerate(x['events'],1):
        oid=f'O-{i:02d}';groups.setdefault(e['group'],[]).append(oid)
        loc=f"{e['app']}.json:{e['row']}:{e['element']}"
        obs(oid,loc,e['operation'],e,'Q-SELECT','EMBEDDED',e['time'])
    texts={}
    def claim(id,status,en,ko,refs,missing=()):
        texts[id]={'EN':en,'KO':ko}
        l['claims'].append(dict(id=id,entity_id=entity,status=status,statement=en,observation_ids=refs,contrary_ids=[],missing=list(missing),negative=False))
    claim('C-SCOPE','OBSERVED','Historical export: 9,993 activity rows, 10,039 event elements, 9,981 scoped identity groups; 15 elements selected. No Alert inventory supplied.','과거 공개 로그 9,993행, 이벤트 요소 10,039개, 식별자 그룹 9,981개 중 15개 요소를 비교했습니다. Alert 목록은 제공되지 않았습니다.',['O-SCOPE'])
    claim('C-LOGIN','OBSERVED','Two login pairs: A1 has a suspicious success and passed challenge; A2 has a non-suspicious success and passed second-factor verification. Neither flag nor verification proves authorization.','A1은 의심 표시가 있는 로그인 성공과 챌린지 통과, A2는 의심 표시가 없는 로그인 성공과 2차 인증 통과가 관측됐습니다. 업무 승인 여부는 별개입니다.',groups['L-SUSPECT']+groups['L-CONTRAST'])
    claim('C-FORWARD','OBSERVED','Three matched forwarding configurations for A3 appear in two audit applications (six records). This is possible overlapping projection, not six deliveries.','A3의 외부 전달 설정 3개 그룹이 두 감사 로그에 나타납니다(6개 기록). 중복 표현 가능성이 있으며 실제 메일 전달 6건을 의미하지 않습니다.',groups['F1']+groups['F2']+groups['F3'])
    claim('C-DRIVE','OBSERVED','A2 changed D1 from private to people with link: two elements under one activity, followed by a separate download. No recognized size field in the download.','A2가 D1의 공개 범위를 비공개에서 링크 보유자로 변경했습니다(한 활동의 두 요소). 이후 별도 다운로드가 관측됐으나 크기 필드는 확인되지 않았습니다.',groups['D-ACL']+groups['D-DOWNLOAD'])
    claim('C-TOKEN','OBSERVED','The selected OAuth authorization and revocation concern A1 but different client aliases C1 and C2. They do not prove reversal of the same grant or actual API use.','선택한 OAuth 승인·취소는 A1의 기록이나 클라이언트 C1과 C2가 다릅니다. 같은 권한의 취소나 실제 API 사용을 입증하지 않습니다.',groups['T-AUTH']+groups['T-REVOKE'])
    claim('C-RELATION','UNKNOWN','Login, forwarding, Drive and OAuth comparisons do not establish one incident chain. Shared actor aliases alone do not establish session linkage or causality.','로그인·전달 설정·Drive·OAuth가 하나의 침해 과정이라는 근거는 없습니다. 동일 행위자 별칭만으로 세션 연결과 인과관계를 확정할 수 없습니다.',groups['L-SUSPECT']+groups['L-CONTRAST']+groups['F1']+groups['D-ACL']+groups['D-DOWNLOAD']+groups['T-AUTH'],['Exact session and authorized activity linkage'])
    claim('C-GAP','UNKNOWN','Observed authentication, configuration changes and download do not establish unauthorized disclosure or compromise. Actual impact and approval remain unverified.','인증, 설정 변경, 다운로드가 관측됐지만 비인가 유출이나 침해는 확정되지 않았습니다. 실제 영향과 승인 여부는 미확인입니다.',groups['L-SUSPECT']+groups['F1']+groups['D-DOWNLOAD']+groups['T-AUTH'],['Independent session, approval, message delivery and recipient/access evidence','Data sensitivity and actual transfer result'])
    claim('C-COMPARE','UNKNOWN','Approved collaboration or access and unauthorized activity remain alternatives. No comparable incident baseline or independent gold label was supplied.','승인된 협업·접근과 비인가 행위 가능성을 모두 검토해야 합니다. 비교 가능한 사고 기준선이나 독립 정답은 제공되지 않았습니다.',['O-SCOPE']+groups['L-CONTRAST']+groups['D-DOWNLOAD'],['Business owner confirmation and independent incident adjudication'])
    l['decisions']=[dict(id='D-CASE',scope_type='CASE',scope_id=cid,entity_id=entity,verdict='INCONCLUSIVE',outcome='UNKNOWN',confidence='LOW',claim_ids=list(texts),rationale=texts['C-GAP']['EN'],local_effect_decision_ids=[])]
    for q,source,f in [('Q-IDENTITY','Independent identity/session audit','Reconcile authentication and grant identity'),('Q-DATA','Independent message and workload audit','Verify configured destination, actual delivery/access, approval and impact')]:
        l['coverage'].append(dict(id=q,source=source,filters=f,zone='UNKNOWN',status='NOT_PERFORMED',result_count=None,limitations='Historical published source only; no authorized live customer investigation.'))
    def action(id,role,priority,reasons,en,ko,ce,ck,ee,ek):
        l['actions'].append(dict(id=id,role_id=role,priority=priority,target_id=entity,reason_claim_ids=reasons,completion_id='CR-'+id,escalation_id='ER-'+id,completion=ce,escalation=ee,state='RECOMMENDED_NOT_EXECUTED',localized={'EN':dict(instruction=en,completion=ce,escalation=ee),'KO':dict(instruction=ko,completion=ck,escalation=ek)}))
    action('A-IDENTITY','SOC-IDENTITY','P2',['C-LOGIN','C-TOKEN','C-RELATION','C-GAP'],'Verify actor/session, grant client and approved purpose.','행위자·세션·클라이언트 권한과 승인 목적을 대조합니다.','Record exact linked sessions and grant state or unresolved gaps.','세션 연결과 권한 상태를 검증하거나 공백을 기록합니다.','Escalate suspected material harm in actual operations; no action executed here.','실제 운영에서 중대한 피해 의심 시 상향 보고합니다. 본 검토에서는 미실행.')
    action('A-DATA','CLOUD-DATA-OWNER','P2',['C-FORWARD','C-DRIVE','C-GAP'],'Verify forwarding delivery, object access, recipient and approval.','메일 전달 결과·객체 접근·수신자·업무 승인을 확인합니다.','Document actual delivery/access, authorization and impact or unknowns.','실제 전달·접근·승인·영향을 확인하거나 미확인으로 기록합니다.','Escalate suspected material disclosure; no action executed here.','중대한 유출 의심 시 상향 보고합니다. 본 검토에서는 미실행.')
    requests={'executive':{'EN':'Assign evidence review; do not declare a breach from this historical export.','KO':'증거 검토 담당을 지정하되 과거 공개 로그만으로 침해를 확정하지 않습니다.'},'customer':{'EN':'Assign SOC identity and cloud data owners to verify approval, delivery and access.','KO':'SOC 및 클라우드 데이터 담당에게 승인·실제 전달·접근 확인을 배정합니다.'},'analyst':{'EN':'Reconcile selected activity/element IDs and session, grant, recipient and approval evidence.','KO':'활동·이벤트 위치와 세션·권한·수신자·업무 승인 근거를 대조합니다.'}}
    summary={'executive':['C-GAP','C-DRIVE'],'customer':['C-GAP','C-FORWARD'],'analyst':['C-GAP','C-LOGIN']}
    for lang in ('KO','EN'):
        l['views'][lang]={}
        for aud in summary:
            l['views'][lang][aud]=dict(claim_ids=list(texts),decision_ids=['D-CASE'],action_ids=[a['id'] for a in l['actions']],priority_action_ids=['A-IDENTITY','A-DATA'],summary_claim_ids=summary[aud],evidence_ids=[],decision_request=requests[aud][lang],claim_text={k:v[lang] for k,v in texts.items()},action_text={a['id']:a['localized'][lang]['instruction'] for a in l['actions']})
    return l
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    l=build(a.receipt,datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    a.output.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n');a.output.chmod(0o600)
