// Evaluator-side arithmetic only. No admission, reviewer authentication or release authority.
import {createHash} from "node:crypto";
import {validateSplitManifest} from "./validate_split_manifest.mjs";
const classes=["TP","BP","FP"];
const labels=[...classes,"INCONCLUSIVE"];
const outcomes=[...labels,"NO_RESULT"];
const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const str=x=>typeof x==="string"&&x.trim().length>0;
const req=(x,m)=>{if(!x)throw Error(m)};
const digest=x=>createHash("sha256").update(x).digest("hex");
const ratio=(a,b)=>b===0?null:a/b;
function index(rows,ids,name){
  req(Array.isArray(rows)&&rows.length===ids.size,name+" cohort size");
  const out=new Map();
  for(const row of rows){req(row&&ids.has(row.id)&&!out.has(row.id),name+" unexpected/duplicate case");out.set(row.id,row);}
  return out;
}
export function pairedVerdictMetrics({manifest,gold,baseline,candidate,mode}){
  req(["SYNTHETIC_TEST","INDEPENDENT_RECEIPTS"].includes(mode),"explicit mode");
  validateSplitManifest(manifest);
  const held=manifest.entries.filter(e=>e.split==="heldout");
  req(held.length>0,"empty heldout cohort");
  for(const e of held){
    req(e.adjudication==="HUMAN_INDEPENDENT","unqualified heldout");
    req(mode==="SYNTHETIC_TEST"?e.data_kind==="SYNTHETIC":e.data_kind!=="SYNTHETIC","mixed or unsupported data kind");
  }
  const ids=new Set(held.map(e=>e.id));
  const g=index(gold,ids,"gold");
  const goldLabels=new Map();
  for(const e of held){
    const row=g.get(e.id);
    req(typeof row.evaluator_text==="string"&&digest(row.evaluator_text)===e.evaluator_sha256,"evaluator bytes mismatch");
    const parsed=JSON.parse(row.evaluator_text);
    req(parsed.id===e.id&&labels.includes(parsed.verdict)&&str(parsed.adjudication_ref),"gold verdict/receipt");
    goldLabels.set(e.id,parsed.verdict);
  }
  function run(r){
    req(r&&str(r.run_id)&&str(r.model_revision)&&str(r.method_revision),"run identity");
    const rows=index(r.predictions,ids,"prediction");
    const matrix=Object.fromEntries(labels.map(l=>[l,Object.fromEntries(outcomes.map(o=>[o,0]))]));
    for(const e of held){
      const p=rows.get(e.id);
      req(p.observable_sha256===e.observable_sha256,"observable digest mismatch");
      req(outcomes.includes(p.verdict),"prediction verdict");
      if(p.verdict==="NO_RESULT")req(str(p.failure_ref)&&p.report_sha256===null,"failed result receipt");
      else req(sha(p.report_sha256)&&str(p.result_ref),"prediction report receipt");
      matrix[goldLabels.get(e.id)][p.verdict]++;
    }
    const sum=xs=>xs.reduce((a,b)=>a+b,0);
    const known=sum(classes.map(l=>sum(Object.values(matrix[l]))));
    const unknown=sum(Object.values(matrix.INCONCLUSIVE));
    const total=known+unknown;
    const scores=Object.fromEntries(classes.map(l=>{
      const tp=matrix[l][l],support=sum(Object.values(matrix[l]));
      const fp=sum(classes.filter(c=>c!==l).map(c=>matrix[c][l]));
      const fn=support-tp;
      return [l,{support,tp,fp,fn,precision:ratio(tp,tp+fp),recall:ratio(tp,support),f1:support===0?null:ratio(2*tp,2*tp+fp+fn)}];
    }));
    const macro=classes.every(l=>scores[l].support>0)?sum(classes.map(l=>scores[l].f1))/3:null;
    const knownAbstain=sum(classes.map(l=>matrix[l].INCONCLUSIVE));
    const knownFailure=sum(classes.map(l=>matrix[l].NO_RESULT));
    const failure=knownFailure+matrix.INCONCLUSIVE.NO_RESULT;
    const abstain=knownAbstain+matrix.INCONCLUSIVE.INCONCLUSIVE;
    return {run_id:r.run_id,model_revision:r.model_revision,method_revision:r.method_revision,matrix,per_class:scores,
      macro_f1_known_gold:macro,known_gold_count:known,inconclusive_gold_count:unknown,
      known_gold_accuracy:ratio(sum(classes.map(l=>matrix[l][l])),known),
      known_gold_decisive_coverage:ratio(known-knownAbstain-knownFailure,known),
      result_coverage:ratio(total-failure,total),abstention_rate:ratio(abstain,total),no_result_rate:ratio(failure,total),
      inconclusive_gold_abstention_rate:ratio(matrix.INCONCLUSIVE.INCONCLUSIVE,unknown),
      inconclusive_gold_decisive_rate:ratio(sum(classes.map(l=>matrix.INCONCLUSIVE[l])),unknown)};
  }
  req(baseline?.run_id!==candidate?.run_id,"same run identity");
  const a=run(baseline),b=run(candidate);
  return {mode,case_count:held.length,baseline:a,candidate:b,
    macro_f1_delta:a.macro_f1_known_gold===null||b.macro_f1_known_gold===null?null:b.macro_f1_known_gold-a.macro_f1_known_gold,
    status:"ARITHMETIC_ONLY",independent_evaluation_established:false,release_eligible:false};
}
