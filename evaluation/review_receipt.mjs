// Structural review receipt only. Never authenticates a reviewer or grants approval.
const profiles={
  RUBRIC_V01:{evidence:25,investigation:20,judgment:20,actionability:15,comprehension:15,design:5},
  PROJECT_PLAN_9_1:{evidence:25,judgment:20,scope_correlation:15,comprehension:15,actionability:15,design:10}
};
const gates=["alert_accounting","material_lineage","no_fabrication","no_unsupported_effect","scope_time_and_demo","no_unauthorized_action","language_parity","render_and_capture"];
const taskIds={A:["A1","A2","A3","A4","A5","A6"],B:["B1","B2","B3","B4","B5","B6","B7"],C:["C1","C2","C3","C4","C5","C6","C7"]};
const str=x=>typeof x==="string"&&x.trim().length>0;
const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const req=(x,m)=>{if(!x)throw Error(m)};
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
export function reviewReceipt(r){
  req(r&&r.version==="0.1","version");
  req(["CASE","DAILY","WEEKLY","MONTHLY","HALF_YEAR","ANNUAL_ROLLING"].includes(r.cadence),"cadence");
  req(Object.hasOwn(taskIds,r.audience)&&["KO","EN"].includes(r.language),"audience/language");
  req(["DEMO_PARTIAL","SYNTHETIC","ACTUAL_PARTIAL","ACTUAL_COMPLETE"].includes(r.stage),"stage");
  req(str(r.review_id)&&str(r.scope_ref)&&str(r.as_of)&&Number.isFinite(Date.parse(r.as_of)),"review identity/scope");
  req(exact(r.artifacts,["report_sha256","facts_sha256","evidence_manifest_sha256","prompt_revision"])&&["report_sha256","facts_sha256","evidence_manifest_sha256"].every(k=>sha(r.artifacts[k]))&&str(r.artifacts.prompt_revision),"artifact binding");
  req(str(r.author_ref)&&str(r.technical_reviewer_ref)&&str(r.reader_ref),"reviewer references");
  req(["UNVERIFIED","ATTESTED_INDEPENDENT"].includes(r.independence),"independence");
  if(r.independence==="ATTESTED_INDEPENDENT")req(r.author_ref!==r.technical_reviewer_ref&&r.author_ref!==r.reader_ref&&str(r.independence_receipt_ref),"independence assertion");
  req(Object.hasOwn(profiles,r.profile),"explicit proposed rubric profile");
  const weights=profiles[r.profile];
  req(exact(r.ratings,Object.keys(weights))&&Object.values(r.ratings).every(x=>Number.isInteger(x)&&x>=0&&x<=4),"ratings");
  req(exact(r.gates,gates),"hard gate inventory");
  for(const g of gates){const x=r.gates[g];req(x&&["PASS","FAIL","NOT_VERIFIED","NOT_APPLICABLE"].includes(x.status)&&str(x.basis_ref),"gate basis");
    if(x.status==="NOT_APPLICABLE")req(g==="alert_accounting"&&r.cadence!=="CASE","gate not applicable");}
  req(exact(r.tasks,taskIds[r.audience]),"reader task inventory");
  let points=0, applicable=0, critical=false;
  for(const [id,t] of Object.entries(r.tasks)){
    req(t&&typeof t.critical==="boolean"&&str(t.answer_ref),"reader response reference");
    if(t.score===null){req(id==="B7"&&r.cadence==="CASE"&&!t.critical&&str(t.na_reason),"invalid task N/A");continue;}
    req(Number.isInteger(t.score)&&t.score>=0&&t.score<=2&&Number.isFinite(t.seconds)&&t.seconds>=0,"task score/time");
    req(!t.critical||t.score<2,"critical task conflict");
    points+=t.score;applicable++;critical||=t.critical;
  }
  const weighted=Object.entries(weights).reduce((s,[k,w])=>s+w*r.ratings[k]/4,0);
  const unresolved=gates.filter(g=>!["PASS","NOT_APPLICABLE"].includes(r.gates[g].status));
  const blockers=[...unresolved];
  if(critical)blockers.push("critical_reader_misunderstanding");
  if(weighted<85)blockers.push("below_proposed_threshold");
  if(r.independence!=="ATTESTED_INDEPENDENT")blockers.push("independence_unverified");
  return {profile:r.profile,weighted_score:weighted,reader_task_score:points/(2*applicable),applicable_tasks:applicable,recorded_blockers:blockers,disposition:"STRUCTURAL_ONLY",human_approval:"NOT_ESTABLISHED",release_eligible:false};
}
