"""Resume verified GUIDE v2 source-export inventory; private work directory only.

Keeps range bytes and private candidate state outside Git. Public output is aggregate only.
No labels are used and no gold admission is performed.
"""
import argparse
import base64
import csv
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import urllib.request

URL = 'https://www.kaggle.com/api/v1/datasets/download/Microsoft/microsoft-security-incident-prediction/GUIDE_Test.csv?datasetVersionNumber=2'
TOTAL = 1087963831
ETAG = '879da214668cae6bd1b258f527d39813'
PREFIX = 64 * 1024**2
PREFIX_SHA = '67d6a5721d6b4c142d8b67e9d1494a513d3e6ed605bfacc07bb11688dcf9c10c'
CHUNK = 64 * 1024**2


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_json(path, obj):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        json.dump(obj, f, sort_keys=True, separators=(',', ':'))
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def parse(data, sets, header=None, final=False):
    # Preserve the unfinished physical line; strict CSV rejects incomplete
    # quoted records rather than silently skipping data.
    split = len(data) if final else data.rfind(b'\n') + 1
    body, carry = data[:split], data[split:]
    reader = csv.reader(io.StringIO(body.decode('utf-8'), newline=''), strict=True)
    if header is None:
        header = next(reader)
        if len(header) != 46 or len(set(header)) != 46:
            raise ValueError('unexpected header')
    oi, ii, ai = [header.index(key) for key in ('OrgId', 'IncidentId', 'AlertId')]
    n = matched = 0
    for row in reader:
        if len(row) != len(header):
            raise ValueError('invalid row width')
        n += 1
        pair = (row[oi], row[ii])
        if pair in sets:
            if not row[ai]:
                raise ValueError('empty scoped Alert ID')
            sets[pair].add(row[ai])
            matched += 1
    return header, carry, n, matched


def range_check(status, headers, start, end):
    if status != 206 or headers.get('Content-Range') != f'bytes {start}-{end}/{TOTAL}':
        raise ValueError('wrong range response')
    if headers.get('ETag', '').strip('"') != ETAG:
        raise ValueError('wrong source ETag')
    if headers.get('Content-Encoding', 'identity') != 'identity':
        raise ValueError('unexpected content encoding')


