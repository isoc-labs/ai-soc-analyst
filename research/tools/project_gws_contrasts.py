"""Pinned Workspace development contrast projection, not an incident adjudicator.
Original identities remain in the source export; aliases are local to this projection.
"""
import hashlib, json, collections as C
from pathlib import Path
from audit_gws_source import audit, key, params, encoded, stamp
REV='17ba0495f1e61db8b66c5b6ba484d22514a080f7'
DIGESTS={'admin':'712f034748e410423cce8b3f4a9d70796b1cca0279c44e5410cb91df1ac8c789',
'calendar':'3db9faa428c13055fea892d871f3a0c0bb0c5d202ece7758f9d973cec632c621',
'drive':'4c9ed7083616f375d9bdc656002b164fc92bb44dc5a2ab1887e75cb75f3c42e1',
'groups_enterprise':'dd9780d28a6404ac0c824b584f9edb9534109590cac83c9497aa124d58181ae3',
'login':'fa4235eb77ae68b59077998c44a1c427c0636c5045a1828451ebad61ae9a7c3c',
'token':'7cb025014fa3bf4794c1f6c2294396117e64bc5a982ba23c83a34a9f79a1f9c2',
'user_accounts':'bd1225e63d3f15671c47e14bfb44c96854b2c1aff822ae313021782d129a91d8'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def project(root):
    rows={}
    for app,digest in DIGESTS.items():
        raw=(root/(app+'.json')).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==digest,'Pinned source mismatch: '+app)
        rows[app]=json.loads(raw)['activities']
    inv=audit(root)
    require((inv['activity_rows'],inv['event_elements'],inv['scoped_identity_groups'])==(9993,10039,9981),'Inventory changed')
    aliases=C.defaultdict(dict)
    def alias(kind,value):
        if value is None:return None
        m=aliases[kind];return m.setdefault(value,kind+str(len(m)+1))
    selected=[]
    def select(app,i,j,group):
        r=rows[app][i-1];e=r['events'][j-1];p=params(e);k=key(r)
        def val(n):
            x=p.get(n,{})
            return x.get('value',x.get('boolValue'))
        x={'group':group,'app':app,'row':i,'element':j,'time':k[2],'operation':e['name'],
           'activity':alias('K',k),'actor':alias('A',(k[0],encoded(r['actor'])) if r.get('actor') else None)}
        for name in ('is_suspicious','login_challenge_status','is_second_factor','visibility','old_visibility','visibility_change'):
            if name in p:x[name]=val(name)
        if 'doc_id' in p:x['object']=alias('D',(k[0],val('doc_id')))
        if 'email_forwarding_destination_address' in p:x['destination']=alias('R',(k[0],val('email_forwarding_destination_address')))
        if 'client_id' in p:x['client']=alias('C',(k[0],val('client_id')))
        if 'doc_id' in p:
            x['ip_present']=bool(r.get('ipAddress'));x['size_field_present']=any(n in p for n in ('size','file_size','bytes_transferred','file_size_bytes'))
        selected.append(x)
        return r,e,x
    a,ae,ax=select('login',10,1,'L-SUSPECT')
    b,be,bx=select('login',11,1,'L-SUSPECT')
    require(key(a)==key(b) and a['actor']==b['actor'] and ae['name']=='login_success' and ax['is_suspicious'] is True and be['name']=='login_challenge' and bx['login_challenge_status']=='passed','Suspicious pair')
    # A contrast without suspicious flag is not a benign gold label.
    pair=None; by=C.defaultdict(list)
    for i,r in enumerate(rows['login'],1):by[key(r)].append((i,r))
    for v in by.values():
        if len(v)!=2:continue
        s=[(i,r) for i,r in v if r['events'][0]['name']=='login_success' and params(r['events'][0]).get('is_suspicious',{}).get('boolValue') is False]
        t=[(i,r) for i,r in v if r['events'][0]['name']=='login_verification' and params(r['events'][0]).get('login_challenge_status',{}).get('value')=='passed']
        if s and t and s[0][1].get('actor')==t[0][1].get('actor'):
            pair=s[0][0],t[0][0];break
    require(pair is not None,'No comparison pair')
    select('login',pair[0],1,'L-CONTRAST');select('login',pair[1],1,'L-CONTRAST')
    for n,(i,j) in enumerate(((18,1),(35,3),(36,4)),1):
        a,ae,ax=select('login',i,1,'F'+str(n));b,be,bx=select('user_accounts',j,1,'F'+str(n))
        require(key(a)[0]==key(b)[0] and key(a)[2:]==key(b)[2:] and a['actor']==b['actor'] and a['events']==b['events'] and ae['name']=='email_forwarding_out_of_domain','Forward projection mismatch')
    a,ae,ax=select('drive',13,2,'D-ACL');b,be,bx=select('drive',13,3,'D-ACL');c,ce,cx=select('drive',10,1,'D-DOWNLOAD')
    require(key(a)==key(b) and key(a)!=key(c) and ax['object']==bx['object']==cx['object'] and ax['actor']==bx['actor']==cx['actor'] and stamp(ax['time'])<stamp(cx['time']) and ce['name']=='download' and not cx['size_field_present'],'Drive contrast')
    require(ae['name']=='change_document_visibility' and be['name']=='change_document_access_scope' and ax['visibility']==bx['visibility']=='people_with_link' and ax['old_visibility']==bx['old_visibility']=='private','Drive ACL fields')
    select('token',1,1,'T-AUTH')
    i=next(i for i,r in enumerate(rows['token'],1) if r['events'][0]['name']=='revoke')
    select('token',i,1,'T-REVOKE')
    require(len(selected)==15 and len({(x['app'],x['row'],x['element']) for x in selected})==15,'Selected coverage')
    return {'revision':REV,'source_sha256':DIGESTS,'inventory':{k:inv[k] for k in ('activity_rows','event_elements','scoped_identity_groups','customer_groups','login_success_challenge_pairs','cross_app_matching_actor_event_groups','suspicious_success_flags','token_operations')},'events':selected}
if __name__=='__main__':
    import sys
    print(json.dumps(project(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
