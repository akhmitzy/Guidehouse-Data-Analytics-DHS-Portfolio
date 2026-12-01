# Requirements brief - P1 FEMA Public Assistance Obligations Tracker

*Practice engagement written as if for a real client. Stakeholders are role-played.*

## Problem
Public Assistance (PA) money reaches communities only after FEMA obligates project funds.
Program leads see totals but cannot easily tell which declarations are slow, where the
backlog sits, or whether "slow" is unusual for that type of disaster.

## Stakeholders
| Role | What they need | How often |
| --- | --- | --- |
| Recovery division director | Which declarations need attention this month | Monthly |
| Regional PA program lead | Drill into one declaration: applicants, categories, timeline | Weekly |
| Budget/finance analyst | Obligations by fiscal year and damage category | Monthly, at FY close |

## Key questions
1. How much federal share has been obligated, by fiscal year, state and damage category?
2. How many days after declaration does money start flowing, reach 50%, reach 80%?
3. Which declarations are behind their peer group (same incident type) one year in?

## KPIs and definitions
| KPI | Definition |
| --- | --- |
| Federal Share Obligated | Sum of `federalShareObligated` on funded project worksheets |
| Days to Obligate | `obligatedDate - declarationDate`, per project |
| Share Obligated Within 1 Year | Federal share obligated by day 365 / total to date |
| Pace Index | Share within 1 year / median for the same incident type (declarations at least 1 year old) |
| Pace Status | Slow < 0.75 ≤ Watch < 0.95 ≤ On pace; "Too new to rate" if under 1 year |

## Data
OpenFEMA: Public Assistance Funded Projects Details, Public Assistance Applicants,
Disaster Declarations Summaries. Daily refresh, public, no API key.

**Known limits** (shown on the Data Health page): OpenFEMA states this data is not for official
federal financial reporting. Only obligated projects are included, so projects still in
formulation are invisible. Total obligated today grows over time, so pace measures for young
declarations are provisional.

## Acceptance criteria
- [ ] Totals reconcile to the sum of the silver table within $1
- [ ] Every declaration in the fact table exists in `dim_disaster`
- [ ] Watchlist can be sorted by dollars and filtered by state in two clicks
- [ ] Data Health page shows rule results and the refresh time
- [ ] A non-technical reader can answer question 3 in under one minute
