"""HTTP session with retry/backoff, plus an OpenFEMA-style pager."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)


def build_session(
    max_retries: int = 5,
    backoff_factor: float = 1.5,
    user_agent: str = "homeland-mission-analytics/0.1",
) -> requests.Session:
    retry = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": user_agent, "Accept": "application/json"})
    return session


def get_json(session: requests.Session, url: str, timeout: int = 60, **params: Any) -> Any:
    resp = session.get(url, params=params or None, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def page_openfema(
    session: requests.Session,
    url: str,
    entity: str,
    page_size: int = 10_000,
    filter_expr: str | None = None,
    order_by: str = "id",
    timeout: int = 60,
) -> Iterator[list[dict[str, Any]]]:
    """Yield pages of records from an OpenFEMA endpoint using $top/$skip paging.

    OpenFEMA returns {"metadata": {...,"count": N}, "<EntityName>": [...]}.
    """
    skip = 0
    total: int | None = None
    while True:
        params: dict[str, Any] = {
            "$top": page_size,
            "$skip": skip,
            "$orderby": order_by,
            "$inlinecount": "allpages",
        }
        if filter_expr:
            params["$filter"] = filter_expr
        payload = get_json(session, url, timeout=timeout, **params)
        if total is None:
            total = int(payload.get("metadata", {}).get("count", 0))
            log.info("%s: %s records to fetch", entity, f"{total:,}")
        records = payload.get(entity, [])
        if not records:
            break
        yield records
        skip += len(records)
        if total and skip >= total:
            break
