"""Daily national checkpoint volumes from TSA's public passenger-volumes page."""

from __future__ import annotations

import io
import logging

import pandas as pd

from hma.common.http import build_session
from hma.config import Settings

log = logging.getLogger(__name__)


def parse_daily_html(html: str) -> pd.DataFrame:
    """The page holds one table: Date | Numbers (older years add prior-year columns)."""
    tables = pd.read_html(io.StringIO(html))
    if not tables:
        raise ValueError("no table found on TSA passenger volumes page")
    t = tables[0]
    t.columns = [str(c).strip().lower() for c in t.columns]
    date_col = next(c for c in t.columns if "date" in c)
    num_col = next(c for c in t.columns if c != date_col)
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(t[date_col], errors="coerce"),
            "passengers": pd.to_numeric(
                t[num_col].astype(str).str.replace(",", ""), errors="coerce"
            ),
        }
    ).dropna()
    return out.sort_values("date").reset_index(drop=True)


def extract_daily(settings: Settings) -> pd.DataFrame:
    cfg = settings.section("tsa")
    http = settings.section("http")
    session = build_session(user_agent=http.get("user_agent", "hma"))
    session.headers["Accept"] = "text/html"
    frames = []
    for url in (cfg["daily_url"], cfg.get("daily_url_fallback")):
        if not url:
            continue
        try:
            resp = session.get(url, timeout=http.get("timeout_seconds", 60))
            resp.raise_for_status()
            frames.append(parse_daily_html(resp.text))
            log.info("daily volumes: %s rows from %s", len(frames[-1]), url)
        except Exception as exc:  # noqa: BLE001 - log and try the fallback page
            log.warning("could not read %s: %s", url, exc)
    if not frames:
        raise RuntimeError("no TSA daily data retrieved")
    df = pd.concat(frames).drop_duplicates("date", keep="first")
    return df.sort_values("date").reset_index(drop=True)
