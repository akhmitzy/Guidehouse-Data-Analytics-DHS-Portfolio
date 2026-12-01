# Requirements brief - P3 DHS Budget Execution Monitor

*Practice engagement written as if for a real client. Stakeholders are role-played.*

## Problem
Budget offices report obligations monthly, but the question leaders ask is forward-looking:
*"Are we going to obligate what we need to by September 30?"* A straight-line plan is too
simple because obligations are seasonal, so the monitor compares each year with the
department's own history.

## Stakeholders
| Role | What they need | How often |
| --- | --- | --- |
| Component budget director | RAG status and projected year-end obligation rate | Monthly |
| Budget analyst | Variance by period, by account, with a narrative to paste into briefings | Monthly |
| CFO staff | Comparison across components | Quarterly |

## Key questions
1. What share of budgetary resources is obligated to date?
2. Are we ahead of or behind the prior-year average at this point in the year?
3. If we keep the usual seasonal pattern from here, where do we finish, and how much
   unobligated balance is above normal?

## KPIs and definitions
| KPI | Definition |
| --- | --- |
| Obligation Rate | Cumulative obligations / budgetary resources |
| Variance to History | Obligation rate minus prior-year average at the same period, in points |
| Projected Year-End Rate | Rate now / historical rate now × historical year-end rate |
| Unobligated at Risk | Projected unobligated balance minus the typical unobligated balance |
| RAG | Gap between projected and historical year-end rate: ≤2 pts Green, ≤5 Amber, >5 Red |

## Data
USAspending API, agency toptier code 070 (DHS): `budgetary_resources`, `federal_account`,
`sub_agency`. Reporting follows the federal fiscal year (October 1 to September 30).

**Known limits:** periods 1 and 2 are usually reported together. Component figures from
`sub_agency` are award obligations only, so they do not equal total obligations. Some
multi-year funds legitimately carry over, which is why the RAG compares against history
instead of 100%.

## Acceptance criteria
- [ ] Period increments sum to the fiscal-year total
- [ ] Cumulative obligations never fall within a year (validated, warning otherwise)
- [ ] Narrative card produces a correct sentence for any selected year and period
- [ ] PDF export matches the one-page monthly report layout
