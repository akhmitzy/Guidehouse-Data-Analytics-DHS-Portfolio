"""Extract DHS budget execution data from the public USAspending API (no key needed).

Endpoints used (toptier code 070 = Department of Homeland Security):
  /agency/{code}/budgetary_resources/        - resources + cumulative obligations by period
  /agency/{code}/federal_account/?fiscal_year - obligations and outlays by federal account
  /agency/{code}/sub_agency/?fiscal_year      - award obligations by component
"""

from __future__ import annotations

import logging
from typing import Any

from hma.common.http import build_session, get_json
from hma.common.storage import write_raw_json
from hma.config import Settings

log = logging.getLogger(__name__)


def _paged(session, url: str, timeout: int, **params: Any) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        payload = get_json(session, url, timeout=timeout, page=page, limit=100, **params)
        out.extend(payload.get("results", []))
        if not payload.get("page_metadata", {}).get("hasNext"):
            return out
        page += 1


def extract(settings: Settings) -> None:
    cfg = settings.section("budget")
    http = settings.section("http")
    timeout = http.get("timeout_seconds", 60)
    session = build_session(
        http.get("max_retries", 5), http.get("backoff_factor", 1.5), http.get("user_agent", "hma")
    )
    base = cfg["base_url"].rstrip("/")
    code = cfg["toptier_code"]

    resources = get_json(session, f"{base}/agency/{code}/budgetary_resources/", timeout=timeout)
    write_raw_json(settings.data_dir, "budget", "budgetary_resources", [resources])

    accounts, components = [], []
    for fy in cfg["fiscal_years"]:
        for rec in _paged(
            session, f"{base}/agency/{code}/federal_account/", timeout, fiscal_year=fy
        ):
            accounts.append({**rec, "fiscal_year": fy})
        for rec in _paged(session, f"{base}/agency/{code}/sub_agency/", timeout, fiscal_year=fy):
            components.append({**rec, "fiscal_year": fy})
        log.info("FY%s: %s accounts, %s components so far", fy, len(accounts), len(components))
    write_raw_json(settings.data_dir, "budget", "federal_accounts", accounts)
    write_raw_json(settings.data_dir, "budget", "sub_agencies", components)
