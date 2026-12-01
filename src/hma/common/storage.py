"""Medallion-layer storage helpers (bronze -> silver -> gold) on local Parquet.

The same layout maps 1:1 to Databricks Unity Catalog volumes or ADLS containers,
so moving to the cloud means changing `data_dir`, not the pipeline code.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

log = logging.getLogger(__name__)

LAYERS = ("bronze", "silver", "gold")


def layer_path(
    data_dir: Path, layer: str, domain: str, name: str, suffix: str = ".parquet"
) -> Path:
    if layer not in LAYERS:
        raise ValueError(f"unknown layer {layer!r}")
    path = data_dir / layer / domain / f"{name}{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def write_raw_json(data_dir: Path, domain: str, name: str, records: list[dict[str, Any]]) -> Path:
    """Bronze: keep the source payload exactly as received, stamped with load time."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = layer_path(data_dir, "bronze", domain, f"{name}_{stamp}", suffix=".json")
    path.write_text(json.dumps(records))
    log.info("bronze  %-28s %8s rows -> %s", name, f"{len(records):,}", path)
    return path


def latest_raw_json(data_dir: Path, domain: str, name: str) -> list[dict[str, Any]]:
    folder = data_dir / "bronze" / domain
    files = sorted(folder.glob(f"{name}_*.json"))
    if not files:
        raise FileNotFoundError(f"no bronze files for {domain}/{name} in {folder}")
    return json.loads(files[-1].read_text())


def write_table(df: pd.DataFrame, data_dir: Path, layer: str, domain: str, name: str) -> Path:
    path = layer_path(data_dir, layer, domain, name)
    df.to_parquet(path, index=False)
    # A CSV twin in gold makes Power BI's "Folder" connector and quick reviews easy.
    if layer == "gold":
        df.to_csv(path.with_suffix(".csv"), index=False)
    log.info("%-7s %-28s %8s rows -> %s", layer, name, f"{len(df):,}", path)
    return path


def read_table(data_dir: Path, layer: str, domain: str, name: str) -> pd.DataFrame:
    return pd.read_parquet(layer_path(data_dir, layer, domain, name))
