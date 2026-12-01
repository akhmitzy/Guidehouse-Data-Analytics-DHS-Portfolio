"""Parse TSA FOIA Reading Room "Throughput" PDFs into a tidy hourly table.

The weekly reports list hourly passenger throughput per airport and checkpoint:

    Date | Hour of Day | Airport | [Airport Name] | City | State | Checkpoint | Throughput

Problems these PDFs actually have, and how this module handles them:

* Repeated values are printed once per group (Date, Hour, Airport left blank below)
  -> forward-fill the grouping columns.
* pdfplumber sometimes returns one cell holding several stacked values ("ANC\\nATL\\nDEN")
  -> explode multi-line cells when their line counts agree.
* The header row repeats on every page and column order changed across years
  -> detect the header by keywords and map columns by name, not position.
* Numbers arrive as text with thousands separators -> coerce safely, keep blanks as NaN.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

CANONICAL = {
    "date": "date",
    "hour of day": "hour",
    "hour": "hour",
    "airport": "airport_code",
    "airport code": "airport_code",
    "airport name": "airport_name",
    "city": "city",
    "state": "state",
    "checkpoint": "checkpoint",
    "throughput": "throughput",
    "total throughput": "throughput",
    "pmis - total customer throughput (unadjusted)": "throughput",
}
FILL_DOWN = ["date", "hour", "airport_code", "airport_name", "city", "state"]


def _clean_header(cell: str | None) -> str:
    return re.sub(r"\s+", " ", (cell or "")).strip().lower()


def _map_header(row: list[str | None]) -> list[str | None] | None:
    names = [_clean_header(c) for c in row]
    if not any("airport" in n for n in names) or not any("checkpoint" in n for n in names):
        return None
    mapped: list[str | None] = []
    for n in names:
        if n in CANONICAL:
            mapped.append(CANONICAL[n])
        elif "throughput" in n:
            mapped.append("throughput")
        elif "hour" in n:
            mapped.append("hour")
        else:
            mapped.append(None)
    return mapped


def explode_multiline(row: list[str | None]) -> list[list[str | None]]:
    """Split a row whose cells hold several stacked values into several rows."""
    parts = [(c or "").split("\n") if c else [None] for c in row]
    lengths = {len(p) for p in parts if len(p) > 1}
    if not lengths:
        return [row]
    if len(lengths) > 1:
        log.debug("unaligned multi-line row skipped: %s", row)
        return []
    n = lengths.pop()
    return [[p[i] if len(p) == n else (p[0] if i == 0 else None) for p in parts] for i in range(n)]


def rows_to_frame(table_rows: list[list[str | None]]) -> pd.DataFrame:
    """Turn raw table rows (possibly from many pages) into a tidy DataFrame."""
    header: list[str | None] | None = None
    records: list[dict] = []
    for raw in table_rows:
        maybe = _map_header(raw)
        if maybe:
            header = maybe
            continue
        if header is None:
            continue
        for row in explode_multiline(raw):
            rec = {
                col: (val.strip() if isinstance(val, str) else val)
                for col, val in zip(header, row, strict=False)
                if col
            }
            if any(v not in (None, "") for v in rec.values()):
                records.append(rec)
    df = pd.DataFrame.from_records(records)
    if df.empty:
        return df
    df = df.replace({"": None})
    for col in FILL_DOWN:
        if col in df:
            df[col] = df[col].ffill()
    return normalize(df)


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce", format="mixed")
    out["hour"] = pd.to_numeric(out["hour"].astype(str).str.slice(0, 2), errors="coerce")
    out["throughput"] = pd.to_numeric(
        out["throughput"].astype(str).str.replace(",", "", regex=False), errors="coerce"
    )
    out["airport_code"] = out["airport_code"].astype("string").str.upper().str.strip()
    out = out.dropna(subset=["date", "hour", "airport_code", "checkpoint"])
    out["hour"] = out["hour"].astype(int)
    keep = [
        c
        for c in (
            "date",
            "hour",
            "airport_code",
            "airport_name",
            "city",
            "state",
            "checkpoint",
            "throughput",
        )
        if c in out
    ]
    return out[keep].reset_index(drop=True)


def parse_pdf(path: Path) -> pd.DataFrame:
    import pdfplumber  # imported lazily: only this step needs it

    rows: list[list[str | None]] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                rows.extend(table)
    df = rows_to_frame(rows)
    df["source_file"] = path.name
    log.info("parsed %-60s %8s rows", path.name, f"{len(df):,}")
    return df


def parse_folder(folder: Path) -> pd.DataFrame:
    files = sorted(folder.glob("*.pdf"))
    if not files:
        raise FileNotFoundError(
            f"No PDFs in {folder}. Download weekly 'TSA Throughput' files from "
            "https://www.tsa.gov/foia/readingroom into this folder."
        )
    frames = [parse_pdf(f) for f in files]
    df = pd.concat(frames, ignore_index=True)
    # Weekly files can overlap at the edges; keep one row per key.
    return df.drop_duplicates(["date", "hour", "airport_code", "checkpoint"], keep="last")
