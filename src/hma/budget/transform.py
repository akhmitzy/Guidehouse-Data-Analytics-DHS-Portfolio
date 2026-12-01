"""Budget execution measures: obligation rate, plan variance, projected year-end, RAG.

Vocabulary (for the README and the report tooltips):
  Budgetary resources - total funding available to obligate in the fiscal year.
  Obligation          - a binding commitment to spend (contract signed, grant awarded).
  Outlay              - cash actually paid out.
  Unobligated balance - resources not yet obligated; some multi-year money legitimately
                        carries over, so compare against the agency's own history.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from hma.common.fiscal import period_end_date


def periods_table(payload: dict) -> pd.DataFrame:
    """Flatten /budgetary_resources into one row per fiscal year x period.

    USAspending reports obligations cumulatively within each fiscal year, and period 1
    is usually rolled into period 2 (October-November are reported together).
    """
    rows = []
    for y in payload.get("agency_data_by_year", []):
        for p in y.get("agency_obligation_by_period", []):
            rows.append(
                {
                    "fiscal_year": int(y["fiscal_year"]),
                    "period": int(p["period"]),
                    "cumulative_obligated": float(p["obligated"]),
                    "budgetary_resources": float(y["agency_budgetary_resources"]),
                    "fy_total_obligated": float(y.get("agency_total_obligated") or np.nan),
                    "fy_total_outlayed": float(y.get("agency_total_outlayed") or np.nan),
                }
            )
    df = pd.DataFrame(rows).sort_values(["fiscal_year", "period"]).reset_index(drop=True)
    df["period_end"] = [
        period_end_date(fy, p) for fy, p in zip(df["fiscal_year"], df["period"], strict=True)
    ]
    df["period_obligated"] = (
        df.groupby("fiscal_year")["cumulative_obligated"].diff().fillna(df["cumulative_obligated"])
    )
    df["obligation_rate"] = df["cumulative_obligated"] / df["budgetary_resources"]
    df["straight_line_plan"] = df["period"] / 12
    return df


def execution_status(periods: pd.DataFrame) -> pd.DataFrame:
    """Compare each year's curve with the average of the *prior* years at the same period.

    projected_year_end_rate = rate_now / hist_rate_at_period * hist_rate_at_period_12
    RAG: gap to the historical year-end rate within 2 points = Green, 2-5 = Amber, >5 = Red.
    """
    df = periods.copy()
    out = []
    for fy, g in df.groupby("fiscal_year"):
        prior = df[df["fiscal_year"] < fy]
        hist = prior.groupby("period")["obligation_rate"].mean()
        g = g.copy()
        g["hist_avg_rate"] = g["period"].map(hist)
        hist_final = hist.get(12, np.nan)
        g["hist_year_end_rate"] = hist_final
        g["variance_to_history_pts"] = (g["obligation_rate"] - g["hist_avg_rate"]) * 100
        g["variance_to_plan_pts"] = (g["obligation_rate"] - g["straight_line_plan"]) * 100
        g["projected_year_end_rate"] = (
            g["obligation_rate"] / g["hist_avg_rate"] * hist_final
        ).clip(upper=1.0)
        g["projected_unobligated"] = g["budgetary_resources"] * (1 - g["projected_year_end_rate"])
        g["typical_unobligated"] = g["budgetary_resources"] * (1 - hist_final)
        g["unobligated_at_risk"] = (g["projected_unobligated"] - g["typical_unobligated"]).clip(
            lower=0
        )
        gap = (hist_final - g["projected_year_end_rate"]) * 100
        g["rag"] = np.select(
            [gap.isna(), gap <= 2, gap <= 5], ["No history", "Green", "Amber"], default="Red"
        )
        out.append(g)
    return pd.concat(out, ignore_index=True)


def accounts_table(raw: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    if df.empty:
        return df
    df = df.rename(columns={"code": "federal_account_code", "name": "federal_account_name"})
    keep = [
        "fiscal_year",
        "federal_account_code",
        "federal_account_name",
        "obligated_amount",
        "gross_outlay_amount",
    ]
    df = df[[c for c in keep if c in df.columns]].copy()
    df = df.sort_values(["federal_account_code", "fiscal_year"])
    df["yoy_change"] = df.groupby("federal_account_code")["obligated_amount"].diff()
    df["outlay_ratio"] = df["gross_outlay_amount"] / df["obligated_amount"].replace(0, np.nan)
    return df.reset_index(drop=True)


def components_table(raw: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    if df.empty:
        return df
    keep = [
        "fiscal_year",
        "name",
        "abbreviation",
        "total_obligations",
        "transaction_count",
        "new_award_count",
    ]
    df = df[[c for c in keep if c in df.columns]].rename(
        columns={"name": "component", "total_obligations": "award_obligations"}
    )
    df["share_of_dhs"] = df["award_obligations"] / df.groupby("fiscal_year")[
        "award_obligations"
    ].transform("sum")
    return df.sort_values(
        ["fiscal_year", "award_obligations"], ascending=[True, False]
    ).reset_index(drop=True)
