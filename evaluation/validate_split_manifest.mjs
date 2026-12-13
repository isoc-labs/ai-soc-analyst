function validateSplitManifest(m){
 const fail=(s)=>{throw new Error(s)};
 const req=(x,s)=>{if(!x)fail(s)};
 const str=x=>typeof x==="string"&&x.trim().length>0;
 const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
 req(m&&m.version==="0.1"&&Array.isArray(m.entries)&&m.entries.length>0,"manifest structure");
 const sources=new Map(),groups=new Map(),digests=new Map(),ids=new Set(),counts={development:0,heldout:0,quarantine:0};
 const one=(map,key,split,reason)=>{if(map.has(key))req(map.get(key)===split,reason);else map.set(key,split)};
 for(const e of m.entries){
  req(e&&[e.id,e.source_id,e.source_family,e.source_revision,e.scenario_group,e.leakage_group].every(str),"required provenance/group");
  req(!ids.has(e.id),"duplicate ID");ids.add(e.id);
  req(Object.hasOwn(counts,e.split),"invalid split");counts[e.split]++;
  req(["SYNTHETIC","PUBLIC_DERIVED","AUTHORIZED_PRIVATE"].includes(e.data_kind),"data kind");
  req(["AUTHOR_ONLY","HUMAN_INDEPENDENT","UNREVIEWED"].includes(e.adjudication),"adjudication");
  req(["ADMITTED","PENDING"].includes(e.admission),"admission status");
  req(["VERIFIED","UNKNOWN"].includes(e.group_status),"group status");
  req(e.split==="quarantine"||(e.admission==="ADMITTED"&&e.group_status==="VERIFIED"&&sha(e.observable_sha256)&&sha(e.evaluator_sha256)),"unadmitted or unverified sample outside quarantine");
  if(e.split==="quarantine")continue;
  req(e.observable_sha256!==e.evaluator_sha256,"same observable/evaluator digest");
  req(e.observable_fields&&Array.isArray(e.observable_fields)&&e.observable_fields.length>0,"observable field inventory");
  req(e.observable_fields.every(f=>["initial_alert","log_corpus","asset_inventory","user_directory","ioc_enrichment","coverage","source_metadata"].includes(f)),"unexpected observable field / possible gold leakage");
  req(new Set(e.observable_fields).size===e.observable_fields.length,"duplicate observable field");
  one(sources,JSON.stringify([e.source_family,e.scenario_group]),e.split,"source family / scenario split leakage");
  one(groups,e.leakage_group,e.split,"cross-source group split leakage");
  one(digests,e.observable_sha256,e.split,"observable digest split leakage");
  one(digests,e.evaluator_sha256,e.split,"evaluator digest split leakage");
 }
 return {counts,qualified_heldout:m.entries.filter(e=>e.split==="heldout"&&e.adjudication==="HUMAN_INDEPENDENT").length};
}
export { validateSplitManifest };
