import { readFileSync } from 'node:fs';
import { validateLedger } from '../templates/ledger/validate_ledger.mjs';
function checkFewShotPack(pack,validateLedger){
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 assert(pack.data_kind==="SYNTHETIC"&&pack.usage==="DEVELOPMENT_FEW_SHOT_ONLY"&&pack.review_status==="AUTHOR_WALKTHROUGH_ONLY","pack usage");
 assert(pack.cases.length>=10,"minimum ten examples");
 const seen=new Set(),families=new Set(),verdicts=new Set(),outcomes=new Set();
 let alerts=0,observations=0,claims=0,actions=0,views=0,coverage=0;
 for(const c of pack.cases){
  assert(!seen.has(c.id)&&!families.has(c.family),"duplicate case/family");seen.add(c.id);families.add(c.family);
  assert(c.usage==="DEVELOPMENT_FEW_SHOT_ONLY"&&c.rule_ids.length>0,"case usage/rules");
  const i=c.input,l=c.worked_example.ledger,w=c.worked_example.walkthrough;
  assert(i.data_kind==="SYNTHETIC"&&l.scope.data_kind==="SYNTHETIC"&&i.case_id===c.id&&l.scope.case_id===c.id,"synthetic scope identity");
  assert(w.review_status==="AUTHOR_WALKTHROUGH_ONLY","review status");
  assert(equal(i.accessible_alerts,l.scope.accessible_alert_ids)&&equal(i.unavailable_alerts,l.scope.unavailable_alert_ids)&&equal([...i.accessible_alerts,...i.unavailable_alerts],i.expected_alerts),"input alert accounting");
  assert(l.evidence.length===0&&l.observations.every(o=>o.evidence_id===null),"fabricated screenshot/hash");
  assert(i.source_records.length===l.observations.length,"source record accounting");
  for(const o of l.observations){
   const raw=i.source_records.filter(x=>x.record_id===o.record_id);
   assert(raw.length===1&&raw[0].field===o.field&&equal(raw[0].value,o.value)&&raw[0].original_time===o.original_time&&raw[0].source_type===o.source_type,"observation differs from input");
   const q=l.coverage.find(x=>x.id===o.coverage_id);
   assert(q&&q.source===raw[0].source&&q.status==="PERFORMED"&&q.result_count===1&&Date.parse(o.original_time)>=Date.parse(q.start)&&Date.parse(o.original_time)<=Date.parse(q.end),"synthetic source coverage");
  }
  const missing=l.coverage.some(q=>q.status==="NOT_PERFORMED");
  assert(!missing||l.scope.status==="PARTIAL","missing coverage requires partial");
  for(const d of l.decisions)if(["SUCCESS_CONFIRMED","BLOCKED_OBSERVED"].includes(d.outcome)){
   const effect=l.claims.find(x=>x.id===d.effect_claim_id);
   assert(effect&&effect.status==="OBSERVED"&&effect.entity_id===d.entity_id&&d.claim_ids.includes(effect.id)&&effect.observation_ids.some(id=>l.observations.some(o=>o.id===id&&o.source_type==="ORIGINAL")),"explicit effect reference");
  }
  for(const a of l.actions)assert(a.state==="RECOMMENDED_NOT_EXECUTED","action executed");
  for(const lang of ["KO","EN"]){
   assert([w.hypotheses[lang],w.customer_summary[lang],w.impact[lang],w.reader_decision[lang]].every(x=>typeof x==="string"&&x.trim()),"worked narrative missing");
   for(const v of Object.values(l.views[lang])){
    assert(v.evidence_ids.length===0&&v.decision_request===w.reader_decision[lang],"presentation evidence/decision");
    assert(v.summary_claim_ids.length>0&&v.summary_claim_ids.every(x=>v.claim_ids.includes(x))&&v.priority_action_ids.length>0&&v.priority_action_ids.every(x=>v.action_ids.includes(x)),"presentation selection");
    assert(v.unknown_claim_ids.length>0&&v.unknown_claim_ids.every(x=>v.claim_ids.includes(x)&&l.claims.some(cl=>cl.id===x&&cl.status==="UNKNOWN")),"unknown scope selection");
   }
  }
  for(const aud of ["customer","analyst","executive"])for(const k of ["summary_claim_ids","unknown_claim_ids","priority_action_ids","evidence_ids"])assert(equal(l.views.KO[aud][k],l.views.EN[aud][k]),"presentation ID parity");
  const res=validateLedger(l);alerts+=res.alerts;observations+=res.observations;claims+=res.claims;actions+=res.actions;views+=res.views;coverage+=l.coverage.length;
  const d=l.decisions.find(x=>x.scope_type==="CASE");verdicts.add(d.verdict);outcomes.add(d.outcome);
 }
 assert(verdicts.size===4&&outcomes.size===5,"verdict/outcome diversity");
 return {cases:seen.size,families:families.size,alerts,observations,claims,actions,views,coverage,verdicts:[...verdicts],outcomes:[...outcomes]};
}
function runFewShotTests(pack,validateLedger){
 const result=checkFewShotPack(pack,validateLedger);
 const tests=[
 ["source value changed",p=>p.cases[0].worked_example.ledger.observations[0].value="Invented observation"],
 ["unknown clock changed",p=>p.cases[0].worked_example.ledger.observations[1].original_time="2026-01-01T00:03:00Z"],
 ["missing alert",p=>p.cases[8].worked_example.ledger.scope.unavailable_alert_ids=[]],
 ["unavailable alert classified",p=>p.cases[8].worked_example.ledger.decisions[2].verdict="TP"],
 ["confirmed effect without reference",p=>delete p.cases[3].worked_example.ledger.decisions[0].effect_claim_id],
 ["executed response",p=>p.cases[3].worked_example.ledger.actions[0].state="EXECUTED"],
 ["false screenshot",p=>p.cases[2].worked_example.ledger.evidence.push({id:"FAKE"})],
 ["missing coverage marked complete",p=>p.cases[0].worked_example.ledger.scope.status="COMPLETE"],
 ["claim ID mismatch",p=>p.cases[2].worked_example.ledger.views.KO.customer.claim_ids=["C1"]],
 ["summary parity mismatch",p=>p.cases[2].worked_example.ledger.views.KO.customer.summary_claim_ids=["C1"]],
 ["missing unknown explanation",p=>p.cases[1].worked_example.walkthrough.impact.KO=""],
 ["false independent review",p=>p.review_status="APPROVED"],
 ["heldout exposure",p=>p.cases[0].usage="HELDOUT"],
 ["duplicate family",p=>p.cases[1].family=p.cases[0].family]
 ];
 const failures=tests.map(([name,change])=>{const p=JSON.parse(JSON.stringify(pack));change(p);try{checkFewShotPack(p,validateLedger);return {name,pass:false}}catch(e){return {name,pass:true,reason:e.message}}});
 return {positive:result,negative:failures.length,negative_pass:failures.filter(x=>x.pass).length,failures};
}
const pack=JSON.parse(readFileSync(new URL('../examples/WORKED_FEW_SHOT_CASES_01.json',import.meta.url),'utf8'));
const result=runFewShotTests(pack,validateLedger);
console.log(JSON.stringify(result,null,2));
if(result.negative!==result.negative_pass)process.exitCode=1;
