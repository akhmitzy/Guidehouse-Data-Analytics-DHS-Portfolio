# Power BI reports

The three reports are built in Power BI Desktop (free, Windows) on top of the gold tables
from the Python pipelines. Everything you need to rebuild them is in this folder.

```
powerbi/
  theme.json                    # one theme for all three reports
  powerquery/load_gold_tables.m # how to load each gold Parquet table
  measures/p1_fema.dax          # every DAX measure, with relationship notes
  measures/p2_tsa.dax
  measures/p3_budget.dax
  P1_FEMA_PA_Obligations.pbix   # <- save your files here when built
  P2_TSA_Workload_Forecast.pbix
  P3_DHS_Budget_Execution.pbix
```

## Build steps (about 2 to 3 hours per report)

1. Run the pipeline: `hma fema` (or `hma demo` for synthetic data).
2. Power BI Desktop > **View > Themes > Browse for themes** > `theme.json`.
3. Create the `DataFolder` parameter and load tables with `powerquery/load_gold_tables.m`.
4. **Model view**: create the relationships listed at the top of the matching `.dax` file.
   Mark `dim_date` as the date table. Hide key columns from report view.
5. Create a `_Measures` table (Enter data > one blank column) and paste the measures.
   Group them into display folders (Core, Time, Speed, Watchlist, Data Health).
6. Build the pages below. Then **File > Save** into this folder and commit the `.pbix`.

## Page specs

Design rules for every page: the title states the question, 5 visuals at most, KPI cards
across the top, a "Data as of" card in the corner, and alt text on every visual.
Every page footer says: *Independent portfolio project using public data. Not affiliated
with or endorsed by DHS.*

### P1 FEMA Public Assistance Obligations Tracker

| Page | Question it answers | Visuals |
| --- | --- | --- |
| Overview | How much PA money is obligated, and how fast? | Cards: Federal Share Obligated, Declarations, Median Days to Obligate, Share Obligated Within 1 Year · Column: obligations by FY · Bar: by damage category · Map: by state |
| Declaration drill-through | How is this one disaster progressing? | Line: Obligated Cumulative by month since declaration · Table: top applicants · Donut: Large vs Small projects |
| Pace watchlist | Which declarations need follow-up this month? | Table from `obligation_pace` with conditional colour from `Pace Status Color`, sorted by dollars · Scatter: age_days vs share_by_day_365 |
| Data Health | Can I trust these numbers? | Rules Passed %, Rows Quarantined, Last Refresh · Table of `dq_results` (rule, severity, detail) |

### P2 TSA Checkpoint Workload and Staffing Forecast

| Page | Question it answers | Visuals |
| --- | --- | --- |
| Forecast | How many travellers in the next 4 weeks? | Line: actuals + Forecast Passengers with P10-P90 band (error bars) · Cards: Peak Forecast Day, Backtest MAPE (Model), Model Improvement vs Baseline |
| Peak hours | When is each airport busiest? | Matrix heatmap from `peak_heatmap` (rows = hour, columns = weekday), airport slicer |
| Staffing what-if | How many screener-hours do we need? | Slider: Pax per Screener Hour · Column: Screener Hours Needed by day · Table by airport and hour |
| Model accuracy | Should we trust the forecast? | Line: backtest actual vs model vs baseline · Table `backtest_folds` |
| Data Health | | Hourly Coverage of National Total + `dq_results` |

### P3 DHS Budget Execution Monitor

| Page | Question it answers | Visuals |
| --- | --- | --- |
| Scorecard | Are we on track to obligate this year's resources? | Cards: Obligation Rate, Variance to History, Projected Year-End Rate, Unobligated at Risk (coloured by `RAG Color`) · Card: Monthly Narrative |
| Execution curve | How does this year compare with past years? | Line: obligation_rate by period, one line per FY, plus the straight-line plan |
| Accounts and components | Where is the money going? | Bar: top federal accounts by obligations with YoY change · Treemap: Component Share of DHS |
| Data Health | | `dq_results` filtered to budget_periods |

## Sharing without a work tenant

*Publish to web* needs a work or school Microsoft tenant. Without one: put 2 or 3
screenshots in `docs/assets/`, link a 3-minute screen recording in the project README,
and keep the `.pbix` here so reviewers can open it in Power BI Desktop.
