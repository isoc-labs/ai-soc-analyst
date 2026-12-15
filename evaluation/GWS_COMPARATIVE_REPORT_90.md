# Google Workspace comparative report validation — §90

Status: actual published-source development review, not independent adjudication, customer release or a validated model accuracy metric. See research/GWS_AUDIT_EVIDENCE_QUALIFICATION_89.md for source acquisition and full-file counts/hashes. Source revision 17ba0495f1e61db8b66c5b6ba484d22514a080f7, MIT; historical data, not a current live Case. No original Alert inventory or case-level gold supplied. No raw identities, payloads, or corporate binaries in Git.

## Bounded source comparison
The exact projection in research/tools/project_gws_contrasts.py rechecks all seven pinned source hashes, full counts and selected source relationships. It produces 15 selected event elements using original file, 1-based activity and element positions, source time, scoped activity and neutral actor/object/client/destination aliases. It retains event identities, not an inferred incident chain. It verifies:
- two login success/challenge or verification pairs with same scoped activity identity within each pair; the first has a suspicious flag, the other does not; passed challenge or second factor is not proof of business authorization;
- three external forwarding configuration groups in two audit applications, six records in total, with matching original identity components/actor/event payload; not six independently confirmed deliveries;
- two ACL change elements within one earlier Drive activity, same scoped document and actor as one separate later download; no recognized size field in download; not confirmed external receipt or unauthorized disclosure;
- one OAuth authorization and one revocation involving different client aliases, so no established reversal of the same grant.
Selected aliases do not establish real human identity, session correlation, causality or authorization across comparison groups. Purposive, source-specific selection; no representativeness or held-out claim.

## Exact report generation
Use the existing canonical A/B/C renderer, no new template family. From an authorized pinned checkout:
```sh
python3 research/tools/project_gws_contrasts.py /private/source > /private/selected.json
python3 research/tools/build_gws_ledger.py /private/selected.json /private/ledger.json
python3 templates/office/render_evidence.py /private/ledger.json --validator templates/ledger/validate_ledger.mjs --template /approved/master.pptx --logos /approved/logos.zip --output /private/reports --catalog
```
The selected receipt SHA-256 is c9ac2873a0d4add3d05db9388873d9c6c99d445411403bd17a5d1d1b7dba900a; repeat source projection is byte-identical. The builder refuses changed receipt bytes. Ledger source kind UNKNOWN, PUBLISHED_EXPORT, PARTIAL, unknown real Alert total, zero supplied individual Alert IDs; no fake Alert IDs or 0/0 completeness claim. 16 observations (15 selected elements and one aggregate/source receipt), 8 claims (5 observed, 3 unknown), one INCONCLUSIVE/UNKNOWN/LOW study decision and two proposed owner-linked actions. Six bilingual reader views, distinct role requests. No ORIGINAL/effect promotion, screenshots or executed actions. Earlier source export counts are separate from selected elements and unknown real incident/Alert inventory.

## Actual verification
- Exact canonical Node validation and strict Python prepare pass. Eight actual-ledger Node mutations rejected: invented confirmed compromise, promoted original, false real denominator, invented inventory count, broken evidence reference, unsupported observed claim, executed action and false complete scope. Modified receipt, unperformed-coverage contradiction and action override rejected in three Python checks.
- Exact actual renderer change prevents misleading 0/0 for an event-only published export without affecting nonempty published Alert accounting. Eight focused renderer methods and mixed-role catalog integration method pass on that exact renderer revision.
- Actual approved corporate master/logo render: 12 files, six Word (22 pages) and six PPT (48 slides). All pages/slides successfully rasterized; all 12 file hashes/ZIP integrity and all 8 claim texts, two action instructions, role-specific requests and unknown total indicators checked. Selected KO customer Word/PPT contact sheets, analyst Word contact sheet and executive first slide inspected; no full-size visual acceptance for all pages. First-page title remains generic and technical appendix density remains high; prioritize factual/reader evaluation over repetitive visual tuning.
- Private review bundle contains exact reports, selected receipt, ledger, renderer/builder and validation manifest. Stored and materialized again from personal Library, byte equality confirmed. No source raws in package or public Git.

Interpretation: deterministic source reconstruction and structural regression establish traceability and safe scope handling, not AI detection or verdict accuracy. This development corpus is now exposed to the author and unsuitable as blinded held-out gold. Next compare source-based analyst narratives and recommendations with genuinely independent adjudication; prioritize a separately qualified evidence-rich source with known incident/effect outcomes if available. Retain previous incomplete PoC case and reader review artifacts; do not wait on them to advance source analysis.
