"""Generate a fully fictional long-text ledger and clearly labeled synthetic PNG."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw


def build(root):
    root.mkdir(parents=True, exist_ok=False)
    image = root / 'synthetic.png'
    im = Image.new('RGB', (1280, 720), '#f0f4f9')
    draw = ImageDraw.Draw(im)
    draw.rectangle((30, 30, 1250, 690), outline='#0a182d', width=4)
    draw.text((65, 65), 'SYNTHETIC TEST IMAGE - NOT A SOURCE CAPTURE', fill='#0a182d')
    im.save(image)
    start, end = '2026-01-01T00:00:00Z', '2026-01-01T00:10:00Z'
    cid = 'SYN-LAYOUT-03'
    entity = {'id': 'H1', 'label': 'Example system'}
    evidence = {'id': 'E1', 'file': image.name, 'source': 'Synthetic source label / ' + 'fictional metadata. ' * 8,
                'record_id': 'SYN1', 'local_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
                'verification': 'LOCAL_HASH_ONLY', 'caption': 'SYNTHETIC TEST ONLY / ' + 'long caption for layout regression only. ' * 16 + 'END-METADATA', 'captured_at': end}
    scope = {'case_id': cid, 'site': 'fictional', 'tenant': 'fictional', 'source_zone': 'UTC', 'snapshot': end,
             'data_kind': 'SYNTHETIC', 'status': 'PARTIAL', 'accessible_alert_ids': ['AL1'], 'unavailable_alert_ids': [], 'expected_total': 1}
    coverage = {'id': 'Q1', 'source': 'fictional records', 'filters': 'test scope', 'limitations': 'No actual data', 'zone': 'UTC', 'status': 'PERFORMED', 'start': start, 'end': end, 'result_count': 1}
    observation = {'id': 'O1', 'record_id': 'SYN1', 'field': 'example', 'value': 'test', 'unit': 'none', 'entity_id': 'H1', 'coverage_id': 'Q1', 'source_type': 'EMBEDDED', 'original_time': '2026-01-01T00:01:00Z', 'display_time': None, 'capture_time': None, 'evidence_id': 'E1'}
    claims = [{'id': key, 'entity_id': 'H1', 'statement': statement, 'status': status, 'observation_ids': ['O1'], 'contrary_ids': [], 'missing': [], 'negative': False} for key, statement, status in [('C1', 'Synthetic observation', 'OBSERVED'), ('C2', 'Long fictional explanatory note', 'INFERRED')]]
    decisions = [{'id': key, 'scope_type': kind, 'scope_id': sid, 'entity_id': 'H1', 'verdict': 'INCONCLUSIVE', 'outcome': 'UNKNOWN', 'confidence': 'LOW', 'claim_ids': ['C1', 'C2'], 'rationale': 'Synthetic test'} for key, kind, sid in [('D1', 'CASE', cid), ('D2', 'ALERT', 'AL1')]]
    actions = [{'id': 'A1', 'priority': 'P1', 'role_id': 'SOC', 'target_id': 'H1', 'reason_claim_ids': ['C1'], 'completion': 'Review test record', 'escalation': 'Unresolved test discrepancy', 'state': 'RECOMMENDED_NOT_EXECUTED'}]
    views = {}
    for lang, summary, body, label, action, request in [
        ('KO', '합성 시험 데이터입니다. 실제 사고가 아닙니다.', '합성 데이터 줄바꿈 시험입니다.', '가상의 긴 제목 ', '가상 기록 검토', '검토자 지정'),
        ('EN', 'Synthetic test only. Not an actual incident.', 'Synthetic newline layout test.', 'Fictional long title ', 'Review fictional record', 'Assign reviewer')]:
        v = {'claim_ids': ['C1', 'C2'], 'decision_ids': ['D1', 'D2'], 'action_ids': ['A1'], 'claim_text': {'C1': summary, 'C2': '\n'.join(f'{i:02d} {body}' for i in range(1, 17)) + '\nEND-OF-LONG-CLAIM'}, 'action_text': {'A1': action}, 'summary_claim_ids': ['C1'], 'priority_action_ids': ['A1'], 'evidence_ids': ['E1'], 'decision_request': request, 'claim_titles': {'C2': label * 12}}
        views[lang] = {aud: copy.deepcopy(v) for aud in ('customer', 'analyst', 'executive')}
    ledger = {'version': '0.4', 'scope': scope, 'entities': [entity], 'evidence': [evidence], 'coverage': [coverage], 'observations': [observation], 'claims': claims, 'decisions': decisions, 'actions': actions, 'views': views}
    path = root / 'ledger.json'
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return path


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('output', type=Path)
    print(build(p.parse_args().output))
