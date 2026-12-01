"""S1 - Data Trust layer.

A small, dependency-free validation engine used by every pipeline:

* Row-level rules ("error" severity) quarantine bad rows instead of silently dropping them.
* Row-level rules ("warn" severity) keep the row but count the issue.
* Table-level rules (row counts, freshness, uniqueness) check the dataset as a whole.

Every run appends to gold/quality/dq_results, which feeds the "Data Health" page in
each Power BI report. The point is to make data trust *visible* to stakeholders.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

RowCheck = Callable[[pd.DataFrame], pd.Series]  # returns bool Series: True = passes
TableCheck = Callable[[pd.DataFrame], tuple[bool, str]]


@dataclass(frozen=True)
class Rule:
    name: str
    description: str
    row_check: RowCheck | None = None
    table_check: TableCheck | None = None
    severity: str = "error"  # "error" quarantines rows / fails table; "warn" only reports

    def __post_init__(self) -> None:
        if (self.row_check is None) == (self.table_check is None):
            raise ValueError(f"rule {self.name}: give exactly one of row_check or table_check")
        if self.severity not in {"error", "warn"}:
            raise ValueError(f"rule {self.name}: severity must be 'error' or 'warn'")


@dataclass
class ValidationResult:
    dataset: str
    layer: str
    clean: pd.DataFrame
    quarantined: pd.DataFrame
    results: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def passed(self) -> bool:
        errors = self.results[self.results["severity"] == "error"]
        return bool(errors["passed"].all()) if not errors.empty else True

    def summary(self) -> str:
        n_rules = len(self.results)
        n_fail = int((~self.results["passed"]).sum()) if n_rules else 0
        return (
            f"{self.dataset}: {len(self.clean):,} clean, {len(self.quarantined):,} quarantined, "
            f"{n_rules - n_fail}/{n_rules} rules passed"
        )


# ----------------------------------------------------------------------------- rule builders


def not_null(*cols: str, severity: str = "error") -> Rule:
    return Rule(
        name=f"not_null[{','.join(cols)}]",
        description=f"{', '.join(cols)} must be present",
        row_check=lambda df: df[list(cols)].notna().all(axis=1),
        severity=severity,
    )


def in_range(
    col: str, low: float | None = None, high: float | None = None, severity: str = "error"
) -> Rule:
    def check(df: pd.DataFrame) -> pd.Series:
        s = pd.to_numeric(df[col], errors="coerce")
        ok = s.notna()
        if low is not None:
            ok &= s >= low
        if high is not None:
            ok &= s <= high
        return ok | df[col].isna()  # nulls are not_null's job

    return Rule(
        f"in_range[{col}]", f"{col} within [{low}, {high}]", row_check=check, severity=severity
    )


def allowed_values(col: str, values: set, severity: str = "warn") -> Rule:
    return Rule(
        f"allowed_values[{col}]",
        f"{col} in {sorted(map(str, values))[:6]}{'...' if len(values) > 6 else ''}",
        row_check=lambda df: df[col].isin(values) | df[col].isna(),
        severity=severity,
    )


def date_not_future(col: str, severity: str = "error") -> Rule:
    def check(df: pd.DataFrame) -> pd.Series:
        d = pd.to_datetime(df[col], errors="coerce", utc=True)
        return d.isna() | (d <= pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=1))

    return Rule(
        f"date_not_future[{col}]", f"{col} is not in the future", row_check=check, severity=severity
    )


def unique_key(*cols: str) -> Rule:
    def check(df: pd.DataFrame) -> tuple[bool, str]:
        dupes = int(df.duplicated(subset=list(cols)).sum())
        return dupes == 0, f"{dupes:,} duplicate keys"

    return Rule(
        f"unique_key[{','.join(cols)}]", f"({', '.join(cols)}) is unique", table_check=check
    )


def min_rows(n: int) -> Rule:
    return Rule(
        f"min_rows[{n}]",
        f"at least {n:,} rows",
        table_check=lambda df: (len(df) >= n, f"{len(df):,} rows"),
    )


def fresh_within(col: str, days: int, severity: str = "warn") -> Rule:
    def check(df: pd.DataFrame) -> tuple[bool, str]:
        latest = pd.to_datetime(df[col], errors="coerce", utc=True).max()
        if pd.isna(latest):
            return False, "no dates"
        age = (pd.Timestamp.now(tz="UTC") - latest).days
        return age <= days, f"latest {latest.date()} ({age} days old)"

    return Rule(
        f"fresh_within[{col},{days}d]",
        f"newest {col} within {days} days",
        table_check=check,
        severity=severity,
    )


# ----------------------------------------------------------------------------- engine


def validate(
    df: pd.DataFrame, rules: list[Rule], dataset: str, layer: str = "silver"
) -> ValidationResult:
    run_ts = datetime.now(UTC)
    rows = []
    reject_reason = pd.Series("", index=df.index, dtype="object")

    for rule in rules:
        if rule.row_check is not None:
            ok = rule.row_check(df).fillna(False).astype(bool)
            failed = int((~ok).sum())
            if rule.severity == "error" and failed:
                reject_reason[~ok] = reject_reason[~ok] + rule.name + "; "
            rows.append(
                dict(
                    rule=rule.name,
                    description=rule.description,
                    severity=rule.severity,
                    scope="row",
                    rows_checked=len(df),
                    rows_failed=failed,
                    passed=failed == 0,
                    detail=f"{failed:,} rows failed",
                )
            )
        else:
            ok_table, detail = rule.table_check(df)  # type: ignore[misc]
            rows.append(
                dict(
                    rule=rule.name,
                    description=rule.description,
                    severity=rule.severity,
                    scope="table",
                    rows_checked=len(df),
                    rows_failed=0 if ok_table else None,
                    passed=bool(ok_table),
                    detail=detail,
                )
            )

    bad = reject_reason != ""
    quarantined = df[bad].copy()
    quarantined["dq_reject_reason"] = reject_reason[bad].str.rstrip("; ")
    results = pd.DataFrame(rows)
    results.insert(0, "run_ts", run_ts)
    results.insert(1, "dataset", dataset)
    results.insert(2, "layer", layer)
    out = ValidationResult(dataset, layer, df[~bad].copy(), quarantined, results)
    log.info("quality %s", out.summary())
    for r in results[~results["passed"]].itertuples():
        log.warning("  rule %-40s %-5s %s", r.rule, r.severity, r.detail)
    return out


def write_dq_results(result: ValidationResult, data_dir: Path) -> None:
    """Append rule results and overwrite the quarantine file for this dataset."""
    gold = data_dir / "gold" / "quality"
    gold.mkdir(parents=True, exist_ok=True)
    path = gold / "dq_results.parquet"
    combined = result.results
    if path.exists():
        combined = pd.concat([pd.read_parquet(path), result.results], ignore_index=True)
    combined.to_parquet(path, index=False)
    combined.to_csv(path.with_suffix(".csv"), index=False)

    qdir = data_dir / "silver" / "quarantine"
    qdir.mkdir(parents=True, exist_ok=True)
    result.quarantined.to_parquet(qdir / f"{result.dataset}.parquet", index=False)
