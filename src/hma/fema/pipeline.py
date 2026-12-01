"""Run P1 end to end: extract -> silver (validated) -> gold star schema."""

from __future__ import annotations

import logging

from hma.common.fiscal import date_dimension
from hma.common.storage import latest_raw_json, write_table
from hma.config import Settings
from hma.fema import extract as fx
from hma.fema import transform as ft
from hma.quality import validate, write_dq_results

log = logging.getLogger(__name__)


def run(settings: Settings, skip_extract: bool = False) -> None:
    dd = settings.data_dir
    if not skip_extract:
        fx.extract(settings)

    projects = ft.silver_projects(latest_raw_json(dd, "fema", "projects"))
    checked = validate(projects, ft.PROJECT_RULES, dataset="fema_pa_projects")
    write_dq_results(checked, dd)
    write_table(checked.clean, dd, "silver", "fema", "pa_projects")

    declarations = ft.silver_declarations(latest_raw_json(dd, "fema", "declarations"))
    applicants = ft.silver_applicants(latest_raw_json(dd, "fema", "applicants"))
    write_table(declarations, dd, "silver", "fema", "declarations")
    write_table(applicants, dd, "silver", "fema", "applicants")

    for name, df in ft.gold_model(checked.clean, declarations, applicants).items():
        write_table(df, dd, "gold", "fema", name)

    start = str(checked.clean["declaration_date"].min().date())
    write_table(date_dimension(start, "2027-09-30"), dd, "gold", "fema", "dim_date")
    log.info("P1 done. Open powerbi/README.md to connect the report.")
