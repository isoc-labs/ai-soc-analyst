"""Build a fictional mixed-outcome case from the authored development pack."""
import argparse
import copy
import json
from pathlib import Path

from scope_contract import validate_scope_contract

CASES = [
    ('SYN-FS-04', 'HOST-A', 'AL1', 'P1', 'A-IR', 'ENDPOINT_IR',
     '영향 파일과 호스트 목록, 증거 보존, 승인된 격리 상태와 복구 시험을 확인합니다.',
     '비인가 파일 암호화가 확인되어 즉시 IR팀에 상향 보고합니다.'),
    ('SYN-FS-07', 'WEB-A', 'AL2', 'P2', 'A-WEB', 'WEB_SECURITY',
     '관련 요청과 세션의 조사 결과, 애플리케이션 결과 및 정책 검토를 기록합니다.',
     '관련 비인가 요청 성공 또는 서비스 영향이 확인되면 상향 보고합니다.'),
    ('SYN-FS-02', 'SCAN-TARGET-A', 'AL3', 'P3', 'A-SCAN', 'VULNERABILITY_MANAGER',
     '일치하는 승인·작업 기록을 남기고 필요한 경우 좁은 범위의 탐지 조정안을 회귀 검증합니다.',
     '승인된 출발지·대상·시간 범위를 벗어난 활동이 확인되면 상향 보고합니다.'),
]


