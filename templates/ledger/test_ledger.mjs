import { validateLedger } from './validate_ledger.mjs';
function fixture(){
 const v=(lang)=>({claim_ids:["C1","C2"],decision_ids:["D1","D2"],action_ids:["A1"],claim_text:lang==="KO"?{C1:"원격 통신 관측",C2:"승인 미확인"}:{C1:"Remote connection observed",C2:"Authorization unknown"},action_text:{A1:lang==="KO"?"대상 로그와 승인 확인":"Verify target logs and approval"}});
 return {version:"0.4",scope:{case_id:"SYN-LEDGER",site:"fictional",tenant:"fictional",source_zone:"UTC",snapshot:"2026-01-01T00:10:00Z",data_kind:"SYNTHETIC",status:"PARTIAL",accessible_alert_ids:["AL1"],unavailable_alert_ids:[],expected_total:1},entities:[{id:"H1"}],evidence:[{id:"E1",source:"synthetic metadata only",record_id:"SYN1",local_sha256:"a".repeat(64),verification:"LOCAL_HASH_ONLY"}],coverage:[{id:"Q1",source:"synthetic network",filters:"case scope",limitations:"endpoint not examined",zone:"UTC",status:"PERFORMED",start:"2026-01-01T00:00:00Z",end:"2026-01-01T00:10:00Z",result_count:1},{id:"Q2",source:"synthetic endpoint",filters:"target",limitations:"not available",zone:"UTC",status:"NOT_PERFORMED",result_count:null}],observations:[{id:"O1",record_id:"SYN1",field:"connection",value:"observed",unit:"none",entity_id:"H1",coverage_id:"Q1",source_type:"EMBEDDED",original_time:"2026-01-01T00:01:00Z",display_time:null,capture_time:null,evidence_id:"E1"}],claims:[{id:"C1",entity_id:"H1",statement:"Remote connection observed",status:"OBSERVED",observation_ids:["O1"],contrary_ids:[],missing:[],negative:false},{id:"C2",entity_id:"H1",statement:"Authorization unknown",status:"UNKNOWN",observation_ids:[],contrary_ids:[],missing:["approval record"],negative:false}],decisions:[{id:"D1",scope_type:"CASE",scope_id:"SYN-LEDGER",entity_id:"H1",verdict:"INCONCLUSIVE",outcome:"UNKNOWN",confidence:"LOW",claim_ids:["C1","C2"],rationale:"Authorization and outcome not established"},{id:"D2",scope_type:"ALERT",scope_id:"AL1",entity_id:"H1",verdict:"INCONCLUSIVE",outcome:"UNKNOWN",confidence:"LOW",claim_ids:["C1","C2"],rationale:"Missing target evidence"}],actions:[{id:"A1",priority:"P1",role_id:"SOC",target_id:"H1",reason_claim_ids:["C2"],completion:"Approval and target logs",escalation:"Unauthorized activity verified",state:"RECOMMENDED_NOT_EXECUTED"}],views:{KO:{customer:v("KO"),analyst:v("KO"),executive:v("KO")},EN:{customer:v("EN"),analyst:v("EN"),executive:v("EN")}}};
}
function runTests(){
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
 const good=validateLedger(fixture());const results=cases.map(([name,mutate])=>{const l=fixture();mutate(l);try{validateLedger(l);return {name,pass:false}}catch(e){return {name,pass:true,reason:e.message}}});
 const positive=fixture();positive.scope.accessible_alert_ids=[];positive.scope.unavailable_alert_ids=["AL1"];validateLedger(positive);
 return {positive:2,negative:results.length,passed:results.filter(x=>x.pass).length+2,results,good};
}
const result=runTests(); console.log(JSON.stringify(result,null,2)); if(result.passed!==result.positive+result.negative) process.exitCode=1;
