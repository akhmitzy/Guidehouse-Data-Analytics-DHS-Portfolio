import pandas as pd

from hma.fema import transform as ft
from hma.quality import validate


def test_snake_case():
    assert ft.snake("federalShareObligated") == "federal_share_obligated"
    assert ft.snake("id") == "id"


def test_silver_projects_types_and_dedup(fema_raw):
    raw = fema_raw["projects"] + [dict(fema_raw["projects"][5], lastRefresh="2020-01-01T00:00:00Z")]
    df = ft.silver_projects(raw)
    assert pd.api.types.is_datetime64_any_dtype(df["obligated_date"])
    assert df.duplicated(["disaster_number", "pw_number", "applicant_id"]).sum() == 0
    assert set(df["damage_category_code"].dropna()) <= set(ft.DAMAGE_CATEGORIES)


def test_rules_catch_planted_bad_rows(fema_raw):
    res = validate(ft.silver_projects(fema_raw["projects"]), ft.PROJECT_RULES, "fema")
    assert len(res.quarantined) == 2  # samples plant exactly two bad rows


def test_gold_model_keys_join(fema_raw):
    projects = validate(ft.silver_projects(fema_raw["projects"]), ft.PROJECT_RULES, "f").clean
    gold = ft.gold_model(
        projects,
        ft.silver_declarations(fema_raw["declarations"]),
        ft.silver_applicants(fema_raw["applicants"]),
    )
    fact, dim = gold["fact_pa_project"], gold["dim_disaster"]
    assert set(fact["disaster_number"]) <= set(dim["disaster_number"])
    assert (fact["days_to_obligate"] >= 0).all()


def test_obligation_pace_logic():
    decl = pd.Timestamp("2024-01-01")
    p = pd.DataFrame(
        {
            "disaster_number": [1, 1, 1, 2, 2],
            "incident_type": ["Flood"] * 5,
            "state_code": ["TX"] * 5,
            "declaration_date": [decl] * 5,
            "obligated_date": pd.to_datetime(
                ["2024-01-11", "2024-03-01", "2025-06-01", "2024-02-01", "2024-02-02"]
            ),
            "federal_share_obligated": [50.0, 30.0, 20.0, 60.0, 40.0],
        }
    )
    p["days_to_obligate"] = (p["obligated_date"] - p["declaration_date"]).dt.days
    pace = ft.obligation_pace(p, as_of=pd.Timestamp("2026-01-01")).set_index("disaster_number")
    assert pace.loc[1, "days_to_first"] == 10
    assert pace.loc[1, "days_to_50pct"] == 10
    assert pace.loc[1, "days_to_80pct"] == 60
    assert round(pace.loc[1, "share_by_day_365"], 2) == 0.80
    assert pace.loc[2, "share_by_day_365"] == 1.0
    assert pace.loc[1, "pace_status"] in {"Watch", "Slow"}
