"""Reference structural validator and rollup for fictional period snapshots.

Counts describe supplied source aggregates, not independently verified telemetry.
Never use this module to infer incident verdicts or authorize delivery.
"""
from datetime import datetime, timedelta, timezone
from calendar import monthrange
from collections import Counter
import json

FIELDS = ('opening','new','reopened','closeTransitions','ending','evaluable','met','unknown')
ADDITIVE = ('new','reopened','closeTransitions','evaluable','met','unknown')
CADENCES = ('daily','weekly','monthly','quarterly','halfYear','annualRolling')
PERSONAS = ('analyst','manager','ciso','board','mssp_customer','mssp_operations')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def utc(s):
    require(isinstance(s,str) and s.endswith('Z'),'UTC timestamp required')
    t=datetime.fromisoformat(s[:-1]+'+00:00')
    require(t.utcoffset()==timedelta(0),'Invalid UTC offset')
    return t


def counters(d):
    require(set(d)==set(FIELDS),'Unexpected metric fields')
    require(all(type(d[k]) is int and d[k]>=0 for k in FIELDS),'Nonnegative integer counters required')
    require(d['opening']+d['new']+d['reopened']-d['closeTransitions']==d['ending'],'Backlog mismatch')
    require(d['met']<=d['evaluable'],'SLA numerator exceeds denominator')
    return d


def period_row(row,tenant,start,end):
    return {'tenant':tenant,'start':start,'end':end,'counts':counters(dict(zip(FIELDS,row[1:],strict=True)))}


def rollup(rows,tenant,start,end):
    require(bool(rows),'No period inventory')
    cursor=utc(start)
    stop=utc(end)
    require(cursor<stop,'Invalid period window')
    opening=rows[0]['counts']['opening']
    previous=opening
    totals={k:0 for k in ADDITIVE}
    for row in rows:
        require(row['tenant']==tenant,'Cross-tenant rollup')
        begin,finish=utc(row['start']),utc(row['end'])
        require(begin==cursor and begin<finish<=stop,'Gap, overlap or invalid window')
        c=counters(row['counts'])
        require(c['opening']==previous,'Discontinuous backlog snapshots')
        previous=c['ending'];cursor=finish
        for k in ADDITIVE:totals[k]+=c[k]
    require(cursor==stop,'Incomplete period')
    return counters({'opening':opening,**totals,'ending':previous})


def decode_fixture(f):
    require(f['kind']=='FICTIONAL' and f['timezone']=='UTC','Fictional UTC fixture only')
    require(f['columns']==['period',*FIELDS],'Fixture column mismatch')
    require(utc(f['asOf'])==utc('2026-07-01T00:00:00Z'),'Unexpected fixture cutoff')
    require(f['tenant']=='EXAMPLE-B','Unexpected fixture tenant')
    rows=[]
    for raw in f['monthly']:
        y,m=map(int,raw[0].split('-'))
        start=datetime(y,m,1,tzinfo=timezone.utc)
        end=start+timedelta(days=monthrange(y,m)[1])
        fmt=lambda x:x.isoformat().replace('+00:00','Z')
        rows.append(period_row(raw,f['tenant'],fmt(start),fmt(end)))
    segments=[]
    dates=['2026-06-01','2026-06-24','2026-06-30','2026-07-01']
    require([r[0] for r in f['segments']]==['2026-06-01..23','2026-06-24..29','2026-06-30'],'June segment labels')
    for i,raw in enumerate(f['segments']):
        segments.append(period_row(raw,f['tenant'],dates[i]+'T00:00:00Z',dates[i+1]+'T00:00:00Z'))
    require(len(rows)==12,'Twelve distinct monthly snapshots required')
    require(rollup(segments,f['tenant'],segments[0]['start'],segments[-1]['end'])==rows[-1]['counts'],'Nested June reconciliation')
    windows={'daily':segments[-1:],'weekly':segments[-2:],'monthly':rows[-1:],
             'quarterly':rows[-3:],'halfYear':rows[-6:],'annualRolling':rows}
    result={}
    for cadence,seq in windows.items():
        start,end=seq[0]['start'],seq[-1]['end']
        counts=rollup(seq,f['tenant'],start,end)
        require(counts==f['periods'][cadence],'Expected fixture rollup mismatch')
        result[cadence]={'tenant':f['tenant'],'cadence':cadence,'start':start,'end':end,'counts':counts,
                         'source_grain':'AGGREGATE_SNAPSHOT','coverage':'PARTIAL',
                         'source_receipt':'FICTIONAL_FIXTURE','case_inventory_verified':False}
    return result


def metrics(c):
    counters(c)
    due=c['evaluable']+c['unknown']
    return {'new_cases':c['new'],'close_transitions':c['closeTransitions'],
            'ending_open':c['ending'],'opening_open':c['opening'],'reopen_transitions':c['reopened'],
            'sla':{'met':c['met'],'evaluable':c['evaluable'],'unknown':c['unknown'],'due':due,
                   'ratio':c['met']/c['evaluable'] if c['evaluable'] else None,
                   'evaluation_coverage':c['evaluable']/due if due else None,'target':None},
            'confirmed_compromise':None,'distinct_closed_cases':None,'mttd':None,
            'mtta':None,'business_impact':None,'telemetry_coverage':None,'baseline_change':None}


def view(periods,authorized_tenants,persona,cadence):
    """Return authorized aggregates only. No raw cross-tenant identifiers in a view."""
    require(persona in PERSONAS and cadence in CADENCES,'Unknown persona or cadence')
    require(isinstance(authorized_tenants,list) and bool(authorized_tenants) and len(set(authorized_tenants))==len(authorized_tenants),'Invalid authorized scope')
    require(persona=='mssp_operations' or len(authorized_tenants)==1,'Single tenant required')
    chosen=[p for p in periods if p['tenant'] in authorized_tenants]
    require(len(chosen)==len(authorized_tenants) and {p['tenant'] for p in chosen}==set(authorized_tenants),'Missing or duplicate tenant snapshot')
    first=chosen[0]
    require(all(p.get('cadence')==cadence and p['start']==first['start'] and p['end']==first['end'] and p['source_grain']=='AGGREGATE_SNAPSHOT' and p['source_receipt']=='FICTIONAL_FIXTURE' and p['coverage']=='PARTIAL' and p['case_inventory_verified'] is False for p in chosen),'Incompatible scope or unsupported coverage')
    require(utc(first['start'])<utc(first['end']),'Invalid report window')
    c={k:sum(counters(p['counts'])[k] for p in chosen) for k in FIELDS}
    return {'kind':'FICTIONAL','persona':persona,'cadence':cadence,'authorized_tenants':sorted(authorized_tenants),
            'start':first['start'],'end':first['end'],'coverage':'PARTIAL','review':'AUTHOR_ONLY',
            'metrics':metrics(c),'limits':['No verified case-level inventory or original events','No contractual SLA target or baseline','No measured compromise, business impact or source uptime','No executed response or independent review']}


def run(f):
    result=decode_fixture(f)
    return {k:view([p],[p['tenant']],'mssp_customer',k) for k,p in result.items()}


if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('fixture',type=Path)
    print(json.dumps(run(json.loads(p.parse_args().fixture.read_text())),indent=2,sort_keys=True))
