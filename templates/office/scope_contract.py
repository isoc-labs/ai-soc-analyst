"""Opt-in scope and shared action contract. Structural checks, not evidence adjudication."""
import re

EFFECTS = {'SUCCESS_CONFIRMED', 'BLOCKED_OBSERVED'}
PRIORITIES = {'P1': 1, 'P2': 2, 'P3': 3, 'P4': 4}


def validate_scope_contract(ledger):
    if 'scope_contract' not in ledger:
        return False
    if ledger['scope_contract'] != '1.0':
        raise ValueError('Unsupported scope contract')
    def req(ok, message):
        if not ok:
            raise ValueError(message)
    def text(value):
        return isinstance(value, str) and bool(value.strip())
    def token(value):
        return isinstance(value, str) and bool(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value))
    def index(name):
        rows = ledger[name]
        req(all(token(row.get('id')) for row in rows), 'Invalid canonical ' + name + ' ID')
        req(len({row['id'] for row in rows}) == len(rows), 'Duplicate canonical ' + name + ' ID')
        return {row['id']: row for row in rows}
    # Required investigation coverage is distinct from alert inventory accounting.
    req(not any(q['status'] == 'NOT_PERFORMED' for q in ledger['coverage']) or ledger['scope']['status'] == 'PARTIAL', 'Unperformed coverage requires PARTIAL')
    entities, obs, claims, decisions, actions = [index(name) for name in ('entities', 'observations', 'claims', 'decisions', 'actions')]
    case = next(d for d in decisions.values() if d['scope_type'] == 'CASE')
    local = [d for d in decisions.values() if d['scope_type'] != 'CASE']
    effects = [d for d in local if d['outcome'] in EFFECTS]
    req(all(d['verdict'] == 'TP' for d in effects), 'Confirmed local effect requires TP')
    for d in effects:
        c = claims.get(d.get('effect_claim_id'))
        req(c is not None and c['id'] in d['claim_ids'] and c['status'] == 'OBSERVED' and c['entity_id'] == d['entity_id'], 'Scoped effect claim')
        op = d.get('operation_id')
        req(token(op) and c.get('operation_id') == op and c.get('effect_kind') == d['outcome'], 'Effect operation / kind mismatch')
        req(any(o['source_type'] == 'ORIGINAL' and o['entity_id'] == d['entity_id'] and o.get('operation_id') == op and o.get('effect_kind') == d['outcome'] for o in (obs[i] for i in c['observation_ids'])), 'No matching scoped original effect observation')
    refs = case.get('local_effect_decision_ids')
    req(isinstance(refs, list) and len(refs) == len(set(refs)) and set(refs) == {d['id'] for d in effects}, 'Case effect accounting')
    local_entities = {d['entity_id'] for d in local}
    if len(local_entities) > 1 or any(d['outcome'] == 'UNKNOWN' for d in local):
        req(case['outcome'] == 'UNKNOWN', 'Mixed / unresolved scope requires UNKNOWN aggregate outcome')
    elif case['outcome'] in EFFECTS:
        req(case['verdict'] == 'TP' and effects and all(d['entity_id'] == case['entity_id'] and d['outcome'] == case['outcome'] and d.get('effect_claim_id') == case.get('effect_claim_id') and d.get('operation_id') == case.get('operation_id') for d in effects), 'Case effect must match verified single operation')
    if effects:
        req(case['verdict'] == 'TP', 'Known local TP effect cannot be hidden by case verdict')
    criterion_ids = []
    for a in actions.values():
        req(token(a.get('role_id')) and a.get('target_id') in entities and a.get('priority') in PRIORITIES, 'Canonical action role / target / priority')
        req(a.get('state') == 'RECOMMENDED_NOT_EXECUTED', 'Action state')
        req(token(a.get('completion_id')) and token(a.get('escalation_id')), 'Canonical criterion IDs')
        criterion_ids.extend((a['completion_id'], a['escalation_id']))
        loc = a.get('localized')
        req(isinstance(loc, dict) and set(loc) == {'KO', 'EN'}, 'Action language set')
        for lang in ('KO', 'EN'):
            req(isinstance(loc[lang], dict) and set(loc[lang]) == {'instruction', 'completion', 'escalation'} and all(text(v) for v in loc[lang].values()), 'Incomplete shared localized action')
        req(loc['EN']['completion'] == a['completion'] and loc['EN']['escalation'] == a['escalation'], 'English criterion differs from canonical criterion')
    req(len(criterion_ids) == len(set(criterion_ids)), 'Duplicate criterion ID')
    for lang, audiences in ledger['views'].items():
        for aud, v in audiences.items():
            req(set(v['decision_ids']) == set(decisions), 'Strict view omits scoped decision')
            req(all(d['effect_claim_id'] in v['claim_ids'] for d in effects), 'Strict view omits verified local effect')
            req(set(v['action_ids']) == set(actions), 'Strict view omits action')
            req(all(set(a['reason_claim_ids']) <= set(v['claim_ids']) for a in actions.values()), 'Strict view omits action rationale claim')
            req(not v.get('action_display'), 'View-level action overrides forbidden')
            for aid in v['action_ids']:
                req(v['action_text'][aid] == actions[aid]['localized'][lang]['instruction'], 'View action text differs from canonical localized action')
            ordered = sorted(v['action_ids'], key=lambda aid: PRIORITIES[actions[aid]['priority']])
            req(v['priority_action_ids'] == ordered[:len(v['priority_action_ids'])], 'First page action priority ordering')
    return True