def build(pack):
    source = {c['id']: c['worked_example']['ledger'] for c in pack['cases']}
    start, end = '2026-01-01T00:00:00Z', '2026-01-01T00:10:00Z'
    cid = 'SYN-MIXED-04'
    l = {'version': '0.4', 'scope_contract': '1.0',
         'scope': {'case_id': cid, 'site': 'fictional', 'tenant': 'fictional', 'source_zone': 'UTC', 'snapshot': end, 'data_kind': 'SYNTHETIC', 'status': 'PARTIAL', 'accessible_alert_ids': ['AL1', 'AL2', 'AL3'], 'unavailable_alert_ids': ['AL4'], 'expected_total': 4},
         'entities': [{'id': 'CASE-SCOPE', 'label': 'Case / unresolved scope'}, {'id': 'UNASSESSED', 'label': 'Unassessed alert'}],
         'evidence': [], 'coverage': [], 'observations': [], 'claims': [], 'decisions': [], 'actions': [], 'views': {}}
    texts = {'KO': {}, 'EN': {}}
    for n, (src, target, alert, priority, aid, owner, close_ko, esc_ko) in enumerate(CASES, 1):
        x = copy.deepcopy(source[src])
        prefix = f'F{n}-'
        l['entities'].append({'id': target, 'label': target})
        for q in x['coverage']:
            q['id'] = prefix + q['id']
            q['filters'] = f'Synthetic exercise {cid} / {target}; supplied fixture only'
            l['coverage'].append(q)
        for o in x['observations']:
            o['id'] = prefix + o['id']
            o['record_id'] = prefix + o['record_id']
            o['entity_id'] = target
            o['coverage_id'] = prefix + o['coverage_id']
            l['observations'].append(o)
        for c in x['claims']:
            old = c['id']
            c['id'] = prefix + old
            c['entity_id'] = target
            for key in ('observation_ids', 'contrary_ids'):
                c[key] = [prefix + i for i in c[key]]
            l['claims'].append(c)
            for lang in texts:
                texts[lang][c['id']] = x['views'][lang]['analyst']['claim_text'][old]
        d = next(d for d in x['decisions'] if d['scope_type'] == 'ALERT')
        d.update(id=f'D-{alert}', scope_id=alert, entity_id=target, claim_ids=[prefix+i for i in d['claim_ids']])
        if d['outcome'] in ('SUCCESS_CONFIRMED', 'BLOCKED_OBSERVED'):
            d['effect_claim_id'] = prefix + d['effect_claim_id']
            d['operation_id'] = f'OP-{n}'
            c = next(c for c in l['claims'] if c['id'] == d['effect_claim_id'])
            c.update(operation_id=d['operation_id'], effect_kind=d['outcome'])
            # Only the effect record, not the other support records, carries the effect tag.
            o = next(o for o in l['observations'] if o['id'] == prefix+'O2')
            if o['id'] not in c['observation_ids']:
                raise ValueError('Effect source not referenced')
            o.update(operation_id=d['operation_id'], effect_kind=d['outcome'])
        l['decisions'].append(d)
        a = x['actions'][0]
        original_id = a['id']
        a.update(id=aid, priority=priority, role_id=owner, target_id=target,
                 reason_claim_ids=[prefix+'C1',prefix+'C3'],
                 completion_id=f'CLOSE-{n}', escalation_id=f'ESC-{n}')
        a['localized'] = {
            'KO': {'instruction': x['views']['KO']['analyst']['action_text'][original_id], 'completion': close_ko, 'escalation': esc_ko},
            'EN': {'instruction': x['views']['EN']['analyst']['action_text'][original_id], 'completion': a['completion'], 'escalation': a['escalation']}}
        l['actions'].append(a)
    l['coverage'].append({'id':'Q-AL4','source':'Fictional unavailable detail','filters':'AL4','limitations':'Not supplied; no source query performed','zone':'UTC','status':'NOT_PERFORMED','result_count':None})
    l['claims'].append({'id':'C-AL4','entity_id':'UNASSESSED','statement':'Fourth alert unavailable; activity and effect unknown.','status':'UNKNOWN','observation_ids':[],'contrary_ids':[],'missing':['AL4 source detail and original event'],'negative':False})
    l['decisions'].append({'id':'D-AL4','scope_type':'ALERT','scope_id':'AL4','entity_id':'UNASSESSED','verdict':'INCONCLUSIVE','outcome':'UNKNOWN','confidence':'UNKNOWN','claim_ids':['C-AL4'],'rationale':'No source record available.'})
    l['decisions'].insert(0, {'id':'D-CASE','scope_type':'CASE','scope_id':cid,'entity_id':'CASE-SCOPE','verdict':'TP','outcome':'UNKNOWN','confidence':'MEDIUM','claim_ids':[c['id'] for c in l['claims']],'local_effect_decision_ids':['D-AL1','D-AL2'],'rationale':'Scoped unauthorized file encryption and web request block are confirmed in fictional source records. No causal relationship or wider impact is established; one alert unavailable.'})
    l['actions'].append({'id':'A-SOC','priority':'P2','role_id':'SOC_L2','target_id':'UNASSESSED','reason_claim_ids':['C-AL4'],'completion_id':'CLOSE-4','escalation_id':'ESC-4','completion':'Retrieve authorized detail or document the remaining access limit and independent assessment.','escalation':'Escalate independently verified malicious activity or material unresolved risk.','state':'RECOMMENDED_NOT_EXECUTED','localized':{'KO':{'instruction':'네 번째 Alert의 승인된 증거 조회 또는 대체 자료를 확보하세요.','completion':'승인된 상세 자료를 확보하거나 남은 접근 제한과 독립 판정을 기록합니다.','escalation':'독립적으로 확인된 악성 행위 또는 중요한 미해결 위험을 상향 보고합니다.'},'EN':{'instruction':'Obtain authorized detail or alternate evidence for the fourth alert.','completion':'Retrieve authorized detail or document the remaining access limit and independent assessment.','escalation':'Escalate independently verified malicious activity or material unresolved risk.'}}})
    texts['KO']['C-AL4']='네 번째 Alert는 접근할 수 없어 실제 행위와 영향이 미확인입니다. 전체 피해 범위 및 Alert 사이 인과관계도 미확인입니다.'
    texts['EN']['C-AL4']='The fourth alert is unavailable; its activity and effect, wider impact, and causal relationships between alerts remain unknown.'
    for lang in ('KO','EN'):
        l['views'][lang]={}
        for aud in ('customer','analyst','executive'):
            ids=list(texts[lang]) if aud=='analyst' else ['F1-C1','F1-C3','F2-C1','F2-C3','F3-C1','F3-C3','C-AL4']
            l['views'][lang][aud]={'claim_ids':ids,'decision_ids':[d['id'] for d in l['decisions']],
                'action_ids':[a['id'] for a in l['actions']],'claim_text':{i:texts[lang][i] for i in ids},
                'action_text':{a['id']:a['localized'][lang]['instruction'] for a in l['actions']},
                'summary_claim_ids':['F1-C1','C-AL4'],'priority_action_ids':['A-IR','A-WEB','A-SOC'],
                'evidence_ids':[],'decision_request':'IR 검토와 미확인 Alert 조사 담당자 지정을 요청합니다.' if lang=='KO' else 'Authorize IR review and assign an owner for the unavailable alert.'}
    validate_scope_contract(l)
    return l


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('pack',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    ledger=build(json.loads(args.pack.read_text(encoding='utf-8')))
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(ledger,out,ensure_ascii=False,indent=2);out.write('\n')
