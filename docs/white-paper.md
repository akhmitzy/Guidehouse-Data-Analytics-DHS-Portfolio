# Building Trust in Mission Data
### A practical framework for DHS analytics teams

*Writing sample by [Your Name] · December 2026 · Independent work using public data only.
Not affiliated with or endorsed by DHS.*

---

## Executive summary

Dashboards fail more often from lost trust than from bad charts. When a program lead
finds one number that does not match their own spreadsheet, they stop using the dashboard
and go back to email. Homeland security organizations feel this sharply: their data comes
from many systems, it is corrected after the fact, and it is used to make decisions about
people, money and readiness.

This paper proposes a four-part framework (**Govern, Validate, Expose, Explain**) that
analytics teams can apply in weeks, not years. It is shown on three public DHS datasets:
FEMA Public Assistance obligations, TSA checkpoint throughput, and DHS budget execution
from USAspending. The main recommendation is simple: **treat data quality results as a
product feature that users can see, not as a back-office task.**

## 1. The problem: trust breaks quietly

Three patterns showed up repeatedly while building analytics on public DHS data:

1. **Silent drops.** A pipeline filters out rows with missing dates, and totals no longer
   match the source system. Nobody notices until a stakeholder does.
2. **Moving numbers.** Financial and grant data is revised: obligations get deobligated and
   reporting periods are combined. A figure briefed last month changes without explanation.
3. **Hidden definitions.** "Obligated", "outlayed" and "awarded" are different numbers,
   and a dashboard that does not say which one it shows invites arguments.

None of these is a technology failure. Each is a failure to make the state of the data
visible to the people relying on it.

## 2. The framework

| Pillar | What it means | Minimum practice |
| --- | --- | --- |
| **Govern** | Agree definitions and owners before building | A one-page requirements brief per product: questions, KPIs with formulas, data owner |
| **Validate** | Test data on every refresh, automatically | Row and table rules in code; failing rows quarantined with a reason, never silently dropped |
| **Expose** | Show quality results where decisions are made | A "Data Health" page in every report: freshness, rule pass rate, rows quarantined |
| **Explain** | State limits in plain language | A "known limits" note on each dataset, plus a narrative line for every headline number |

### Govern
Write the definitions down before the first visual. For budget execution, that means
saying that *obligation rate = cumulative obligations ÷ budgetary resources*, and that
award-level component totals will not equal total obligations. Agreeing on this up front
removes most "your number is wrong" conversations.

### Validate
Rules should be small, named and versioned with the pipeline code. Two severities are
enough: **error** (the row cannot be used and is quarantined) and **warn** (the row is
plausible but unusual, so keep it and count it). In the FEMA example, a $9.9 trillion
obligation fails a range rule and is quarantined. A new damage-category code raises a
warning instead of disappearing.

### Expose
Every validation run writes its results to a table that the reporting layer reads. The
Data Health page answers three questions in five seconds: *How fresh is this? Did the checks
pass? What was excluded?* Making this visible changes the conversation. Stakeholders who
can see the checks stop doubting the totals.

### Explain
Each headline number needs a sentence, not just a card. A generated line such as
"FY2027 period 2: 11.4% of resources obligated, 2.1 points behind the prior-year average"
travels into briefings intact, while a screenshot of a gauge does not.

## 3. Case examples

**FEMA Public Assistance.** A pace index compares each declaration's share obligated
within one year to the median for the same incident type. "Slow" then means slow relative
to similar disasters, which is a fairer signal than a single national target. The data's
own caveat (not for official federal financial reporting) appears on the report.

**TSA checkpoint throughput.** Weekly PDF reports are parsed into an hourly table, and the
hourly totals are reconciled to the national daily figure. A drop in coverage share flags
a parsing problem or a missing page before anyone sees a wrong forecast.

**DHS budget execution.** Cumulative obligations should never fall within a year. When
they do, a warning-level rule shows the correction on the Data Health page instead of
letting a curve dip without explanation.

## 4. A 90-day roadmap

| Days | Actions | Output |
| --- | --- | --- |
| 1 to 30 | Inventory the top 3 decision products; write requirements briefs; agree KPI definitions with owners | Signed-off definitions |
| 31 to 60 | Add rule-based validation and quarantine to those pipelines; create the results table | Automated checks on every refresh |
| 61 to 90 | Add Data Health pages and narrative measures; brief users on how to read them | Visible trust signals in production |

## 5. Measuring success

- Fewer data-discrepancy tickets and emails per month
- Share of headline numbers with a written definition (target 100%)
- Rule pass rate and time to resolve quarantined records
- Report usage: returning users per month

## Conclusion

Trust in data is earned by being open about it: definitions agreed early, checks run
every time, results shown to users, and limits stated plainly. None of this needs new
platforms. It can be built with the Python, SQL and Power BI tools DHS analytics teams
already use, and it pays off the first time a stakeholder asks "can I trust this number?"
and the answer is already on the screen.

---
*Code for every example: see the repository README. All data is public.*
