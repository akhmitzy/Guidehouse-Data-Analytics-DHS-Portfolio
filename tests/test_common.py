from datetime import date

import pandas as pd

from hma.common.fiscal import date_dimension, fiscal_period, fiscal_year, period_end_date
from hma.common.holidays import federal_holidays, holiday_features


def test_fiscal_year_starts_in_october():
    assert fiscal_year(pd.Timestamp("2025-09-30")) == 2025
    assert fiscal_year(pd.Timestamp("2025-10-01")) == 2026
    assert fiscal_period(pd.Timestamp("2025-10-15")) == 1
    assert fiscal_period(pd.Timestamp("2026-09-01")) == 12


def test_period_end_date():
    assert period_end_date(2026, 1) == pd.Timestamp("2025-10-31")
    assert period_end_date(2026, 5) == pd.Timestamp("2026-02-28")
    assert period_end_date(2026, 12) == pd.Timestamp("2026-09-30")


def test_date_dimension_columns_and_keys():
    dim = date_dimension("2025-09-29", "2025-10-02")
    assert list(dim["fiscal_year"]) == [2025, 2025, 2026, 2026]
    assert dim["date_key"].is_unique
    assert dim.loc[dim["date"] == "2025-10-01", "fy_label"].item() == "FY2026"


def test_federal_holidays_known_dates():
    h = federal_holidays(2026)
    assert h[date(2026, 11, 26)] == "Thanksgiving"
    assert h[date(2026, 7, 3)] == "Independence Day"  # July 4 2026 is a Saturday


def test_holiday_features_flags_thanksgiving_window():
    d = pd.Series(pd.to_datetime(["2026-11-25", "2026-11-26", "2026-12-15"]))
    f = holiday_features(d)
    assert f["thanksgiving_window"].tolist() == [True, True, False]
    assert f["is_federal_holiday"].tolist() == [False, True, False]
