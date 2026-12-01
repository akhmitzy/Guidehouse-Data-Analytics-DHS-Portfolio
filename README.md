# Homeland Mission Analytics

**Turning public DHS data into decision-ready Power BI products, with Python ETL, automated
data-quality checks and forecasting.**

[![CI](https://github.com/akhmitzy/Guidehouse-Data-Analytics-DHS-Portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/akhmitzy/Guidehouse-Data-Analytics-DHS-Portfolio/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-1F4E79)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboards-F2C811)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

> Independent portfolio project using public data only. Not affiliated with or endorsed by
> the Department of Homeland Security or its components.

<!-- Replace with a real screenshot once the first report is built -->
<!-- ![P1 overview](docs/assets/p1_overview.png) -->

## The three decision products

| | Project | Question it answers | Data | Skills shown |
|---|---|---|---|---|
| **P1** | [FEMA Public Assistance Obligations Tracker](#p1-fema-public-assistance-obligations-tracker) | *Which disaster declarations are slow to obligate Public Assistance money, and where is the backlog?* | OpenFEMA API (4 datasets) | API ETL, multi-source joins, star schema, financial data |
| **P2** | [TSA Checkpoint Workload and Staffing Forecast](#p2-tsa-checkpoint-workload-and-staffing-forecast) | *How many travellers and screener-hours should each checkpoint plan for in the next 4 weeks?* | TSA daily numbers + weekly hourly PDFs | PDF extraction, forecasting, backtesting, R cross-check, what-if |
| **P3** | [DHS Budget Execution Monitor](#p3-dhs-budget-execution-monitor) | *Are we on track to obligate this year's resources by September 30?* | USAspending API (DHS, code 070) | Budget execution, fiscal calendar, projections, RAG scoring |

Supporting pieces: **S1** [Data Trust layer](docs/data-quality.md) ·
**S2** [Request intake app (Power Apps)](powerapps/README.md) ·
**S3** [White paper](docs/white-paper.md) and [mock RFI response](docs/rfi-response-sample.md)

## Architecture

```mermaid
flowchart LR
    subgraph Sources[Public sources]
        A[OpenFEMA API]
        B[TSA weekly PDFs<br/>+ daily numbers]
        C[USAspending API]
    end
    subgraph Pipeline[Python ETL - local or Databricks/Azure]
        D[Bronze<br/>raw as received] --> E[Silver<br/>typed, validated]
        E --> F[Gold<br/>star schemas, forecasts]
    end
    Q[S1 Validation rules<br/>quarantine + dq_results]
    subgraph PBI[Power BI]
        G[P1 Obligations]
        H[P2 Workload Forecast]
        I[P3 Budget Monitor]
        J[Data Health page]
    end
    A & B & C --> D
    E -.-> Q -.-> J
    F --> G & H & I
    PBI --> K[Stakeholders<br/>exec readouts]
    K -- ad hoc requests --> L[S2 Power Apps intake]
```

## Quick start

```bash
git clone https://github.com/akhmitzy/Guidehouse-Data-Analytics-DHS-Portfolio.git
cd Guidehouse-Data-Analytics-DHS-Portfolio
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

hma demo      # whole project on built-in SYNTHETIC data, no network needed (~15 s)
pytest        # 26 unit tests

hma fema      # real data: OpenFEMA -> data/gold/fema/
hma budget    # real data: USAspending -> data/gold/budget/
hma tsa       # real data: tsa.gov daily numbers (+ PDFs you download, see P2)
```

Outputs land in `data/gold/<project>/` as Parquet (for Power BI) and CSV (for quick checks).
Then follow [powerbi/README.md](powerbi/README.md) to build the reports.

## Repository map

```
src/hma/
  common/        http (retry + paging), storage (bronze/silver/gold), fiscal calendar, holidays
  quality/       S1 validation engine: row/table rules, quarantine, dq_results
  fema/          P1 extract -> transform -> star schema + obligation pace
  tsa/           P2 daily extract, PDF parser, forecast + backtest, staffing
  budget/        P3 USAspending extract, execution status, projections
  samples.py     synthetic data shaped like each real source (demo + CI)
  cli.py         `hma fema | tsa | budget | all | demo`
tests/           unit tests incl. a generated-PDF parsing test
powerbi/         theme.json, Power Query, all DAX measures, page specs
r/               R (fable) cross-check of the P2 forecast
powerapps/       S2 request intake app: list schema + Power Fx
docs/            requirements briefs, data-quality guide, white paper, mock RFI
config/          settings.yaml (endpoints, fiscal years, planning assumptions)
```

---

## P1 FEMA Public Assistance Obligations Tracker

**Stakeholder:** FEMA recovery program leadership ([requirements brief](docs/requirements/p1_fema_requirements_brief.md))

**What it does**
- Pulls 4 OpenFEMA datasets with paged, retrying API calls, filtered by declaration date.
- Builds a star schema: `fact_pa_project`, `dim_disaster`, `dim_applicant`,
  `dim_damage_category`, `dim_date` (with federal fiscal year).
- Computes **obligation pace** for each declaration: days to first, 50% and 80% obligated, and a
  pace index against declarations of the same incident type. The result is a ranked watchlist.

**Findings** *(fill in after running on real data; every number must come from running)*
1. ...
2. ...
3. ...

## P2 TSA Checkpoint Workload and Staffing Forecast

**Stakeholder:** TSA operations and workforce planners ([requirements brief](docs/requirements/p2_tsa_requirements_brief.md))

**What it does**
- Parses weekly FOIA Reading Room PDFs: repeated headers, blank grouped cells,
  multi-line cells and changing column layouts are all handled and unit-tested.
- Reconciles hourly airport totals with the national daily figure (coverage check).
- Forecasts 28 days ahead with gradient boosting on calendar and holiday features. It is
  backtested against a "same weekday last year × growth" baseline, and the model has to
  beat the baseline to be used.
- Converts the forecast into airport × hour **screener-hours**, with the productivity
  assumption exposed as a Power BI what-if slider.
- Includes an [R cross-check](r/tsa_forecast_check.R) with `fable`.

**Getting the hourly PDFs:** download several weekly *TSA Throughput* files from the
[TSA FOIA Reading Room](https://www.tsa.gov/foia/readingroom) into `data/bronze/tsa/pdfs/`,
then run `hma tsa`.

**Findings** *(fill in after running on real data)*
1. Backtest MAPE: model __% vs baseline __%
2. ...

## P3 DHS Budget Execution Monitor

**Stakeholder:** a DHS component budget office ([requirements brief](docs/requirements/p3_budget_requirements_brief.md))

**What it does**
- Reads DHS budgetary resources and cumulative obligations by fiscal period, plus federal
  accounts and components, from the USAspending API.
- Calculates obligation rate, variance to a straight-line plan and to the prior-year
  average, **projected year-end rate**, unobligated balance at risk, and RAG status.
- Produces a one-sentence monthly narrative ready to paste into a briefing.

**Findings** *(fill in after running on real data)*
1. ...

---

## Data sources and known limits

| Source | Used for | Limits stated on the reports |
| --- | --- | --- |
| [OpenFEMA](https://www.fema.gov/about/openfema/data-sets) | P1 | Not for official federal financial reporting; obligated projects only |
| [TSA passenger volumes](https://www.tsa.gov/travel/passenger-volumes) and [FOIA Reading Room](https://www.tsa.gov/foia/readingroom) | P2 | PDFs cover a subset of airports; layouts change over time |
| [USAspending API](https://api.usaspending.gov/) | P3 | Periods 1 and 2 reported together; component totals are award obligations only |

Quality results for every run are in `data/gold/quality/dq_results` and on each report's
Data Health page. See [docs/data-quality.md](docs/data-quality.md).

## Engineering standards

Typed, tested transforms (`pytest`) · linting (`ruff`) · CI on every push (GitHub Actions)
· config in YAML, secrets in `.env` · bronze/silver/gold Parquet layout that maps directly
to Databricks or ADLS · one Power BI theme, measures in display folders, accessibility
checklist on every page.

## About

Built by **Ram Akhmitzyanov**, data analytics consultant: Power BI, Python, ETL, and
financial and operational data. [LinkedIn](https://www.linkedin.com/in/ram-akhmitzyanov-8479a56b/) ·
[Email](mailto:arramzis@gmail.com)
