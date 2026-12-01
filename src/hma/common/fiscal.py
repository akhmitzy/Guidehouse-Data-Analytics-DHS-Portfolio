"""Federal fiscal calendar helpers.

The U.S. federal fiscal year starts on October 1: FY2026 = Oct 1 2025 - Sep 30 2026.
Fiscal period 1 = October ... period 12 = September.
"""

from __future__ import annotations

import pandas as pd


def fiscal_year(dates: pd.Series | pd.Timestamp) -> pd.Series | int:
    if isinstance(dates, pd.Timestamp):
        return dates.year + 1 if dates.month >= 10 else dates.year
    d = pd.to_datetime(dates)
    return (d.dt.year + (d.dt.month >= 10).astype(int)).astype("Int64")


def fiscal_period(dates: pd.Series | pd.Timestamp) -> pd.Series | int:
    if isinstance(dates, pd.Timestamp):
        return (dates.month - 10) % 12 + 1
    d = pd.to_datetime(dates)
    return ((d.dt.month - 10) % 12 + 1).astype("Int64")


def period_end_date(fy: int, period: int) -> pd.Timestamp:
    """Last calendar day of a fiscal period."""
    month = (period + 8) % 12 + 1  # period 1 -> 10 (Oct), period 12 -> 9 (Sep)
    year = fy - 1 if month >= 10 else fy
    return pd.Timestamp(year=year, month=month, day=1) + pd.offsets.MonthEnd(0)


def date_dimension(start: str, end: str) -> pd.DataFrame:
    """Shared DimDate for every Power BI model (calendar + federal fiscal attributes)."""
    days = pd.date_range(start, end, freq="D")
    df = pd.DataFrame({"date": days})
    df["date_key"] = df["date"].dt.strftime("%Y%m%d").astype(int)
    df["year"] = df["date"].dt.year
    df["quarter"] = df["date"].dt.quarter
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%b")
    df["day_of_week"] = df["date"].dt.dayofweek  # Monday = 0
    df["day_name"] = df["date"].dt.strftime("%a")
    df["is_weekend"] = df["day_of_week"] >= 5
    df["fiscal_year"] = fiscal_year(df["date"])
    df["fiscal_period"] = fiscal_period(df["date"])
    df["fiscal_quarter"] = ((df["fiscal_period"] - 1) // 3 + 1).astype("Int64")
    df["fy_label"] = "FY" + df["fiscal_year"].astype(str)
    return df
