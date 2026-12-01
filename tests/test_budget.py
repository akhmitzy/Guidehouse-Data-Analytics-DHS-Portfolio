import pandas as pd

from hma.budget import transform as bt


def test_periods_table_incremental_and_rate(budget_raw):
    p = bt.periods_table(budget_raw["budgetary_resources"])
    fy = p[p["fiscal_year"] == 2024]
    assert fy["period"].min() == 2 and fy["period"].max() == 12
    assert abs(fy["period_obligated"].sum() - fy["cumulative_obligated"].iloc[-1]) < 1
    assert fy["obligation_rate"].is_monotonic_increasing
    assert fy["period_end"].iloc[-1] == pd.Timestamp("2024-09-30")


def test_execution_status_flags_slow_current_year(budget_raw):
    s = bt.execution_status(bt.periods_table(budget_raw["budgetary_resources"]))
    first = s[s["fiscal_year"] == 2023]
    assert (first["rag"] == "No history").all()
    current = s[s["fiscal_year"] == 2027].iloc[-1]
    assert current["variance_to_history_pts"] < 0
    assert current["rag"] in {"Amber", "Red"}
    assert current["unobligated_at_risk"] > 0


def test_components_share_sums_to_one(budget_raw):
    c = bt.components_table(budget_raw["sub_agencies"])
    shares = c.groupby("fiscal_year")["share_of_dhs"].sum()
    assert ((shares - 1).abs() < 1e-9).all()


def test_accounts_yoy(budget_raw):
    a = bt.accounts_table(budget_raw["federal_accounts"])
    first_years = a.groupby("federal_account_code")["fiscal_year"].transform("min")
    assert a.loc[a["fiscal_year"] == first_years, "yoy_change"].isna().all()
