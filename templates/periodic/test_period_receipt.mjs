import { validatePeriodReceipt } from './period_receipt.mjs';
const cases = [
  [
    "seoul_daily",
    {
      "start": "2026-12-11T15:00:00.000Z",
      "end": "2026-12-12T15:00:00.000Z",
      "timezone": "Asia/Seoul",
      "cadence": "daily"
    }
  ],
  [
    "seoul_week",
    {
      "start": "2026-12-06T15:00:00.000Z",
      "end": "2026-12-13T15:00:00.000Z",
      "timezone": "Asia/Seoul",
      "cadence": "weekly"
    }
  ],
  [
    "leap_month",
    {
      "start": "2024-02-01T00:00:00.000Z",
      "end": "2024-03-01T00:00:00.000Z",
      "timezone": "UTC",
      "cadence": "monthly"
    }
  ],
  [
    "dst_23h",
    {
      "start": "2026-03-08T05:00:00.000Z",
      "end": "2026-03-09T04:00:00.000Z",
      "timezone": "America/New_York",
      "cadence": "daily"
    }
  ],
  [
    "dst_25h",
    {
      "start": "2026-11-01T04:00:00.000Z",
      "end": "2026-11-02T05:00:00.000Z",
      "timezone": "America/New_York",
      "cadence": "daily"
    }
  ],
  [
    "quarter",
    {
      "start": "2026-07-01T00:00:00.000Z",
      "end": "2026-10-01T00:00:00.000Z",
      "timezone": "UTC",
      "cadence": "quarterly"
    }
  ],
  [
    "half",
    {
      "start": "2026-01-01T00:00:00.000Z",
      "end": "2026-07-01T00:00:00.000Z",
      "timezone": "UTC",
      "cadence": "halfYear"
    }
  ],
  [
    "year",
    {
      "start": "2025-01-01T00:00:00.000Z",
      "end": "2026-01-01T00:00:00.000Z",
      "timezone": "UTC",
      "cadence": "annual"
    }
  ]
];
function runTests(){
 const base={tenant:"SYNTHETIC",appliedTenant:"SYNTHETIC",authorizationVerified:true,mode:"absolute",renderState:"READY",boundarySemantics:"START_INCLUSIVE_END_EXCLUSIVE",boundaryEvidenceRef:"SYNTHETIC-B1",clockBasis:"case_created",clockEvidenceRef:"SYNTHETIC-C1",queryReceiptRef:"SYNTHETIC-Q1",asOf:"2026-12-14T00:00:00.000Z",observedAt:"2026-12-14T00:01:00.000Z"};
 const ok=cases.map(([name,v])=>{const x={...base,...v,appliedStart:v.start,appliedEnd:v.end};return {name,expected:"STRUCTURAL_PASS",actual:validatePeriodReceipt(x).status}});
 const x={...base,...cases[0][1],appliedStart:cases[0][1].start,appliedEnd:cases[0][1].end};
 const negatives=[["relative",{mode:"relative"}],["loading",{renderState:"LOADING"}],["denied",{renderState:"CONTROL_NOT_READY"}],["wrong_tenant",{appliedTenant:"OTHER"}],["all_tenants",{tenant:"All Tenants",appliedTenant:"All Tenants"}],["auth_missing",{authorizationVerified:false}],["unapplied",{appliedStart:"2026-12-12T00:00:00.000Z"}],["end_unknown",{boundarySemantics:"UNKNOWN"}],["missing_boundary",{boundaryEvidenceRef:""}],["bad_clock",{clockBasis:"unknown"}],["missing_clock",{clockEvidenceRef:""}],["no_receipt",{queryReceiptRef:""}],["timezone",{timezone:"Invalid/Zone"}],["missing_tz",{timezone:null}],["wrong_timezone",{timezone:"UTC"}],["wrong_cadence",{cadence:"weekly"}],["future",{asOf:"2026-12-12T00:00:00.000Z"}],["bad_observed",{observedAt:"2026-12-12T00:00:00.000Z"}],["reversed",{start:x.end,end:x.start,appliedStart:x.end,appliedEnd:x.start}],["invalid_date",{start:"2026-02-30T00:00:00.000Z",appliedStart:"2026-02-30T00:00:00.000Z"}],["wrong_duration",{end:"2026-12-13T15:00:00.000Z",appliedEnd:"2026-12-13T15:00:00.000Z"}],["minute_precision",{end:"2026-12-12T15:00Z",appliedEnd:"2026-12-12T15:00Z"}]];
 return [...ok,...negatives.map(([name,v])=>({name,expected:"PARTIAL",actual:validatePeriodReceipt({...x,...v}).status}))];
}
const results=runTests();
const rolling={tenant:"SYNTHETIC",appliedTenant:"SYNTHETIC",authorizationVerified:true,mode:"absolute",renderState:"READY",boundarySemantics:"START_INCLUSIVE_END_EXCLUSIVE",boundaryEvidenceRef:"B",clockBasis:"lifecycle_transition",clockEvidenceRef:"C",queryReceiptRef:"Q",cadence:"annualRolling",windowBasis:"ROLLING_12_COMPLETE_MONTHS",start:"2025-11-30T15:00:00.000Z",end:"2026-11-30T15:00:00.000Z",appliedStart:"2025-11-30T15:00:00.000Z",appliedEnd:"2026-11-30T15:00:00.000Z",asOf:"2026-12-01T00:00:00.000Z",observedAt:"2026-12-01T00:01:00.000Z",timezone:"Asia/Seoul"};
for(const [name,patch,expected] of [
 ["rolling_twelve_complete_months",{},"STRUCTURAL_PASS"],
 ["rolling_missing_basis",{windowBasis:undefined},"PARTIAL"],
 ["rolling_calendar_basis",{windowBasis:"CALENDAR"},"PARTIAL"],
 ["rolling_mislabeled_calendar",{cadence:"annual",windowBasis:"CALENDAR"},"PARTIAL"],
 ["rolling_eleven_months",{start:"2025-12-31T15:00:00.000Z",appliedStart:"2025-12-31T15:00:00.000Z"},"PARTIAL"],
 ["rolling_midmonth",{start:"2025-12-14T15:00:00.000Z",appliedStart:"2025-12-14T15:00:00.000Z",end:"2026-12-14T15:00:00.000Z",appliedEnd:"2026-12-14T15:00:00.000Z",asOf:"2026-12-15T00:00:00.000Z",observedAt:"2026-12-15T00:01:00.000Z"},"PARTIAL"],
 ["rolling_applied_mismatch",{appliedEnd:"2026-10-31T15:00:00.000Z"},"PARTIAL"],
 ["rolling_timezone_mismatch",{timezone:"UTC"},"PARTIAL"],
 ["rolling_all_tenants",{tenant:"All Tenants",appliedTenant:"All Tenants"},"PARTIAL"],
 ["rolling_wrong_cadence",{cadence:"monthly"},"PARTIAL"]
])results.push({name,expected,actual:validatePeriodReceipt({...rolling,...patch}).status});

console.log(JSON.stringify(results,null,2));
if(results.some(t=>t.expected!==t.actual))process.exitCode=1;
