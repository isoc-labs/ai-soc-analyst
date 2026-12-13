// Structural validation only: no semantic entailment or file-byte verification.
function validateLedger(l){
 const fail=m=>{throw new Error(m)};
 const req=(b,m)=>{if(!b)fail(m)};
 const str=x=>typeof x==="string"&&x.trim().length>0;
 const arr=(x,m)=>{req(Array.isArray(x),m);return x};
 const uniq=(x,m)=>{arr(x,m);req(x.every(str)&&new Set(x).size===x.length,m);return x};
 const index=(rows,name)=>{arr(rows,name);const ids=uniq(rows.map(x=>x.id),name+" IDs");return new Map(ids.map((id,i)=>[id,rows[i]]))};
 const refs=(x,map,m)=>{uniq(x,m);req(x.every(id=>map.has(id)),m)};
 const enumOf=(x,allowed,m)=>req(allowed.includes(x),m);
 const time=x=>str(x)&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x));
 req(l&&l.version==="0.4","ledger version");
 const s=l.scope;req(s&&[s.case_id,s.site,s.tenant,s.source_zone].every(str)&&time(s.snapshot),"scope");
 enumOf(s.data_kind,["LIVE","DEMO","REPLAY","UNKNOWN","SYNTHETIC"],"data kind");
 enumOf(s.status,["PARTIAL","COMPLETE"],"scope status");
 const ac=uniq(s.accessible_alert_ids,"accessible alert IDs"),un=uniq(s.unavailable_alert_ids,"unavailable alert IDs");
 const all=uniq([...ac,...un],"alert overlap");req(Number.isSafeInteger(s.expected_total)&&s.expected_total===all.length,"alert count");
 req(!un.length||s.status==="PARTIAL","unavailable alerts require PARTIAL");
 if(s.inventory_basis!==undefined){
  req(s.inventory_basis==="PUBLISHED_EXPORT"&&s.expected_real_alert_count===null&&s.status==="PARTIAL"&&s.data_kind==="UNKNOWN","published export scope / real denominator");
 }

 const ev=index(l.evidence,"evidence"),co=index(l.coverage,"coverage"),ob=index(l.observations,"observations"),cl=index(l.claims,"claims"),de=index(l.decisions,"decisions"),act=index(l.actions,"actions"),ent=index(l.entities,"entities");
 for(const e of ev.values()){req(str(e.source)&&str(e.record_id)&&/^[a-f0-9]{64}$/.test(e.local_sha256),"evidence metadata");enumOf(e.verification,["LOCAL_HASH_ONLY","MCP_HASH_MATCH"],"evidence verification");if(e.verification==="MCP_HASH_MATCH")req(e.source_sha256===e.local_sha256,"evidence digest mismatch")}
 for(const c of co.values()){req(str(c.source)&&str(c.filters)&&str(c.limitations)&&str(c.zone),"coverage metadata");enumOf(c.status,["PERFORMED","NOT_PERFORMED"],"coverage state");if(c.status==="PERFORMED")req(time(c.start)&&time(c.end)&&Date.parse(c.end)>=Date.parse(c.start)&&Number.isSafeInteger(c.result_count)&&c.result_count>=0,"coverage window/count");else req(c.result_count===null,"unperformed count")}
 for(const o of ob.values()){req(str(o.record_id)&&str(o.field)&&Object.hasOwn(o,"value")&&o.value!==null&&str(o.unit),"observation value/provenance");enumOf(o.source_type,["ORIGINAL","EMBEDDED","VENDOR_ASSERTION","ANALYST_OBSERVATION"],"source type");req(ent.has(o.entity_id),"observation entity");req(co.has(o.coverage_id)&&co.get(o.coverage_id).status==="PERFORMED","observation coverage");for(const k of ["original_time","display_time","capture_time"])req(o[k]===null||time(o[k]),"clock "+k);if(o.evidence_id!==null)req(ev.has(o.evidence_id),"observation evidence")}
 for(const c of cl.values()){req(ent.has(c.entity_id)&&str(c.statement),"claim entity/text");enumOf(c.status,["OBSERVED","INFERRED","SOURCE_ASSERTION","UNKNOWN"],"claim status");refs(c.observation_ids,ob,"claim evidence");refs(c.contrary_ids,ob,"contrary evidence");req(c.observation_ids.every(id=>!c.contrary_ids.includes(id)),"support/contrary overlap");req(Array.isArray(c.missing)&&c.missing.every(str),"missing discriminators");if(c.status!=="UNKNOWN")req(c.observation_ids.length>0,"unsupported claim");if(c.status==="OBSERVED")req(c.observation_ids.some(id=>ob.get(id).source_type!=="VENDOR_ASSERTION"),"vendor assertion alone");if(c.status==="UNKNOWN")req(c.missing.length>0,"unknown without gap");req(typeof c.negative==="boolean","negative claim flag");if(c.negative){req(c.status!=="UNKNOWN","unknown is not negative finding");req(co.has(c.coverage_id)&&co.get(c.coverage_id).status==="PERFORMED"&&co.get(c.coverage_id).result_count===0,"negative claim coverage");req(c.observation_ids.some(id=>ob.get(id).coverage_id===c.coverage_id),"negative claim lineage")}}
 const seen=[];
 for(const d of de.values()){enumOf(d.scope_type,["CASE","ALERT","ENTITY_ACTION"],"decision scope");if(d.scope_type==="CASE")req(d.scope_id===s.case_id,"case decision identity");if(d.scope_type==="ALERT"){req(all.includes(d.scope_id),"unknown alert decision");seen.push(d.scope_id);if(un.includes(d.scope_id))req(d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN","unavailable alert verdict")}if(d.scope_type==="ENTITY_ACTION")req(ent.has(d.scope_id),"decision entity");enumOf(d.verdict,["TP","BP","FP","INCONCLUSIVE"],"verdict");enumOf(d.outcome,["NOT_APPLICABLE","ATTEMPT_OBSERVED","BLOCKED_OBSERVED","SUCCESS_CONFIRMED","UNKNOWN"],"outcome");enumOf(d.confidence,["HIGH","MEDIUM","LOW","UNKNOWN"],"confidence");refs(d.claim_ids,cl,"decision claims");req(str(d.rationale)&&d.claim_ids.length>0,"decision rationale");if(d.outcome==="SUCCESS_CONFIRMED"||d.outcome==="BLOCKED_OBSERVED")req(d.claim_ids.some(id=>cl.get(id).status==="OBSERVED"&&cl.get(id).entity_id===d.entity_id),"confirmed effect requires scoped observation");req(ent.has(d.entity_id),"decision entity")}
 req(new Set(seen).size===all.length&&seen.length===all.length,"decision accounting");req([...de.values()].filter(d=>d.scope_type==="CASE").length===1,"case decision count");
 for(const a of act.values()){req([a.priority,a.role_id,a.completion,a.escalation].every(str)&&ent.has(a.target_id),"action fields");req(a.state==="RECOMMENDED_NOT_EXECUTED","response state");refs(a.reason_claim_ids,cl,"action reasons");req(a.reason_claim_ids.length>0,"action reason")}
 req(act.size>0,"action register");
 if(s.inventory_basis==="PUBLISHED_EXPORT"){
  req([...ob.values()].every(o=>o.source_type!=="ORIGINAL"),"export-only original observation");
  req([...de.values()].every(d=>d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN"),"export-only unsupported decision");
 }

 const views=l.views;req(views&&Object.keys(views).sort().join(",")==="EN,KO","language set");
 for(const lang of ["KO","EN"]){req(Object.keys(views[lang]).sort().join(",")==="analyst,customer,executive","audience set");for(const v of Object.values(views[lang])){refs(v.claim_ids,cl,"view claims");refs(v.action_ids,act,"view actions");refs(v.decision_ids,de,"view decisions");req(v.claim_ids.length&&v.action_ids.length&&v.decision_ids.length,"empty view");req(Object.keys(v.claim_text).sort().join("|")===[...v.claim_ids].sort().join("|")&&Object.values(v.claim_text).every(str),"claim text mapping");req(Object.keys(v.action_text).sort().join("|")===[...v.action_ids].sort().join("|")&&Object.values(v.action_text).every(str),"action text mapping")}}
 for(const audience of ["analyst","customer","executive"]){for(const k of ["claim_ids","action_ids","decision_ids"])req(JSON.stringify(views.KO[audience][k])===JSON.stringify(views.EN[audience][k]),"KO/EN "+audience+" "+k)}
 req(views.KO.analyst.claim_ids.length===cl.size&&views.KO.analyst.decision_ids.length===de.size&&views.KO.analyst.action_ids.length===act.size,"analyst completeness");
 return {alerts:all.length,observations:ob.size,claims:cl.size,decisions:de.size,actions:act.size,views:6};
}
export { validateLedger };