def fetch(start, end):
    req = urllib.request.Request(URL, headers={'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=20) as r:
        range_check(r.status, r.headers, start, end)
        data = r.read(end - start + 2)
    if len(data) != end - start + 1:
        raise ValueError('wrong range length')
    return data


def get_chunk(work, start, end):
    target = work / f'{start}-{end}.bin'
    receipt = work / f'{start}-{end}.json'
    if receipt.exists():
        meta = json.loads(receipt.read_text())
        data = target.read_bytes()
        if meta != {'start': start, 'end': end, 'etag': ETAG, 'sha256': digest(data)} or len(data) != end-start+1:
            raise ValueError('invalid cached range')
        return data, meta
    # An orphan raw file is not trusted without a receipt.
    if target.exists():
        raise ValueError('orphan range bytes; verify separately before reuse')
    data = fetch(start, end)
    meta = {'start': start, 'end': end, 'etag': ETAG, 'sha256': digest(data)}
    with target.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    atomic_json(receipt, meta)
    return data, meta


def load_pairs(root):
    pairs = {}
    for file in sorted((root/'guide_candidates_v1/evaluator').glob('*.json')):
        j = json.loads(file.read_text())
        pair = tuple(map(str, j['source_pair']))
        if len(pair) != 2 or pair in pairs:
            raise ValueError('invalid candidate identity')
        pairs[pair] = set(map(str, j['source_alert_ids']))
    if len(pairs) != 60:
        raise ValueError('expected 60 existing candidates')
    return pairs


def pack_sets(sets):
    return [[list(k), sorted(v)] for k,v in sorted(sets.items())]


def unpack_sets(rows):
    return {tuple(k):set(v) for k,v in rows}


def initialize(root, pairs, state_path):
    raw = (root/'guide_v2_test_prefix_64MiB.csv.partial').read_bytes()
    if len(raw) != PREFIX or digest(raw) != PREFIX_SHA:
        raise ValueError('prior prefix mismatch')
    sets = {k:set() for k in pairs}
    header, carry, n, matched = parse(raw, sets)
    if (n, matched, sum(map(len,sets.values()))) != (255863,2937,2267) or not all(pairs[k]<=sets[k] for k in pairs):
        raise ValueError('prior inventory mismatch')
    state = {'offset':PREFIX, 'header':header, 'carry':base64.b64encode(carry).decode(),
             'rows':n, 'matched':matched, 'baseline':pack_sets(sets), 'sets':pack_sets(sets),
             'ranges':[], 'pairs_sha256':digest(json.dumps(pack_sets(pairs),separators=(',',':')).encode())}
    atomic_json(state_path,state)
    return state


def validate_state(state,pairs):
    sets,baseline=unpack_sets(state['sets']),unpack_sets(state['baseline'])
    if state['pairs_sha256']!=digest(json.dumps(pack_sets(pairs),separators=(',',':')).encode()):
        raise ValueError('candidate manifest changed')
    if set(sets)!=set(pairs) or set(baseline)!=set(pairs) or not all(pairs[k]<=baseline[k]<=sets[k] for k in pairs):
        raise ValueError('candidate state mismatch')
    offset=PREFIX
    for r in state['ranges']:
        if r['start']!=offset or r['end']<offset or r['etag']!=ETAG:
            raise ValueError('noncontiguous range state')
        offset=r['end']+1
    if offset!=state['offset'] or not PREFIX<=offset<=TOTAL:
        raise ValueError('offset mismatch')
    if sum(map(len,baseline.values()))!=2267 or state['rows']<255863 or state['matched']<2937:
        raise ValueError('invalid baseline or count')
    return sets,baseline


def full_hash(root,work,state):
    h=hashlib.sha256()
    paths=[(root/'guide_v2_test_prefix_64MiB.csv.partial',PREFIX,PREFIX_SHA)]
    paths += [(work/f"{r['start']}-{r['end']}.bin",r['end']-r['start']+1,r['sha256']) for r in state['ranges']]
    total=0
    for path,size,expected in paths:
        part=hashlib.sha256(); n=0
        with path.open('rb') as f:
            while data:=f.read(1024**2):
                part.update(data);h.update(data);n+=len(data)
        if n!=size or part.hexdigest()!=expected:
            raise ValueError('stored range integrity mismatch')
        total+=n
    if total!=state['offset']:
        raise ValueError('stored byte total mismatch')
    return h.hexdigest()


def run(root, step):
    os.umask(0o077)
    work=root/'guide_inventory_resume_v2'
    work.mkdir(mode=0o700,exist_ok=True)
    with (work/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        state_path=work/'state.private.json'
        pairs=load_pairs(root)
        state=json.loads(state_path.read_text()) if state_path.exists() else initialize(root,pairs,state_path)
        sets,baseline=validate_state(state,pairs)
        start=state['offset']
        if start<TOTAL and step:
            end=min(start+step-1,TOTAL-1)
            data,receipt=get_chunk(work,start,end)
            header,carry,n,matched=parse(base64.b64decode(state['carry'])+data,sets,state['header'],final=end==TOTAL-1)
            state.update(offset=end+1,carry=base64.b64encode(carry).decode(),rows=state['rows']+n,matched=state['matched']+matched,sets=pack_sets(sets))
            state['ranges'].append(receipt)
            atomic_json(state_path,state)
        sets,baseline=validate_state(state,pairs)
        delta=[len(sets[k]-baseline[k]) for k in pairs]
        complete=state['offset']==TOTAL and not state['carry']
        summary={'source_version':2,'etag':ETAG,'source_total_bytes':TOTAL,'verified_contiguous_bytes':state['offset'],
                 'verified_range_count':len(state['ranges']),'complete_rows':state['rows'],'scoped_rows':state['matched'],
                 'candidate_groups':len(pairs),'prior_64MiB_distinct_alerts':2267,'current_distinct_alerts':sum(map(len,sets.values())),
                 'additional_distinct_alerts':sum(delta),'expanded_groups':sum(x>0 for x in delta),'max_additional_alerts':max(delta),
                 'range_receipts':state['ranges'],'full_export_inventory_verified':False,'qualified_heldout':0}
        if complete:
            summary['full_source_sha256']=full_hash(root,work,state)
            summary['full_export_inventory_verified']=True
        atomic_json(work/'aggregate.json',summary)
        return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--step-mib',type=int,default=64)
    args=ap.parse_args()
    if not 0<=args.step_mib<=64:
        ap.error('step must be 0–64 MiB')
    print(json.dumps(run(args.root,args.step_mib*1024**2),sort_keys=True))
