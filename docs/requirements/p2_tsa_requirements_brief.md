# Requirements brief - P2 TSA Checkpoint Workload and Staffing Forecast

*Practice engagement written as if for a real client. Stakeholders are role-played.*

## Problem
Checkpoint staffing is set weeks ahead, but holiday peaks move every year and differ by
airport and hour. Planners need a forecast they can trust, plus a quick way to turn it into
screener-hours.

## Stakeholders
| Role | What they need | How often |
| --- | --- | --- |
| National operations planner | 4-week national volume forecast with an uncertainty range | Weekly |
| Airport Federal Security Director staff | Hour-by-hour demand at their checkpoints | Weekly |
| Workforce analyst | Screener-hours under different productivity assumptions | Before peak periods |

## Key questions
1. How many passengers should we expect each day for the next 28 days, and how sure are we?
2. Which hours and weekdays are the peaks at each airport?
3. How many screener-hours does that demand imply, and how sensitive is it to throughput rates?

## Method summary
- Baseline: same weekday last year × recent year-over-year growth.
- Model: gradient boosting on calendar and holiday features, predicting the ratio to last year.
- Rolling-origin backtest over four 28-day windows. The model must beat the baseline on MAPE.
- 80% band from the backtest's 10th and 90th percentile errors.
- Hourly demand = national forecast × each airport's typical share by weekday and hour.

## Data
TSA daily national checkpoint numbers (tsa.gov) and weekly hourly throughput reports
by airport and checkpoint (TSA FOIA Electronic Reading Room, PDF).

**Known limits:** the PDF reports cover a subset of airports and change layout over time.
`passengers per screener-hour` is a planning assumption exposed as a slider, not a TSA standard.

## Acceptance criteria
- [ ] Parser handles repeated headers, blank grouped cells and multi-line cells (unit-tested)
- [ ] Hourly totals reconcile to national daily totals (coverage share shown)
- [ ] Backtest MAPE for model and baseline shown side by side
- [ ] What-if slider recalculates screener-hours instantly
