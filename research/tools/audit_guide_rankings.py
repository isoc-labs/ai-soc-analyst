"""Audit public GUIDE v2 rank CSV, output aggregates only."""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path

EXPECTED_SHA256 = 'e4ea9308f45821128a3cd446ab19e6559edfc50709e72034ce957b6f0e2e65d6'


def audit(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data)!=136325 or digest!=EXPECTED_SHA256:
        raise ValueError('GUIDE v2 ranking CSV byte/hash mismatch')
    reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
    if reader.fieldnames!=['OrgId','IncidentId','QueueRank']:
        raise ValueError('Unexpected CSV schema')
    groups=collections.defaultdict(list)
    pairs=set()
    count=0
    for row in reader:
        count+=1
        pair=(row['OrgId'],row['IncidentId'])
        if pair in pairs:
            raise ValueError('Duplicate organization/incident identity')
        pairs.add(pair)
        groups[row['OrgId']].append(int(row['QueueRank']))
    complete=sum(sorted(v)==list(range(1,21)) for v in groups.values())
    return {'dataset':'Microsoft/microsoft-security-incident-prediction',
            'publisher_version':2,'file':'GUIDE_Test_Queue_Rankings.csv',
            'bytes':len(data),'sha256':digest,'rows':count,'organization_queues':len(groups),
            'unique_organization_incident_pairs':len(pairs),'complete_top20_queues':complete,
            'rank_scope':'within each organization, selected top 20 only',
            'limitations':'Ranking file alone does not contain full eligible queues, incident evidence, triage labels or independently verified human judgment. No performance metric.'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('file',type=Path)
    print(json.dumps(audit(p.parse_args().file),indent=2,sort_keys=True))
