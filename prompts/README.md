# Prompt routing
Read SOC_ANALYST_MASTER_PROMPT.md, then CASE_INVESTIGATION_PROMPT.md and ALERT_INVESTIGATION_PROMPT.md plus relevant original analyst/playbooks. Generate audience-specific output using CUSTOMER_REPORT_PROMPT.md, ANALYST_REPORT_PROMPT.md or EXECUTIVE_REPORT_PROMPT.md. Always apply REPORT_QA_PROMPT.md and evaluation/REPORT_QUALITY_RUBRIC.md. All drafts pending independent validation. Initial knowledge rules in knowledge/cards/INITIAL_RULES.md; source audits under analyst/validation. Do not expose gold labels to the investigation agent.

## Active report-first source routing (§42)
For Case or active periodic reporting, load templates/REPORT_SOURCE_ACQUISITION_42.md and select the relevant rows of templates/REPORT_SOURCE_MAP_42.json (optional static CLI `python3 templates/report_source_plan.py <cadence> --style B`). The resulting plan is not source evidence or authorization. Then follow the current investigation and QA prompts; use existing Case and periodic renderer only within verified input capability. Explicitly record unsupported report content and source/claim gaps. No additional template styles.


## Primary execution entry point (§92)
Start with `skills/soc-analyst-report/SKILL.md` for a report request. It routes the existing canonical prompts, evidence rules, examples, source and cadence contracts, and QA rather than replacing them. Use B by default. Apply actual source-backed reasoning and write the decision-led manuscript before conversion. `examples/PROFESSIONAL_DECISION_APPLICATION_92.md` demonstrates the same-facts editorial comparison. Do not infer new tool authority, independent evaluation or release status.
