"""Silver and gold transforms for FEMA Public Assistance data.

Silver: typed, de-duplicated, validated tables.
Gold:   a star schema for Power BI plus a per-declaration obligation-pace table.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from hma.common.fiscal import fiscal_year
from hma.quality import rules as q

DAMAGE_CATEGORIES = {
    "A": "A - Debris Removal",
    "B": "B - Emergency Protective Measures",
    "C": "C - Roads and Bridges",
    "D": "D - Water Control Facilities",
    "E": "E - Public Buildings",
    "F": "F - Public Utilities",
    "G": "G - Recreational or Other",
    "Z": "Z - State Management",
}

PROJECT_SIZES = {"Large", "Small"}


def snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _keep(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Keep the columns we model; tolerate optional fields that a dataset version lacks."""
    present = [c for c in cols if c in df.columns]
    return df[present].copy()


# ----------------------------------------------------------------------------- silver


def silver_projects(raw: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    df = _keep(
        df,
        [
            "id",
            "disasterNumber",
            "declarationDate",
            "incidentType",
            "pwNumber",
            "applicationTitle",
            "applicantId",
            "damageCategoryCode",
            "projectSize",
            "county",
            "state",
            "stateCode",
            "projectAmount",
            "federalShareObligated",
            "totalObligated",
            "obligatedDate",
            "lastRefresh",
        ],
    )
    df.columns = [snake(c) for c in df.columns]
    for c in ("declaration_date", "obligated_date", "last_refresh"):
        if c in df:
            df[c] = pd.to_datetime(df[c], errors="coerce", utc=True).dt.tz_localize(None)
    for c in ("project_amount", "federal_share_obligated", "total_obligated"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["disaster_number"] = pd.to_numeric(df["disaster_number"], errors="coerce").astype("Int64")
    df["pw_number"] = pd.to_numeric(df.get("pw_number"), errors="coerce").astype("Int64")
    df["damage_category_code"] = df["damage_category_code"].astype("string").str.strip().str[:1]
    df["project_size"] = df["project_size"].astype("string").str.strip().str.title()
    # Keep the newest version of each project worksheet.
    df = df.sort_values("last_refresh").drop_duplicates(
        subset=["disaster_number", "pw_number", "applicant_id"], keep="last"
    )
    return df.reset_index(drop=True)


PROJECT_RULES = [
    q.not_null("disaster_number", "applicant_id", "obligated_date"),
    q.in_range("federal_share_obligated", low=-1e12, high=5e10),
    q.date_not_future("obligated_date"),
    q.allowed_values("damage_category_code", set(DAMAGE_CATEGORIES)),
    q.allowed_values("project_size", PROJECT_SIZES),
    q.Rule(
        "obligated_after_declaration",
        "obligation date is on/after the declaration date",
        row_check=lambda df: (
            (df["obligated_date"] >= df["declaration_date"])
            | df["declaration_date"].isna()
            | df["obligated_date"].isna()
        ),
        severity="warn",
    ),
    q.unique_key("disaster_number", "pw_number", "applicant_id"),
    q.min_rows(1),
]


def silver_declarations(raw: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    df = _keep(
        df,
        [
            "disasterNumber",
            "state",
            "declarationType",
            "declarationDate",
            "incidentType",
            "declarationTitle",
            "incidentBeginDate",
            "incidentEndDate",
            "paProgramDeclared",
        ],
    )
    df.columns = [snake(c) for c in df.columns]
    for c in ("declaration_date", "incident_begin_date", "incident_end_date"):
        if c in df:
            df[c] = pd.to_datetime(df[c], errors="coerce", utc=True).dt.tz_localize(None)
    df["disaster_number"] = pd.to_numeric(df["disaster_number"], errors="coerce").astype("Int64")
    # Summaries has one row per designated area - collapse to one row per declaration.
    return df.drop_duplicates("disaster_number").reset_index(drop=True)


def silver_applicants(raw: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    df.columns = [snake(c) for c in df.columns]
    keep = [
        c
        for c in ("applicant_id", "applicant_name", "applicant_type", "state_code", "county")
        if c in df.columns
    ]
    return df[keep].drop_duplicates("applicant_id").reset_index(drop=True)


# ----------------------------------------------------------------------------- gold


def gold_model(
    projects: pd.DataFrame, declarations: pd.DataFrame, applicants: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    p = projects.copy()
    p["obligated_date_key"] = p["obligated_date"].dt.strftime("%Y%m%d").astype("Int64")
    p["declaration_date_key"] = p["declaration_date"].dt.strftime("%Y%m%d").astype("Int64")
    p["days_to_obligate"] = (p["obligated_date"] - p["declaration_date"]).dt.days
    p["obligation_fy"] = fiscal_year(p["obligated_date"])
    p["damage_category"] = p["damage_category_code"].map(DAMAGE_CATEGORIES).fillna("Unknown")

    fact = p[
        [
            c
            for c in (
                "id",
                "disaster_number",
                "applicant_id",
                "pw_number",
                "state_code",
                "damage_category_code",
                "damage_category",
                "project_size",
                "declaration_date_key",
                "obligated_date_key",
                "days_to_obligate",
                "obligation_fy",
                "project_amount",
                "federal_share_obligated",
                "total_obligated",
            )
            if c in p.columns
        ]
    ]

    dim_disaster = declarations.copy()
    dim_disaster["declaration_fy"] = fiscal_year(dim_disaster["declaration_date"])
    # Declarations that appear only in the projects table still need a dimension row.
    missing = set(p["disaster_number"].dropna()) - set(dim_disaster["disaster_number"].dropna())
    if missing:
        extra = (
            p[p["disaster_number"].isin(missing)]
            .groupby("disaster_number", as_index=False)
            .agg(
                declaration_date=("declaration_date", "min"),
                incident_type=("incident_type", "first"),
                state=("state", "first"),
            )
        )
        extra["declaration_fy"] = fiscal_year(extra["declaration_date"])
        dim_disaster = pd.concat([dim_disaster, extra], ignore_index=True)

    return {
        "fact_pa_project": fact,
        "dim_disaster": dim_disaster,
        "dim_applicant": applicants,
        "dim_damage_category": pd.DataFrame(
            [
                {
                    "damage_category_code": k,
                    "damage_category": v,
                    "work_type": "Emergency"
                    if k in "AB"
                    else "Permanent"
                    if k in "CDEFG"
                    else "Mgmt",
                }
                for k, v in DAMAGE_CATEGORIES.items()
            ]
        ),
        "obligation_pace": obligation_pace(p),
    }


def obligation_pace(p: pd.DataFrame, as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """One row per declaration: how fast Public Assistance dollars were obligated.

    * days_to_first / days_to_50pct / days_to_80pct - days after declaration until the
      cumulative federal share obligated reached that share of today's total.
    * share_by_day_365 - share of today's total that was obligated within one year.
    * pace_index - share_by_day_365 divided by the median for the same incident type.
      Below 0.75 = "Slow"; flagged for follow-up on the watchlist page.
    """
    as_of = as_of or p["obligated_date"].max()
    df = p.dropna(subset=["declaration_date", "obligated_date"]).copy()
    df = df[df["federal_share_obligated"] > 0]
    df = df.sort_values(["disaster_number", "obligated_date"])
    df["cum"] = df.groupby("disaster_number")["federal_share_obligated"].cumsum()
    df["total"] = df.groupby("disaster_number")["federal_share_obligated"].transform("sum")
    df["cum_share"] = df["cum"] / df["total"]

    def first_day(g: pd.DataFrame, share: float) -> float:
        hit = g.loc[g["cum_share"] >= share - 1e-9, "days_to_obligate"]
        return float(hit.iloc[0]) if len(hit) else np.nan

    rows = []
    for dn, g in df.groupby("disaster_number"):
        decl = g["declaration_date"].iloc[0]
        rows.append(
            {
                "disaster_number": dn,
                "incident_type": g["incident_type"].iloc[0] if "incident_type" in g else None,
                "state_code": g["state_code"].iloc[0] if "state_code" in g else None,
                "declaration_date": decl,
                "age_days": (as_of - decl).days,
                "projects": len(g),
                "federal_share_obligated": g["federal_share_obligated"].sum(),
                "days_to_first": float(g["days_to_obligate"].min()),
                "days_to_50pct": first_day(g, 0.5),
                "days_to_80pct": first_day(g, 0.8),
                "share_by_day_365": g.loc[
                    g["days_to_obligate"] <= 365, "federal_share_obligated"
                ].sum()
                / g["federal_share_obligated"].sum(),
                "obligated_last_180d": g.loc[
                    g["obligated_date"] > as_of - pd.Timedelta(days=180), "federal_share_obligated"
                ].sum(),
            }
        )
    pace = pd.DataFrame(rows)
    if pace.empty:
        return pace
    mature = pace["age_days"] >= 365
    medians = (
        pace[mature].groupby("incident_type")["share_by_day_365"].median()
        if mature.any()
        else pd.Series(dtype=float)
    )
    pace["peer_median_share_365"] = pace["incident_type"].map(medians)
    pace["pace_index"] = pace["share_by_day_365"] / pace["peer_median_share_365"]
    pace["pace_status"] = np.select(
        [~mature, pace["pace_index"] < 0.75, pace["pace_index"] < 0.95],
        ["Too new to rate", "Slow", "Watch"],
        default="On pace",
    )
    return pace.sort_values(
        ["pace_status", "federal_share_obligated"], ascending=[True, False]
    ).reset_index(drop=True)
