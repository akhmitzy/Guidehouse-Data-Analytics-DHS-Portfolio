# S1 - Data Trust layer

Every pipeline runs its data through `hma.quality` before it reaches the gold layer.
Results land in `gold/quality/dq_results` and appear on the **Data Health** page of each report.

## How it works

| Severity | Row rule fails | Table rule fails |
| --- | --- | --- |
| `error` | Row is moved to `silver/quarantine/<dataset>.parquet` with the reason | Run is marked failed on the Data Health page |
| `warn` | Row is kept; failure count is reported | Reported, run still passes |

Quarantining instead of silently dropping is deliberate. Someone can always ask
"what did you throw away, and why?", and the answer is one table away.

## Rules in use

| Dataset | Rule | Severity | Why |
| --- | --- | --- | --- |
| fema_pa_projects | not_null(disaster_number, applicant_id, obligated_date) | error | Keys and the date drive every measure |
| fema_pa_projects | in_range(federal_share_obligated) | error | Catches unit and typo errors (e.g. $9.9 trillion) |
| fema_pa_projects | date_not_future(obligated_date) | error | Future dates break pace calculations |
| fema_pa_projects | allowed_values(damage_category_code), allowed_values(project_size) | warn | New codes should be noticed, not dropped |
| fema_pa_projects | obligated_after_declaration | warn | Rare but legitimate; flagged for review |
| fema_pa_projects | unique_key(disaster_number, pw_number, applicant_id) | error | Prevents double counting |
| tsa_daily | in_range(passengers, 50k to 4M), unique_key(date), fresh_within(10 days) | error / warn | Volume sanity and staleness |
| tsa_hourly | in_range(hour, 0 to 23), in_range(throughput), unique_key(...) | error | PDF parsing errors show up here first |
| budget_periods | in_range(obligation_rate, 0 to 1.05), cumulative_never_falls | error / warn | Reporting corrections show up as drops |

## Adding a rule

```python
from hma.quality import rules as q

MY_RULES = [
    q.not_null("id"),
    q.in_range("amount", low=0),
    q.Rule("custom_name", "plain-English description",
           row_check=lambda df: df["end"] >= df["start"], severity="warn"),
]
result = q.validate(df, MY_RULES, dataset="my_dataset")
q.write_dq_results(result, data_dir)
```
