"""Extract OpenFEMA Public Assistance datasets into the bronze layer.

OpenFEMA is a public, key-less REST API (OData-style $filter/$top/$skip).
Field names follow the OpenFEMA data dictionary for each dataset; check
https://www.fema.gov/about/openfema/data-sets if FEMA versions a dataset.
"""

from __future__ import annotations

import logging
from pathlib import Path

from hma.common.http import build_session, page_openfema
from hma.common.storage import write_raw_json
from hma.config import Settings

log = logging.getLogger(__name__)

ENTITY_NAMES = {
    "projects": "PublicAssistanceFundedProjectsDetails",
    "applicants": "PublicAssistanceApplicants",
    "declarations": "DisasterDeclarationsSummaries",
}


def extract(settings: Settings) -> dict[str, Path]:
    cfg = settings.section("fema")
    http = settings.section("http")
    session = build_session(
        http.get("max_retries", 5), http.get("backoff_factor", 1.5), http.get("user_agent", "hma")
    )
    min_date = cfg.get("min_declaration_date")
    filters = {
        "projects": f"declarationDate ge '{min_date}'" if min_date else None,
        "applicants": None,
        "declarations": f"declarationDate ge '{min_date}'" if min_date else None,
    }
    out: dict[str, Path] = {}
    for key, endpoint in cfg["datasets"].items():
        url = f"{cfg['base_url'].rstrip('/')}/{endpoint}"
        records: list[dict] = []
        for page in page_openfema(
            session,
            url,
            ENTITY_NAMES[key],
            page_size=cfg.get("page_size", 10_000),
            filter_expr=filters.get(key),
            timeout=http.get("timeout_seconds", 60),
        ):
            records.extend(page)
        out[key] = write_raw_json(settings.data_dir, "fema", key, records)
    return out
