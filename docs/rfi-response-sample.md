# WRITING SAMPLE - Mock RFI Response

> **This is a practice document.** It answers a fictional Request for Information written
> to show proposal-writing skills. It is not a real submission, does not represent any
> company, and is not affiliated with DHS.

---

**Fictional RFI:** Budget Execution Analytics and Dashboard Support
**Fictional issuing office:** Office of the Chief Financial Officer, "Component X"
**Respondent:** [Your Name], Data Analytics Consultant
**Date:** December 2026

## 1. Understanding of the need

Component X needs timely, trusted visibility into how fast appropriated resources are
being obligated, so that leaders can act on lapse risk well before the fiscal year ends.
Today, monthly execution reporting is assembled by hand from several systems, takes
several days per cycle, and looks backward. The RFI asks for (a) automated data
integration, (b) Power BI dashboards for executives and budget analysts, (c) projections
of year-end execution, and (d) support for ad hoc requests from leadership.

We read the underlying goal as **moving the monthly conversation from "what happened" to
"what will happen if we do nothing"**, using numbers every stakeholder agrees on.

## 2. Technical approach

### 2.1 Data integration (ELT)
- Ingest financial system extracts and public USAspending data into a bronze/silver/gold
  model on the component's approved platform (e.g. Databricks or Azure Synapse in a
  FedRAMP-authorized environment).
- Model a federal fiscal calendar and a star schema: execution facts by period, account,
  program/project/activity and object class.
- Automate refreshes after each monthly close. Target: execution data ready within 1
  business day of close.

### 2.2 Data quality and trust
- Rule-based validation on every load (completeness, ranges, reconciliation to control
  totals, cumulative-never-falls), with failing records quarantined, not dropped.
- A Data Health page in every report showing freshness, rule results and exclusions.
- A governed KPI dictionary agreed with the CFO's office before dashboard build.

### 2.3 Dashboards (Power BI)
| Audience | Product | Key content |
| --- | --- | --- |
| Executives | Execution scorecard | Obligation rate, variance to history, projected year-end rate, RAG, auto-generated narrative |
| Budget analysts | Execution workbench | Period-over-period variance, account drill-down, export to the monthly report format |
| CFO staff | Component comparison | Cross-component execution curves and outlier flags |

Design follows accessibility (Section 508) and a consistent layout standard: each page
states its question, has at most 5 visuals, and shows the data-as-of date.

### 2.4 Predictive analytics
Year-end projections compare current execution with the component's own seasonal history.
Optional: models by account type, back-tested on prior years, with accuracy published
alongside every projection.

### 2.5 Ad hoc and quick-turn support
A structured intake (Power Apps) records the question, the decision it supports and the
deadline. A target 48-hour turnaround for quick-turn requests is tracked and reported.

## 3. Phased delivery

| Phase | Weeks | Deliverables |
| --- | --- | --- |
| Discover | 1 to 3 | Stakeholder interviews, requirements briefs, KPI dictionary, data inventory |
| Build MVP | 4 to 9 | Automated pipeline, validation layer, executive scorecard |
| Expand | 10 to 14 | Analyst workbench, component comparison, projections, intake app |
| Transition | 15 to 16 | Runbooks, training, knowledge transfer, operations and maintenance plan |

## 4. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Source extracts change format | Schema checks fail loudly; mapping kept in config, not code |
| Disagreement over definitions | KPI dictionary signed off in Discover phase |
| Low adoption | Co-design with 3 to 5 named users; usage tracked monthly |
| Projection over-confidence | Back-test results and ranges shown, never a single number alone |
| Access and security constraints | Work only in approved environments; least-privilege access; no data leaves the boundary |

## 5. Relevant experience

- [Replace with your real experience: e.g. "Built Power BI financial dashboards for ___,
  reducing monthly reporting time from X days to Y."]
- **Portfolio demonstration:** *DHS Budget Execution Monitor*, which calculates obligation
  rate, variance to history, projected year-end rate and RAG status from public
  USAspending data for DHS, with automated validation and a Data Health page.
  Code: [repository link].

## 6. Assumptions and questions for the government

1. Which financial system(s) are the authoritative source for obligations?
2. Is Power BI deployed in the GCC environment, and is Premium/Fabric capacity available?
3. What is the expected monthly close date relative to reporting deadlines?
4. Are projections needed at the appropriation, PPA or account level?
