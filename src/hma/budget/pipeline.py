"""Run P3 end to end: USAspending -> validated silver -> execution status gold."""

from __future__ import annotations

import logging

from hma.budget import extract as bx
from hma.budget import transform as bt
from hma.common.fiscal import date_dimension
from hma.common.storage import latest_raw_json, write_table
from hma.config import Settings
from hma.quality import rules as q
from hma.quality import validate, write_dq_results

log = logging.getLogger(__name__)

PERIOD_RULES = [
    q.not_null("fiscal_year", "period", "cumulative_obligated", "budgetary_resources"),
    q.in_range("period", low=1, high=12),
    q.in_range("obligation_rate", low=0, high=1.05),
    q.Rule(
        "cumulative_never_falls",
        "cumulative obligations do not decrease within a year",
        row_check=lambda df: (
            df.groupby("fiscal_year")["cumulative_obligated"].diff().fillna(0) >= -1e6
        ),
        severity="warn",
    ),
    q.unique_key("fiscal_year", "period"),
]


def run(settings: Settings, skip_extract: bool = False) -> None:
    dd = settings.data_dir
    if not skip_extract:
        bx.extract(settings)

    periods = bt.periods_table(latest_raw_json(dd, "budget", "budgetary_resources")[0])
    checked = validate(periods, PERIOD_RULES, dataset="budget_periods")
    write_dq_results(checked, dd)
    write_table(checked.clean, dd, "silver", "budget", "periods")

    status = bt.execution_status(checked.clean)
    write_table(status, dd, "gold", "budget", "fact_execution_period")
    latest = status.sort_values(["fiscal_year", "period"]).groupby("fiscal_year").tail(1)
    write_table(latest, dd, "gold", "budget", "execution_scorecard")

    accounts = bt.accounts_table(latest_raw_json(dd, "budget", "federal_accounts"))
    components = bt.components_table(latest_raw_json(dd, "budget", "sub_agencies"))
    write_table(accounts, dd, "gold", "budget", "fact_federal_account")
    write_table(components, dd, "gold", "budget", "fact_component")

    fy_min, fy_max = int(status["fiscal_year"].min()), int(status["fiscal_year"].max())
    write_table(
        date_dimension(f"{fy_min - 1}-10-01", f"{fy_max}-09-30"), dd, "gold", "budget", "dim_date"
    )
    log.info(
        "P3 done. Latest status: %s",
        latest[["fiscal_year", "period", "rag"]].tail(1).to_dict("records"),
    )