def scoped_title(ledger, lang, fallback):
    if ledger.get('scope_contract') != '1.0':
        return fallback
    case = next(d for d in ledger['decisions'] if d['scope_type'] == 'CASE')
    if case['outcome'] != 'UNKNOWN':
        return fallback
    effects = [d for d in ledger['decisions'] if d['id'] in case['local_effect_decision_ids']]
    if any(d['outcome'] == 'SUCCESS_CONFIRMED' for d in effects):
        return '일부 대상 침해 확인 / 전체 범위 미확인' if lang == 'KO' else 'Scoped compromise confirmed / wider impact unknown'
    if effects:
        return '개별 차단 확인 / 전체 범위 미확인' if lang == 'KO' else 'Scoped block confirmed / wider impact unknown'
    return fallback


def scoped_action_lines(ledger, view, action, lang, labels, fallback):
    if ledger.get('scope_contract') != '1.0':
        return fallback(ledger, view, action, labels)
    loc = action['localized'][lang]
    target = next(e for e in ledger['entities'] if e['id'] == action['target_id'])
    label = target.get('label', target['id'])
    name = label if label == target['id'] else f"{label} [{target['id']}]"
    return [f"{action['id']} · {action['priority']} | {action['role_id']} | {name}",
            loc['instruction'],
            f"{labels['completion']} [{action['completion_id']}]: {loc['completion']}",
            f"{labels['escalation']} [{action['escalation_id']}]: {loc['escalation']} | {labels['ref']}: {', '.join(action['reason_claim_ids'])}"]


def scoped_rows(ledger, view, fallback):
    if ledger.get('scope_contract') != '1.0':
        return fallback(ledger, view)
    decisions = {d['id']: d for d in ledger['decisions']}
    return [[(d['scope_id'] if d['scope_type']=='ALERT' else d['id']) + ' / ' + d['entity_id'], str(d.get('score', '—')), d.get('platform_verdict', '—'), d['verdict'] + ' / ' + d['outcome'] + ' / ' + d['confidence'] + (f" | {d['effect_claim_id']}" if d['outcome'] in EFFECTS else '')] for d in (decisions[i] for i in view['decision_ids']) if d['scope_type'] in ('ALERT', 'ENTITY_ACTION')]
