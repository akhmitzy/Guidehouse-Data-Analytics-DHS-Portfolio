"""SYNTHETIC sample data shaped exactly like the real sources.

Used by `hma demo`, CI and the tests so the whole project runs without network access.
Every number here is generated - never present demo output as real DHS figures.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hma.common.holidays import federal_holidays
from hma.common.storage import write_raw_json, write_table

RNG_SEED = 20261201
STATES = [
    ("TX", "Texas"),
    ("FL", "Florida"),
    ("LA", "Louisiana"),
    ("CA", "California"),
    ("NC", "North Carolina"),
    ("PR", "Puerto Rico"),
    ("KY", "Kentucky"),
    ("NY", "New York"),
]
INCIDENTS = ["Hurricane", "Severe Storm", "Flood", "Fire", "Tornado"]


def fema_samples(n_disasters: int = 40, as_of: str = "2026-11-30") -> dict[str, list[dict]]:
    rng = np.random.default_rng(RNG_SEED)
    end = pd.Timestamp(as_of)
    projects, declarations, applicants = [], [], []
    pid = 0
    for i in range(n_disasters):
        dn = 4300 + i * 7
        st_code, st_name = STATES[rng.integers(len(STATES))]
        incident = INCIDENTS[rng.integers(len(INCIDENTS))]
        decl = end - pd.Timedelta(days=int(rng.integers(60, 3000)))
        declarations.append(
            {
                "disasterNumber": dn,
                "state": st_code,
                "declarationType": "DR",
                "declarationDate": decl.isoformat() + "Z",
                "incidentType": incident,
                "declarationTitle": f"{incident.upper()} (SYNTHETIC {i + 1})",
                "incidentBeginDate": (decl - pd.Timedelta(days=10)).isoformat() + "Z",
                "paProgramDeclared": True,
            }
        )
        slow = rng.random() < 0.2  # a few declarations obligate slowly on purpose
        for _ in range(int(rng.integers(5, 25))):
            app_id = f"{rng.integers(1, 999):03d}-{rng.integers(10000, 99999)}-00"
            applicants.append(
                {
                    "applicantId": app_id,
                    "applicantName": f"Applicant {app_id}",
                    "stateCode": st_code,
                }
            )
            for _ in range(int(rng.integers(1, 8))):
                pid += 1
                cat = rng.choice(
                    list("ABCDEFGZ"), p=[0.22, 0.25, 0.14, 0.04, 0.12, 0.13, 0.06, 0.04]
                )
                lag = rng.gamma(2.0, 260 if slow else 120)
                obl = decl + pd.Timedelta(days=int(lag))
                if obl > end:
                    continue
                large = rng.random() < 0.3
                amount = float(rng.lognormal(13.5 if large else 10.5, 1.0))
                projects.append(
                    {
                        "id": f"syn-{pid}",
                        "disasterNumber": dn,
                        "declarationDate": decl.isoformat() + "Z",
                        "incidentType": incident,
                        "pwNumber": pid,
                        "applicationTitle": f"Project {pid}",
                        "applicantId": app_id,
                        "damageCategoryCode": f"{cat} - x",
                        "projectSize": "Large" if large else "Small",
                        "county": "Statewide",
                        "state": st_name,
                        "stateCode": st_code,
                        "projectAmount": amount * 1.33,
                        "federalShareObligated": amount,
                        "totalObligated": amount * 1.33,
                        "obligatedDate": obl.isoformat() + "Z",
                        "lastRefresh": end.isoformat() + "Z",
                    }
                )
    # Two deliberately bad rows so the Data Health page has something to show.
    projects.append({**projects[0], "id": "syn-bad-1", "pwNumber": 999_991, "obligatedDate": None})
    projects.append(
        {**projects[1], "id": "syn-bad-2", "pwNumber": 999_992, "federalShareObligated": 9.9e12}
    )
    return {"projects": projects, "declarations": declarations, "applicants": applicants}


def tsa_daily_samples(start: str = "2022-01-01", end: str = "2026-11-29") -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED)
    dates = pd.date_range(start, end, freq="D")
    t = np.arange(len(dates))
    level = 2.05e6 * (1 + 0.035) ** (t / 365)
    dow = np.array([1.03, 0.90, 0.88, 1.00, 1.08, 0.95, 1.06])[dates.dayofweek]
    season = 1 + 0.09 * np.sin(2 * np.pi * (np.asarray(dates.dayofyear) - 100) / 365.25)
    y = np.asarray(level * dow * season, dtype=float)
    hol = {
        pd.Timestamp(d)
        for yr in range(dates.year.min(), dates.year.max() + 1)
        for d, name in federal_holidays(yr).items()
        if name == "Thanksgiving"
    }
    for d in hol:
        for off, f in {-2: 1.12, -1: 1.05, 0: 0.62, 3: 1.06, 4: 1.15}.items():
            idx = dates.get_indexer([d + pd.Timedelta(days=off)])[0]
            if idx >= 0:
                y[idx] *= f
    y *= rng.normal(1, 0.025, len(y))
    return pd.DataFrame({"date": dates, "passengers": y.round()})


def tsa_hourly_samples(daily: pd.DataFrame, weeks: int = 8) -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED + 1)
    airports = {
        "ATL": ("Main Checkpoint", 0.034),
        "DFW": ("Terminal D", 0.026),
        "DEN": ("North Checkpoint", 0.030),
        "ORD": ("Checkpoint 5", 0.024),
        "LAX": ("Terminal 4", 0.025),
        "SEA": ("Checkpoint 3", 0.016),
    }
    hours = np.arange(24)
    curve = np.exp(-((hours - 7) ** 2) / 6) + 0.8 * np.exp(-((hours - 16) ** 2) / 10) + 0.02
    curve /= curve.sum()
    recent = daily[daily["date"] > daily["date"].max() - pd.Timedelta(weeks=weeks)]
    rows = []
    for d, total in zip(recent["date"], recent["passengers"], strict=True):
        for code, (cp, share) in airports.items():
            vol = total * share * curve * rng.normal(1, 0.06, 24)
            rows += [
                {
                    "date": d,
                    "hour": int(h),
                    "airport_code": code,
                    "checkpoint": cp,
                    "throughput": max(0.0, round(v)),
                }
                for h, v in zip(hours, vol, strict=True)
            ]
    return pd.DataFrame(rows)


def budget_samples(fiscal_years: list[int], as_of_period: int = 2) -> dict:
    rng = np.random.default_rng(RNG_SEED + 2)
    years = []
    for fy in fiscal_years:
        resources = 1.0e11 * (1 + 0.03 * (fy - fiscal_years[0])) * rng.normal(1, 0.02)
        final_rate = rng.uniform(0.70, 0.78)
        last_p = as_of_period if fy == fiscal_years[-1] else 12
        slow = 0.85 if fy == fiscal_years[-1] else 1.0  # current year runs behind
        cum = [resources * final_rate * slow * (p / 12) ** 1.15 for p in range(2, last_p + 1)]
        years.append(
            {
                "fiscal_year": fy,
                "agency_budgetary_resources": resources,
                "agency_total_obligated": cum[-1],
                "agency_total_outlayed": cum[-1] * 0.8,
                "total_budgetary_resources": resources * 120,
                "agency_obligation_by_period": [
                    {"period": p, "obligated": c}
                    for p, c in zip(range(2, last_p + 1), cum, strict=True)
                ],
            }
        )
    accounts, comps = [], []
    names = [
        ("070-0530", "Operations and Support, CBP"),
        ("070-0700", "Disaster Relief Fund"),
        ("070-0610", "Operations and Support, Coast Guard"),
        ("070-0550", "Operations and Support, TSA"),
        ("070-0565", "Operations, CISA"),
    ]
    comp_names = [
        ("U.S. Customs and Border Protection", "CBP"),
        ("Federal Emergency Management Agency", "FEMA"),
        ("U.S. Coast Guard", "USCG"),
        ("Transportation Security Administration", "TSA"),
        ("Cybersecurity and Infrastructure Security Agency", "CISA"),
    ]
    for fy in fiscal_years:
        for code, name in names:
            ob = float(rng.lognormal(23, 0.5))
            accounts.append(
                {
                    "fiscal_year": fy,
                    "code": code,
                    "name": name,
                    "obligated_amount": ob,
                    "gross_outlay_amount": ob * 0.82,
                }
            )
        for name, abbr in comp_names:
            comps.append(
                {
                    "fiscal_year": fy,
                    "name": name,
                    "abbreviation": abbr,
                    "total_obligations": float(rng.lognormal(22.5, 0.6)),
                    "transaction_count": int(rng.integers(2_000, 40_000)),
                    "new_award_count": int(rng.integers(100, 3_000)),
                }
            )
    return {
        "budgetary_resources": {"toptier_code": "070", "agency_data_by_year": years},
        "federal_accounts": accounts,
        "sub_agencies": comps,
    }


def write_all(data_dir: Path, fiscal_years: list[int]) -> None:
    for name, recs in fema_samples().items():
        write_raw_json(data_dir, "fema", name, recs)
    daily = tsa_daily_samples()
    write_table(daily, data_dir, "bronze", "tsa", "daily_raw")
    write_table(tsa_hourly_samples(daily), data_dir, "bronze", "tsa", "hourly_raw")
    b = budget_samples(fiscal_years)
    write_raw_json(data_dir, "budget", "budgetary_resources", [b["budgetary_resources"]])
    write_raw_json(data_dir, "budget", "federal_accounts", b["federal_accounts"])
    write_raw_json(data_dir, "budget", "sub_agencies", b["sub_agencies"])
