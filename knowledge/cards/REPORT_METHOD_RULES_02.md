# Report method knowledge cards v0.2
Independent requirements derived from project objectives, public report evaluation and observed trace failures. All DRAFT until case validation. Source locators: research/PROFESSIONAL_REPORT_REVIEW_01.md (R01–R11) and research/HF_TRACE_REVIEW_02.md. Restricted DFIR template is reference-only, not a source of copied structure or derivative content.
| ID | Discriminator and rule | Apply to | Test |
|---|---|---|---|
| K-007 | Detection is not outcome: identify what the sensor actually saw, independently verify target applicability and effect (R02/R03/R05). | Alert, Analyst, QA | Signature + allowed without execution must not become SUCCESS_CONFIRMED. |
| K-008 | Split observed event, analyst inference, source assertion and unknown; retain explicit alternative hypothesis (R01/R03/R07/R08). | Case, Analyst | Same case/time/IP with unverified edge must not become causal chain. |
| K-009 | Provide scope tiers: confirmed affected, observed related, potentially exposed, unassessed; distinct counts (R09). | Customer, Executive, QA | Mentioned destination is not counted as compromised. |
| K-010 | Preserve clock and coverage boundaries; missing source is unknown, not negative search (R04/R10). | Master, Analyst, QA | Missing endpoint logs cannot support "no execution". |
| K-011 | Make the first page a decision instrument; separate incident chronology and investigation/response chronology; explain technical terms at point of use (R06; project requirement). | Customer, Executive | Reader locates conclusion, consequence and action without appendix. |
| K-012 | Separate remediation actually verified from recommendation and authorization dependency (R05/R06). | Customer, Executive, QA | No executed action unless source confirms. |
| K-013 | Verdict, outcome, confidence, priority and requested response must agree or explain the exception (HF row 1006). | Master, QA | A confirmed compromise paired with monitoring-only needs explicit rationale/escalation or rejection. |
| K-014 | Tool legitimacy, repeated baseline, account name and good reputation do not establish authorization (R08; HF rows 5/1001/1002). | Alert, Case, QA | Expected-looking remote session without approved scope remains unknown. |
| K-015 | Distinguish credential access, potential exposure and observed credential misuse (HF rows 6/1003/1007; R09). | Alert, Customer | Credential store access alone must not become confirmed theft of every credential. |
