"""Apply authored sector-specific evidence questions, never inferred findings."""
import copy
import hashlib
import json
from pathlib import Path

PROFILE_IDS={'FINANCE','PUBLIC','HEALTHCARE','MANUFACTURING','IT'}
CADENCES={'daily','weekly','monthly','quarterly','halfYear','annualRolling'}
FIXTURE_SHA='e6683bf6947d9c011ff163e0aeef61cb12e74002bf73e7ff0b0779c50d8bbad6'


def require(ok,message):
    if not ok:
        raise ValueError(message)


def localized(x):
    require(isinstance(x,dict) and set(x)=={'KO','EN'} and all(isinstance(v,str) and v.strip() for v in x.values()),'Missing bilingual text')


def validate_profiles(p):
    require(p['version']=='1.0' and p['status']=='DRAFT_AUTHOR_ONLY','Unsupported profile set')
    require(len(p['profiles'])==5 and {x['id'] for x in p['profiles']}==PROFILE_IDS,'Unexpected profile set')
    ids=set()
    for profile in p['profiles']:
        localized(profile['focus'])
        require(profile['sources'] and set(profile['sources'])<=set(p['sources']),'Missing source reference')
        require(len(profile['items'])==3,'Unexpected question count')
        for item in profile['items']:
            require(set(item)=={'id','metric_question','role_id','label','required_evidence','review_request'},'Unexpected profile item fields')
            require(item['id'] not in ids,'Duplicate question ID')
            ids.add(item['id'])
            for field in ('label','required_evidence','review_request'):localized(item[field])
            for field in ('id','metric_question','role_id'):
                require(isinstance(item[field],str) and item[field] and all(c.isascii() and (c.isupper() or c.isdigit() or c in '_-') for c in item[field]),'Invalid canonical ID')
    return p


def load_fictional_periods(path):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==FIXTURE_SHA,'Only verified fictional period source accepted')
    d=json.loads(raw)
    require(set(d)==CADENCES,'Cadence set mismatch')
    return d


def overlay(period,profiles,profile_id,lang,*,authorized_tenant):
    """Return copied facts and questions. The industry is explicit, not inferred.
    No automatic compliance claims, target selection, or change to period metrics.
    Caller tenant selection is not proof of authorization.
    """
    validate_profiles(profiles)
    require(profile_id in PROFILE_IDS and lang in ('KO','EN'),'Unknown explicit profile or language')
    require(period['kind']=='FICTIONAL' and period['review']=='AUTHOR_ONLY' and period['coverage']=='PARTIAL','Unsupported report state')
    require(authorized_tenant=='EXAMPLE-B' and period['authorized_tenants']==[authorized_tenant],'Fictional scope mismatch')
    require(period['cadence'] in CADENCES,'Unknown cadence')
    p=next(p for p in profiles['profiles'] if p['id']==profile_id)
    questions=[{'id':q['id'],'metric_question':q['metric_question'],'role_id':q['role_id'],
                'label':q['label'][lang],'required_evidence':q['required_evidence'][lang],
                'review_request':q['review_request'][lang],'status':'EVIDENCE_NOT_SUPPLIED','observed_value':None,
                'action_state':'RECOMMENDED_NOT_EXECUTED'} for q in p['items']]
    return {'period_facts':copy.deepcopy(period),'profile_id':profile_id,'language':lang,
            'profile_focus':p['focus'][lang],'questions':questions,'source_ids':p['sources'][:],
            'compliance_assessment':None,'contract_target_override':None,'review':'AUTHOR_ONLY',
            'notice':('산업별 검토 질문이며 실제 탐지·영향·규제 준수 결과가 아닙니다.' if lang=='KO' else
                      'Sector-specific review questions, not observed findings, impacts or compliance results.')}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('fixture',type=Path);parser.add_argument('profiles',type=Path)
    parser.add_argument('cadence',choices=sorted(CADENCES));parser.add_argument('profile',choices=sorted(PROFILE_IDS))
    parser.add_argument('lang',choices=['KO','EN'])
    a=parser.parse_args()
    print(json.dumps(overlay(load_fictional_periods(a.fixture)[a.cadence],json.loads(a.profiles.read_text()),a.profile,a.lang,authorized_tenant='EXAMPLE-B'),ensure_ascii=False,indent=2))
