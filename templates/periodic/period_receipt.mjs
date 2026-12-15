// Bounded structural preflight only. No query, RBAC, source semantics or inventory independently verified.
// Gregorian local calendar windows; rolling annual uses exactly 12 complete local months. Fiscal and non-Monday weeks unsupported.
export function validatePeriodReceipt(x) {
  const failures=[];
  const iso=(s)=>typeof s==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s;
  const keys=["start","end","asOf","observedAt"];
  for(const k of keys)if(!iso(x?.[k]))failures.push("INVALID_"+k);
  const tz=x?.timezone;
  let fmt;
  try{if(typeof tz!=="string"||!tz.trim())throw Error();fmt=new Intl.DateTimeFormat("en-GB",{timeZone:tz,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"});}catch{failures.push("INVALID_TIMEZONE")}
  if(!["daily","weekly","monthly","quarterly","halfYear","annual","annualRolling"].includes(x?.cadence))failures.push("UNSUPPORTED_CADENCE");
  if(x?.cadence==="annualRolling"&&x?.windowBasis!=="ROLLING_12_COMPLETE_MONTHS")failures.push("ROLLING_BASIS_UNVERIFIED");
  if(x?.cadence!=="annualRolling"&&x?.windowBasis!==undefined&&x.windowBasis!=="CALENDAR")failures.push("WINDOW_BASIS_MISMATCH");
  if(x?.mode!=="absolute")failures.push("NOT_ABSOLUTE");
  if(x?.renderState!=="READY")failures.push("NOT_READY");
  if(typeof x?.tenant!=="string"||!x.tenant.trim()||x.tenant==="All Tenants"||x.tenant!==x.appliedTenant)failures.push("TENANT_MISMATCH");
  if(x?.authorizationVerified!==true)failures.push("AUTHORIZATION_UNVERIFIED");
  if(x?.start!==x?.appliedStart||x?.end!==x?.appliedEnd)failures.push("APPLIED_WINDOW_MISMATCH");
  if(x?.boundarySemantics!=="START_INCLUSIVE_END_EXCLUSIVE"||typeof x?.boundaryEvidenceRef!=="string"||!x.boundaryEvidenceRef.trim())failures.push("BOUNDARY_UNVERIFIED");
  if(!["case_created","alert_event","lifecycle_transition","source_event"].includes(x?.clockBasis)||typeof x?.clockEvidenceRef!=="string"||!x.clockEvidenceRef.trim())failures.push("CLOCK_UNVERIFIED");
  if(typeof x?.queryReceiptRef!=="string"||!x.queryReceiptRef.trim())failures.push("QUERY_RECEIPT_MISSING");
  if(keys.every(k=>iso(x?.[k]))){
    if(!(Date.parse(x.start)<Date.parse(x.end)&&Date.parse(x.end)<=Date.parse(x.asOf)&&Date.parse(x.asOf)<=Date.parse(x.observedAt)))failures.push("INVALID_ORDER");
    if(fmt){
      const local=s=>Object.fromEntries(fmt.formatToParts(new Date(s)).filter(p=>p.type!=="literal").map(p=>[p.type,p.value]));
      const a=local(x.start),b=local(x.end);
      const midnight=(p,s)=>p.hour==="00"&&p.minute==="00"&&p.second==="00"&&new Date(s).getUTCMilliseconds()===0;
      const date=p=>new Date(`${p.year}-${p.month}-${p.day}T00:00:00.000Z`);
      const d=date(a),e=date(b);
      const days=(e-d)/86400000;
      const months=(e.getUTCFullYear()-d.getUTCFullYear())*12+e.getUTCMonth()-d.getUTCMonth();
      let aligned=false;
      if(x.cadence==="daily")aligned=days===1;
      if(x.cadence==="weekly")aligned=days===7&&d.getUTCDay()===1;
      if(["monthly","quarterly","halfYear","annual"].includes(x.cadence)){
        const n={monthly:1,quarterly:3,halfYear:6,annual:12}[x.cadence];
        aligned=d.getUTCDate()===1&&e.getUTCDate()===1&&months===n&&d.getUTCMonth()%n===0;
      }
      if(x.cadence==="annualRolling")aligned=d.getUTCDate()===1&&e.getUTCDate()===1&&months===12;
      if(!midnight(a,x.start)||!midnight(b,x.end)||!aligned)failures.push("CALENDAR_ALIGNMENT");
    }
  }
  return {status:failures.length?"PARTIAL":"STRUCTURAL_PASS",failures,exactPeriodEligible:failures.length===0,completeInventory:false,authorizationIndependentlyProven:false};
}
