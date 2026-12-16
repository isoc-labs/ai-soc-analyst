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
 const all=uniq([...ac,...un],"alert overlap");
 const partialInventory=s.inventory_basis==="PARTIAL_INVENTORY";
 if(partialInventory){
  req(s.expected_total===null&&s.status==="PARTIAL","partial inventory requires unknown total and PARTIAL");
  req(!Object.hasOwn(s,"expected_real_alert_count")&&str(s.inventory_gap_claim_id)&&str(s.inventory_coverage_id),"partial inventory gap references");
 }else req(Number.isSafeInteger(s.expected_total)&&s.expected_total===all.length,"alert count");
 req(!un.length||s.status==="PARTIAL","unavailable alerts require PARTIAL");
 if(s.inventory_basis!==undefined&&!partialInventory){
  req(s.expected_real_alert_count===null&&s.status==="PARTIAL","export scope / real denominator");
  if(s.inventory_basis==="LAB_EVENT_EXPORT"){
   req(s.data_kind==="DEMO"&&all.length===0,"lab event export has no alert inventory");
  }else req(s.inventory_basis==="PUBLISHED_EXPORT"&&s.data_kind==="UNKNOWN","published export scope");

 }

 const ev=index(l.evidence,"evidence"),co=index(l.coverage,"coverage"),ob=index(l.observations,"observations"),cl=index(l.claims,"claims"),de=index(l.decisions,"decisions"),act=index(l.actions,"actions"),ent=index(l.entities,"entities");
 for(const e of ev.values()){req(str(e.source)&&str(e.record_id)&&/^[a-f0-9]{64}$/.test(e.local_sha256),"evidence metadata");enumOf(e.verification,["LOCAL_HASH_ONLY","MCP_HASH_MATCH"],"evidence verification");if(e.verification==="MCP_HASH_MATCH")req(e.source_sha256===e.local_sha256,"evidence digest mismatch")}
 for(const c of co.values()){req(str(c.source)&&str(c.filters)&&str(c.limitations)&&str(c.zone),"coverage metadata");enumOf(c.status,["PERFORMED","NOT_PERFORMED"],"coverage state");if(c.status==="PERFORMED")req(time(c.start)&&time(c.end)&&Date.parse(c.end)>=Date.parse(c.start)&&Number.isSafeInteger(c.result_count)&&c.result_count>=0,"coverage window/count");else req(c.result_count===null,"unperformed count")}
 for(const o of ob.values()){req(str(o.record_id)&&str(o.field)&&Object.hasOwn(o,"value")&&o.value!==null&&str(o.unit),"observation value/provenance");enumOf(o.source_type,["ORIGINAL","EMBEDDED","VENDOR_ASSERTION","ANALYST_OBSERVATION"],"source type");req(ent.has(o.entity_id),"observation entity");req(co.has(o.coverage_id)&&co.get(o.coverage_id).status==="PERFORMED","observation coverage");for(const k of ["original_time","display_time","capture_time"])req(o[k]===null||time(o[k]),"clock "+k);if(o.evidence_id!==null)req(ev.has(o.evidence_id),"observation evidence")}
 for(const c of cl.values()){req(ent.has(c.entity_id)&&str(c.statement),"claim entity/text");enumOf(c.status,["OBSERVED","INFERRED","SOURCE_ASSERTION","UNKNOWN"],"claim status");refs(c.observation_ids,ob,"claim evidence");refs(c.contrary_ids,ob,"contrary evidence");req(c.observation_ids.every(id=>!c.contrary_ids.includes(id)),"support/contrary overlap");req(Array.isArray(c.missing)&&c.missing.every(str),"missing discriminators");if(Object.hasOwn(c,"missing_localized")){
   const loc=c.missing_localized;
   req(loc&&typeof loc==="object"&&!Array.isArray(loc)&&Object.keys(loc).sort().join(",")==="EN,KO","missing discriminator language set");
   req(Array.isArray(loc.EN)&&JSON.stringify(loc.EN)===JSON.stringify(c.missing),"missing discriminator canonical EN mismatch");
   req(Array.isArray(loc.KO)&&loc.KO.length===c.missing.length&&loc.KO.every(str),"missing discriminator KO mapping");
  }if(c.status!=="UNKNOWN")req(c.observation_ids.length>0,"unsupported claim");if(c.status==="OBSERVED")req(c.observation_ids.some(id=>ob.get(id).source_type!=="VENDOR_ASSERTION"),"vendor assertion alone");if(c.status==="UNKNOWN")req(c.missing.length>0,"unknown without gap");req(typeof c.negative==="boolean","negative claim flag");if(c.negative){req(c.status!=="UNKNOWN","unknown is not negative finding");req(co.has(c.coverage_id)&&co.get(c.coverage_id).status==="PERFORMED"&&co.get(c.coverage_id).result_count===0,"negative claim coverage");req(c.observation_ids.some(id=>ob.get(id).coverage_id===c.coverage_id),"negative claim lineage")}}
 const seen=[];
 for(const d of de.values()){enumOf(d.scope_type,["CASE","ALERT","ENTITY_ACTION"],"decision scope");if(d.scope_type==="CASE")req(d.scope_id===s.case_id,"case decision identity");if(d.scope_type==="ALERT"){req(all.includes(d.scope_id),"unknown alert decision");seen.push(d.scope_id);if(un.includes(d.scope_id))req(d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN","unavailable alert verdict")}if(d.scope_type==="ENTITY_ACTION")req(ent.has(d.scope_id),"decision entity");enumOf(d.verdict,["TP","BP","FP","INCONCLUSIVE"],"verdict");enumOf(d.outcome,["NOT_APPLICABLE","ATTEMPT_OBSERVED","BLOCKED_OBSERVED","SUCCESS_CONFIRMED","UNKNOWN"],"outcome");enumOf(d.confidence,["HIGH","MEDIUM","LOW","UNKNOWN"],"confidence");refs(d.claim_ids,cl,"decision claims");req(str(d.rationale)&&d.claim_ids.length>0,"decision rationale");if(d.outcome==="SUCCESS_CONFIRMED"||d.outcome==="BLOCKED_OBSERVED")req(d.claim_ids.some(id=>cl.get(id).status==="OBSERVED"&&cl.get(id).entity_id===d.entity_id),"confirmed effect requires scoped observation");req(ent.has(d.entity_id),"decision entity")}
 req(new Set(seen).size===all.length&&seen.length===all.length,"decision accounting");req([...de.values()].filter(d=>d.scope_type==="CASE").length===1,"case decision count");
 if(partialInventory){
  const gap=cl.get(s.inventory_gap_claim_id), receipt=co.get(s.inventory_coverage_id);
  req(gap&&gap.status==="UNKNOWN"&&gap.missing.length>0,"partial inventory unknown claim");
  req(receipt&&receipt.status==="PERFORMED"&&receipt.result_count===all.length,"partial inventory receipt count");
  const caseDecision=[...de.values()].find(d=>d.scope_type==="CASE");
  req(caseDecision.outcome==="UNKNOWN"&&caseDecision.claim_ids.includes(gap.id),"partial inventory aggregate outcome");
  const local=[...de.values()].filter(d=>d.scope_type!=="CASE");
  req([...cl.values()].every(c=>!c.negative||c.coverage_id!==s.inventory_coverage_id),"partial inventory receipt is not negative event evidence");
  if(all.length===0){
   req(l.scope_contract==="1.0"&&local.length===0&&caseDecision.verdict==="INCONCLUSIVE","zero known alert IDs require strict inconclusive case-only scope");
   req(gap.observation_ids.some(id=>ob.get(id).coverage_id===receipt.id&&ob.get(id).source_type==="ANALYST_OBSERVATION"),"zero known IDs require observed inventory gap");
  }
  const hasTP=local.some(d=>d.verdict==="TP");
  const hasEffect=local.some(d=>["SUCCESS_CONFIRMED","BLOCKED_OBSERVED"].includes(d.outcome));
  req(caseDecision.verdict==="INCONCLUSIVE"||(caseDecision.verdict==="TP"&&hasTP),"partial inventory aggregate verdict");
  // A confirmed local effect must remain visible, without a whole-case conclusion.
  if(hasEffect)req(l.scope_contract==="1.0"&&caseDecision.verdict==="TP","partial inventory scoped effect requires strict scope");
 }
 for(const a of act.values()){req([a.priority,a.role_id,a.completion,a.escalation].every(str)&&ent.has(a.target_id),"action fields");req(a.state==="RECOMMENDED_NOT_EXECUTED","response state");refs(a.reason_claim_ids,cl,"action reasons");req(a.reason_claim_ids.length>0,"action reason")}
 req(act.size>0,"action register");
 if(partialInventory)req([...act.values()].some(a=>a.reason_claim_ids.includes(s.inventory_gap_claim_id)),"partial inventory requires gap action");
 if(s.inventory_basis==="PUBLISHED_EXPORT"){
  req([...ob.values()].every(o=>o.source_type!=="ORIGINAL"),"export-only original observation");
  req([...de.values()].every(d=>d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN"),"export-only unsupported decision");
 }

 if(s.inventory_basis==="LAB_EVENT_EXPORT"&&s.event_profile==="O365_FILE_ACTIVITY"){
  const ops=["FileAccessed","FileDownloaded","FileSyncDownloadedFull","MIXED"];
  const count=x=>Number.isSafeInteger(x)&&x>=0;
  const digest=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
  const keys=(o,k)=>o&&typeof o==="object"&&Object.keys(o).sort().join("|")===[...k].sort().join("|");
  const inv=s.event_inventory, fields=["source_rows","id_groups","conflicting_groups","exact_duplicate_rows","actor_conflict_groups"];
  req(keys(inv,fields)&&Object.values(inv).every(count)&&inv.source_rows>0,"O365 inventory");
  req(ev.size===0&&de.size===1&&[...de.values()].every(d=>d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN"),"O365 export outcome");
  const groups=[...ob.values()].filter(o=>o.field==="O365_ID_GROUP"),summaries=[...ob.values()].filter(o=>o.field==="O365_GROUP_SUMMARY");
  req(groups.length===inv.id_groups&&summaries.length===1&&ob.size===groups.length+1,"O365 observation inventory");
  uniq(groups.map(o=>o.record_id),"O365 group identities");
  const lines=new Set(),digests=new Set(),coverage=new Set(),entities=new Set();
  const totals=Object.fromEntries(ops.map(k=>[k,{rows:0,id_groups:0,conflicting_groups:0}]));
  let exact=0,conflicts=0,actors=0;
  for(const o of groups){
   const v=o.value;
   req(o.source_type==="EMBEDDED"&&o.original_time===null&&o.display_time===null&&o.capture_time===null&&o.evidence_id===null,"O365 source provenance");
   req(keys(v,["source_sha256","operation_consensus","variants","conflict"])&&digest(v.source_sha256)&&Array.isArray(v.variants)&&v.variants.length>0,"O365 group schema");
   digests.add(v.source_sha256);coverage.add(o.coverage_id);entities.add(o.entity_id);
   const payloads=new Set(),op=new Set(),actor=new Set(),seenPayloads=new Map();
   for(const x of v.variants){
    req(keys(x,["line","payload_sha256","operation","creation_time_raw","actor_alias","object_alias","client_alias"]),"O365 variant fields");
    req(count(x.line)&&x.line>=1&&x.line<=inv.source_rows&&!lines.has(x.line)&&digest(x.payload_sha256),"O365 source row identity");
    req(ops.slice(0,3).includes(x.operation)&&typeof x.creation_time_raw==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(x.creation_time_raw)&&Number.isFinite(Date.parse(x.creation_time_raw+"Z")),"O365 operation/raw clock");
    req(/^ACTOR-\d+$/.test(x.actor_alias)&&/^OBJECT-\d+$/.test(x.object_alias)&&(x.client_alias===null||/^CLIENT-\d+$/.test(x.client_alias)),"O365 aliases");
    const projection=JSON.stringify([x.operation,x.creation_time_raw,x.actor_alias,x.object_alias,x.client_alias]);
    req(!seenPayloads.has(x.payload_sha256)||seenPayloads.get(x.payload_sha256)===projection,"O365 same payload inconsistent projection");
    seenPayloads.set(x.payload_sha256,projection);lines.add(x.line);payloads.add(x.payload_sha256);op.add(x.operation);actor.add(x.actor_alias);
   }
   const consensus=op.size===1?[...op][0]:"MIXED", conflict=payloads.size>1;
   req(v.operation_consensus===consensus&&v.conflict===conflict,"O365 conflict/operation mismatch");
   exact+=v.variants.length-payloads.size;conflicts+=Number(conflict);actors+=Number(actor.size>1);
   totals[consensus].rows+=v.variants.length;totals[consensus].id_groups++;totals[consensus].conflicting_groups+=Number(conflict);
  }
  req(lines.size===inv.source_rows&&digests.size===1&&coverage.size===1&&entities.size===1&&exact===inv.exact_duplicate_rows&&conflicts===inv.conflicting_groups&&actors===inv.actor_conflict_groups,"O365 source accounting");
  const sum=summaries[0],v=sum.value;
  req(sum.source_type==="ANALYST_OBSERVATION"&&sum.original_time===null&&sum.display_time===null&&sum.capture_time===null&&sum.evidence_id===null&&coverage.has(sum.coverage_id)&&entities.has(sum.entity_id)&&co.get(sum.coverage_id).result_count===inv.source_rows,"O365 summary provenance");
  refs(sum.derived_from,ob,"O365 summary lineage");
  req(sum.derived_from.length===groups.length&&groups.every(o=>sum.derived_from.includes(o.id)),"O365 summary membership");
  req(keys(v,["inventory","operations"])&&keys(v.inventory,fields)&&fields.every(k=>v.inventory[k]===inv[k])&&keys(v.operations,ops)&&ops.every(k=>keys(v.operations[k],["rows","id_groups","conflicting_groups"])&&Object.keys(totals[k]).every(f=>v.operations[k][f]===totals[k][f])),"O365 summary counts");
 }else if(s.inventory_basis==="LAB_EVENT_EXPORT"){
  req(s.event_profile===undefined,"Unknown lab event profile");
  const inventory=s.event_inventory;
  req(inventory&&Object.keys(inventory).sort().join(",")==="duplicate_rows,source_rows,unique_events","event inventory fields");
  const count=x=>Number.isSafeInteger(x)&&x>=0;
  req(Object.values(inventory).every(count)&&inventory.unique_events>0&&inventory.source_rows===inventory.unique_events+inventory.duplicate_rows,"event inventory totals");
  req(ev.size===0&&[...de.values()].every(d=>d.verdict==="INCONCLUSIVE"&&d.outcome==="UNKNOWN"),"lab export cannot confirm incident outcome");
  const events=[...ob.values()].filter(o=>o.field==="CLOUDTRAIL_DELETEGROUP"),summaries=[...ob.values()].filter(o=>o.field==="API_RESULT_SUMMARY");
  req(events.length===inventory.unique_events&&events.length+summaries.length===ob.size&&summaries.length===2,"lab observation inventory");
  uniq(events.map(o=>o.record_id),"unique event aliases");
  const lines=new Set(),covered=new Set(),groups=new Set();
  for(const o of events){
   const v=o.value;
   req(o.source_type==="EMBEDDED"&&o.evidence_id===null&&time(o.original_time)&&o.display_time===null&&o.capture_time===null,"lab event provenance");
   req(v&&v.event_source==="iam.amazonaws.com"&&v.event_name==="DeleteGroup"&&/^[a-f0-9]{64}$/.test(v.source_sha256),"lab event source");
   req(Array.isArray(v.source_lines)&&v.source_lines.length&&v.source_lines.every(n=>count(n)&&n>0),"source line positions");
   for(const n of v.source_lines){const key=v.source_sha256+":"+n;req(!lines.has(key),"duplicate source line");lines.add(key)}
   req(v.response_elements_null===true&&str(v.request_alias),"event result provenance");
   req((v.api_result==="REJECTED_OR_FAILED"&&str(v.error_code))||(v.api_result==="NO_ERROR_RECORDED"&&v.error_code===null&&str(v.target_alias)),"event API result mismatch");
  }
  for(const o of summaries){
   req(o.source_type==="ANALYST_OBSERVATION"&&o.evidence_id===null&&o.original_time===null&&o.display_time===null&&o.capture_time===null,"summary provenance");
   req(!groups.has(o.entity_id),"duplicate cohort");groups.add(o.entity_id);
   refs(o.derived_from,ob,"summary derived refs");req(o.derived_from.length>0,"empty cohort");
   const members=o.derived_from.map(id=>ob.get(id)),v=o.value,errors=Object.create(null);
   let n=0,missing=0;
   for(const e of members){
    req(e.field==="CLOUDTRAIL_DELETEGROUP"&&e.entity_id===o.entity_id&&e.coverage_id===o.coverage_id&&!covered.has(e.id),"cohort membership");covered.add(e.id);
    req(e.value.api_result===v.api_result,"cohort result mismatch");
    const k=e.value.error_code??"ABSENT_OR_NULL";errors[k]=(errors[k]??0)+1;
    n+=e.value.source_lines.length;missing+=e.value.target_alias===null?1:0;
   }
   req(v.source_rows===n&&v.unique_events===members.length&&v.duplicate_rows===n-members.length&&v.null_response_elements===members.length&&v.missing_target_records===missing,"cohort count mismatch");
   req(Object.keys(errors).length===Object.keys(v.error_codes).length&&Object.entries(errors).every(([k,n])=>v.error_codes[k]===n),"cohort error counts");
   req(co.get(o.coverage_id).result_count===n,"cohort coverage count");
   req([...de.values()].filter(d=>d.scope_type==="ENTITY_ACTION"&&d.entity_id===o.entity_id&&d.scope_id===o.entity_id&&d.api_result_summary_id===o.id).length===1,"cohort decision accounting");
  }
  req(covered.size===events.length&&lines.size===inventory.source_rows,"source row accounting");
  req(new Set(summaries.map(o=>o.value.api_result)).size===2,"contrast result classes");
  req([...de.values()].filter(d=>d.scope_type==="ENTITY_ACTION").length===summaries.length,"extra cohort decision");
 }
 const views=l.views;req(views&&Object.keys(views).sort().join(",")==="EN,KO","language set");
 for(const lang of ["KO","EN"]){req(Object.keys(views[lang]).sort().join(",")==="analyst,customer,executive","audience set");for(const v of Object.values(views[lang])){refs(v.claim_ids,cl,"view claims");refs(v.action_ids,act,"view actions");refs(v.decision_ids,de,"view decisions");req(v.claim_ids.length&&v.action_ids.length&&v.decision_ids.length,"empty view");req(Object.keys(v.claim_text).sort().join("|")===[...v.claim_ids].sort().join("|")&&Object.values(v.claim_text).every(str),"claim text mapping");req(Object.keys(v.action_text).sort().join("|")===[...v.action_ids].sort().join("|")&&Object.values(v.action_text).every(str),"action text mapping")}}
 for(const audience of ["analyst","customer","executive"]){for(const k of ["claim_ids","action_ids","decision_ids"])req(JSON.stringify(views.KO[audience][k])===JSON.stringify(views.EN[audience][k]),"KO/EN "+audience+" "+k)}
 req(views.KO.analyst.claim_ids.length===cl.size&&views.KO.analyst.decision_ids.length===de.size&&views.KO.analyst.action_ids.length===act.size,"analyst completeness");
 if(partialInventory)for(const lang of ["KO","EN"])for(const v of Object.values(views[lang])){
  req(v.claim_ids.includes(s.inventory_gap_claim_id),"view omits inventory gap");
  req(v.decision_ids.some(id=>de.get(id).scope_type==="CASE")&&new Set(v.decision_ids.filter(id=>de.get(id).scope_type==="ALERT").map(id=>de.get(id).scope_id)).size===all.length,"view omits known alert");
  req(v.action_ids.some(id=>act.get(id).reason_claim_ids.includes(s.inventory_gap_claim_id)),"view omits inventory gap action");
  if(l.scope_contract==="1.0")for(const d of de.values())if(d.scope_type!=="CASE"&&["SUCCESS_CONFIRMED","BLOCKED_OBSERVED"].includes(d.outcome))req(v.decision_ids.includes(d.id)&&v.claim_ids.includes(d.effect_claim_id),"view omits scoped effect");
 }
 return {alerts:all.length,observations:ob.size,claims:cl.size,decisions:de.size,actions:act.size,views:6};
}
export { validateLedger };
