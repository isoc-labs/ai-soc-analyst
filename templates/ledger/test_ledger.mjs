import { validateLedger } from './validate_ledger.mjs';
function fixture(){
 const v=(lang)=>({claim_ids:["C1","C2"],decision_ids:["D1","D2"],action_ids:["A1"],claim_text:lang==="KO"?{C1:"원격 통신 관측",C2:"승인 미확인"}:{C1:"Remote connection observed",C2:"Authorization unknown"},action_text:{A1:lang==="KO"?"대상 로그와 승인 확인":"Verify target logs and approval"}});
 return {version:"0.4",scope:{case_id:"SYN-LEDGER",site:"fictional",tenant:"fictional",source_zone:"UTC",snapshot:"2026-01-01T00:10:00Z",data_kind:"SYNTHETIC",status:"PARTIAL",accessible_alert_ids:["AL1"],unavailable_alert_ids:[],expected_total:1},entities:[{id:"H1"}],evidence:[{id:"E1",source:"synthetic metadata only",record_id:"SYN1",local_sha256:"a".repeat(64),verification:"LOCAL_HASH_ONLY"}],coverage:[{id:"Q1",source:"synthetic network",filters:"case scope",limitations:"endpoint not examined",zone:"UTC",status:"PERFORMED",start:"2026-01-01T00:00:00Z",end:"2026-01-01T00:10:00Z",result_count:1},{id:"Q2",source:"synthetic endpoint",filters:"target",limitations:"not available",zone:"UTC",status:"NOT_PERFORMED",result_count:null}],observations:[{id:"O1",record_id:"SYN1",field:"connection",value:"observed",unit:"none",entity_id:"H1",coverage_id:"Q1",source_type:"EMBEDDED",original_time:"2026-01-01T00:01:00Z",display_time:null,capture_time:null,evidence_id:"E1"}],claims:[{id:"C1",entity_id:"H1",statement:"Remote connection observed",status:"OBSERVED",observation_ids:["O1"],contrary_ids:[],missing:[],negative:false},{id:"C2",entity_id:"H1",statement:"Authorization unknown",status:"UNKNOWN",observation_ids:[],contrary_ids:[],missing:["approval record"],negative:false}],decisions:[{id:"D1",scope_type:"CASE",scope_id:"SYN-LEDGER",entity_id:"H1",verdict:"INCONCLUSIVE",outcome:"UNKNOWN",confidence:"LOW",claim_ids:["C1","C2"],rationale:"Authorization and outcome not established"},{id:"D2",scope_type:"ALERT",scope_id:"AL1",entity_id:"H1",verdict:"INCONCLUSIVE",outcome:"UNKNOWN",confidence:"LOW",claim_ids:["C1","C2"],rationale:"Missing target evidence"}],actions:[{id:"A1",priority:"P1",role_id:"SOC",target_id:"H1",reason_claim_ids:["C2"],completion:"Approval and target logs",escalation:"Unauthorized activity verified",state:"RECOMMENDED_NOT_EXECUTED"}],views:{KO:{customer:v("KO"),analyst:v("KO"),executive:v("KO")},EN:{customer:v("EN"),analyst:v("EN"),executive:v("EN")}}};
}
function runTests(){
 const translated=fixture();
 translated.claims[1].missing_localized={EN:["approval record"],KO:["승인 기록"]};
 validateLedger(translated);
 const cases=[
 ["count",l=>l.scope.expected_total=2],
 ["overlap",l=>{l.scope.unavailable_alert_ids=["AL1"];l.scope.expected_total=2}],
 ["unavailable-complete",l=>{l.scope.accessible_alert_ids=[];l.scope.unavailable_alert_ids=["AL1"];l.scope.status="COMPLETE"}],
 ["unavailable-verdict",l=>{l.scope.accessible_alert_ids=[];l.scope.unavailable_alert_ids=["AL1"];l.decisions[1].verdict="FP"}],
 ["duplicate-observation",l=>l.observations.push({...l.observations[0]})],
 ["unperformed-count",l=>l.coverage[1].result_count=0],
 ["observation-unperformed",l=>l.observations[0].coverage_id="Q2"],
 ["invalid-time",l=>l.observations[0].original_time="2026-01-01"],
 ["missing-evidence",l=>l.observations[0].evidence_id="E404"],
 ["unverified-source-hash",l=>l.evidence[0].verification="MCP_HASH_MATCH"],
 ["dangling-claim-reference",l=>l.claims[0].observation_ids=["O404"]],
 ["unsupported-observed",l=>l.claims[0].observation_ids=[]],
 ["vendor-only-observed",l=>l.observations[0].source_type="VENDOR_ASSERTION"],
 ["unknown-no-gap",l=>l.claims[1].missing=[]],
 ["missing-localized-null",l=>l.claims[1].missing_localized=null],
 ["missing-localized-language",l=>l.claims[1].missing_localized={EN:["approval record"],KO:["승인 기록"],JA:[]}],
 ["missing-localized-stale-en",l=>l.claims[1].missing_localized={EN:["different record"],KO:["승인 기록"]}],
 ["missing-localized-short-ko",l=>l.claims[1].missing_localized={EN:["approval record"],KO:[]}],
 ["missing-localized-blank-ko",l=>l.claims[1].missing_localized={EN:["approval record"],KO:[" "]}],
 ["missing-localized-extra-ko",l=>l.claims[1].missing_localized={EN:["approval record"],KO:["승인 기록","추가 조건"]}],
 ["negative-unperformed",l=>{l.claims[0].negative=true;l.claims[0].coverage_id="Q2"}],
 ["negative-nonzero",l=>{l.claims[0].negative=true;l.claims[0].coverage_id="Q1"}],
 ["decision-unknown-alert",l=>l.decisions[1].scope_id="AL404"],
 ["missing-alert-decision",l=>l.decisions.pop()],
 ["unsupported-confirmed",l=>{l.decisions[0].outcome="SUCCESS_CONFIRMED";l.decisions[0].claim_ids=["C2"]}],
 ["executed-action",l=>l.actions[0].state="EXECUTED"],
 ["blank-owner",l=>l.actions[0].role_id=" "],
 ["language-extra",l=>l.views.JA=l.views.EN],
 ["claim-parity",l=>{l.views.EN.customer.claim_ids=["C1"];delete l.views.EN.customer.claim_text.C2}],
 ["action-text-missing",l=>delete l.views.KO.executive.action_text.A1],
 ["decision-parity",l=>l.views.EN.customer.decision_ids=["D1"]],
 ["analyst-incomplete",l=>{for(const lang of ["KO","EN"]){l.views[lang].analyst.claim_ids=["C1"];delete l.views[lang].analyst.claim_text.C2}}]
 ];
 const exportFixture=()=>{const l=fixture();Object.assign(l.scope,{inventory_basis:'PUBLISHED_EXPORT',expected_real_alert_count:null,data_kind:'UNKNOWN'});return l};
 validateLedger(exportFixture());
 for(const [name,mutate] of [['export-real-total',l=>l.scope.expected_real_alert_count=1],['export-complete',l=>l.scope.status='COMPLETE'],['export-original',l=>l.observations[0].source_type='ORIGINAL'],['export-TP',l=>l.decisions[0].verdict='TP']]){const l=exportFixture();mutate(l);let rejected=false;try{validateLedger(l)}catch(e){rejected=true}if(!rejected)throw Error(name+' accepted')}
 console.log('Export scope: 1 positive / 4 negative PASS');
 const labFixture=()=>{
  const l=fixture(),base=l.observations[0],d=l.decisions[0];
  Object.assign(l.scope,{inventory_basis:"LAB_EVENT_EXPORT",data_kind:"DEMO",expected_real_alert_count:null,accessible_alert_ids:[],expected_total:0,event_inventory:{source_rows:3,unique_events:2,duplicate_rows:1}});
  l.evidence=[];l.entities.push({id:"G1"},{id:"G2"});l.observations=[];l.decisions=[d];l.coverage[0].result_count=2;
  l.coverage.push({...l.coverage[0],id:"Q3",result_count:1});
  for(let i=1;i<=2;i++){
   const entity_id="G"+i,coverage_id=i===1?"Q1":"Q3",id="E"+i,api_result=i===1?"REJECTED_OR_FAILED":"NO_ERROR_RECORDED",error_code=i===1?"AccessDenied":null;
   const value={source_sha256:String(i).repeat(64),source_lines:i===1?[1,2]:[1],event_source:"iam.amazonaws.com",event_name:"DeleteGroup",api_result,error_code,response_elements_null:true,request_alias:"REQ"+i,target_alias:"T"+i};
   l.observations.push({...base,id,record_id:id,entity_id,coverage_id,field:"CLOUDTRAIL_DELETEGROUP",source_type:"EMBEDDED",evidence_id:null,value});
   l.observations.push({...base,id:"S"+i,record_id:"S"+i,entity_id,coverage_id,field:"API_RESULT_SUMMARY",source_type:"ANALYST_OBSERVATION",evidence_id:null,original_time:null,derived_from:[id],value:{api_result,source_rows:value.source_lines.length,unique_events:1,duplicate_rows:value.source_lines.length-1,missing_target_records:0,null_response_elements:1,error_codes:{[error_code??"ABSENT_OR_NULL"]:1}}});
   l.decisions.push({...d,id:"D"+(i+1),scope_type:"ENTITY_ACTION",entity_id,scope_id:entity_id,api_result_summary_id:"S"+i});
  }
  l.claims[0].observation_ids=["S1","S2"];
  for(const lang of ["KO","EN"])for(const v of Object.values(l.views[lang]))v.decision_ids=["D1","D2","D3"];
  return l
 };
 validateLedger(labFixture());
 const labMutations=[
  ["fake-alert",l=>{l.scope.accessible_alert_ids=["AL1"];l.scope.expected_total=1}],
  ["wrong-total",l=>l.scope.event_inventory.source_rows=4],
  ["false-complete",l=>l.scope.status="COMPLETE"],
  ["original-upgrade",l=>l.observations[0].source_type="ORIGINAL"],
  ["conflicting-API",l=>l.observations[0].value.error_code=null],
  ["duplicate-source-line",l=>l.observations[0].value.source_lines=[1,1]],
  ["missing-source-ref",l=>l.observations[1].derived_from=[]],
  ["foreign-cohort",l=>l.observations[1].derived_from=["E2"]],
  ["wrong-summary",l=>l.observations[1].value.unique_events=2],
  ["wrong-errors",l=>l.observations[1].value.error_codes.AccessDenied=2],
  ["fake-effect",l=>l.decisions[1].outcome="SUCCESS_CONFIRMED"],
  ["cohort-link",l=>l.decisions[1].api_result_summary_id="S2"]
 ];
 for(const [name,mutate] of labMutations){const l=labFixture();mutate(l);let rejected=false;try{validateLedger(l)}catch(e){rejected=true}if(!rejected)throw Error(name+" accepted")}
 console.log("Lab event export: 1 positive / "+labMutations.length+" negative PASS");
 const good=validateLedger(fixture());const results=cases.map(([name,mutate])=>{const l=fixture();mutate(l);try{validateLedger(l);return {name,pass:false}}catch(e){return {name,pass:true,reason:e.message}}});
 const positive=fixture();positive.scope.accessible_alert_ids=[];positive.scope.unavailable_alert_ids=["AL1"];validateLedger(positive);
 return {positive:2,negative:results.length,passed:results.filter(x=>x.pass).length+2,results,good};
}
const result=runTests(); console.log(JSON.stringify(result,null,2)); if(result.passed!==result.positive+result.negative) process.exitCode=1;
