"""Fictional fixture; never publish source log contents."""
import json, tempfile, unittest
from pathlib import Path
from audit_gws_source import audit,FILES

def row(app,qualifier,events,actor='fixture',customer='fixture-org',time='2022-01-01T00:00:00.000Z'):
    return {'id':{'customerId':customer,'applicationName':app,'time':time,'uniqueQualifier':qualifier},'actor':{'email':actor},'events':events}
def event(name,**values):
    return {'name':name,'parameters':[{'name':k,'boolValue' if isinstance(v,bool) else 'value':v} for k,v in values.items()]}

class AuditTests(unittest.TestCase):
    def test_activity_elements_and_duplicate_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);data={a:[] for a in FILES}
            data['login']=[row('login','1',[event('login_success',is_suspicious=False)]),row('login','1',[event('login_verification')]),row('login','2',[event('email_forwarding_out_of_domain')])]
            data['user_accounts']=[row('user_accounts','2',[event('email_forwarding_out_of_domain')])]
            data['drive']=[row('drive','3',[event('change_document_visibility',doc_id='D'),event('change_document_access_scope',doc_id='D')]),row('drive','4',[event('download',doc_id='D')],time='2022-01-01T00:01:00.000Z')]
            for a,items in data.items():(p/(a+'.json')).write_text(json.dumps({'activities':items}))
            v=audit(p)
            self.assertEqual((v['activity_rows'],v['event_elements'],v['scoped_identity_groups']),(6,7,5))
            self.assertEqual((v['nonidentical_scoped_groups'],v['login_success_challenge_pairs'],v['cross_app_matching_actor_event_groups']),(1,1,1))
            self.assertEqual(v['download_contrasts'][0]['matching_change_activity_keys'],1)
            self.assertEqual(v['download_contrasts'][0]['earlier_same_actor_change_elements'],2)
            self.assertNotIn('fixture-org',json.dumps(v))
            data['login'][0]['id']['applicationName']='drive'
            (p/'login.json').write_text(json.dumps({'activities':data['login']}))
            with self.assertRaises(ValueError):audit(p)

if __name__=='__main__':unittest.main()
