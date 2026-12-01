"""U.S. federal holidays (observed) and peak-travel windows - no extra dependency."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date:
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(year: int) -> dict[date, str]:
    mon, thu = 0, 3
    days = {
        _observed(date(year, 1, 1)): "New Year's Day",
        _nth_weekday(year, 1, mon, 3): "MLK Day",
        _nth_weekday(year, 2, mon, 3): "Presidents Day",
        _last_weekday(year, 5, mon): "Memorial Day",
        _observed(date(year, 6, 19)): "Juneteenth",
        _observed(date(year, 7, 4)): "Independence Day",
        _nth_weekday(year, 9, mon, 1): "Labor Day",
        _nth_weekday(year, 10, mon, 2): "Columbus Day",
        _observed(date(year, 11, 11)): "Veterans Day",
        _nth_weekday(year, 11, thu, 4): "Thanksgiving",
        _observed(date(year, 12, 25)): "Christmas Day",
    }
    return days


def holiday_features(dates: pd.Series) -> pd.DataFrame:
    """Distance to the nearest major holiday and flags for the big travel windows."""
    d = pd.to_datetime(dates).dt.normalize()
    years = range(d.dt.year.min() - 1, d.dt.year.max() + 2)
    hol = sorted(pd.Timestamp(h) for y in years for h in federal_holidays(y))
    hol_idx = pd.DatetimeIndex(hol)

    pos = hol_idx.searchsorted(d.values)
    nxt = hol_idx[pos.clip(max=len(hol_idx) - 1)]
    prv = hol_idx[(pos - 1).clip(min=0)]
    days_to_next = (nxt - d.values).days
    days_since_prev = (d.values - prv).days

    thanksgiving = pd.DatetimeIndex([pd.Timestamp(_nth_weekday(y, 11, 3, 4)) for y in years])
    tg_pos = thanksgiving.searchsorted(d.values)
    tg_near = thanksgiving[tg_pos.clip(max=len(thanksgiving) - 1)]
    tg_offset = (d.values - tg_near).days

    out = pd.DataFrame(index=dates.index)
    out["is_federal_holiday"] = d.isin(hol_idx).values
    out["days_to_holiday"] = pd.Series(days_to_next, index=dates.index).clip(upper=30)
    out["days_since_holiday"] = pd.Series(days_since_prev, index=dates.index).clip(upper=30)
    out["thanksgiving_window"] = pd.Series(tg_offset, index=dates.index).between(-3, 4)
    md = d.dt.month * 100 + d.dt.day
    out["winter_holiday_window"] = ((md >= 1218) | (md <= 103)).values
    return out
