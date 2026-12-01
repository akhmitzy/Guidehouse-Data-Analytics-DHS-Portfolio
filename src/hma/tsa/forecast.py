"""Forecast national daily checkpoint volume and turn it into screener-hour demand.

Approach (kept deliberately explainable for a non-technical audience):

1. Baseline - "same weekday last year, scaled by recent growth":
       yhat = y[t-364] * recent_yoy
   where recent_yoy compares the 28 days ending `horizon` days before t with the same
   window a year earlier. Uses only data available at the forecast origin.
2. Model - gradient boosting on calendar, holiday and the same lag features, predicting the
   ratio y / y[t-364] (stable across years) instead of raw volume.
3. Rolling-origin backtest - several 28-day windows; report MAPE for both so the model
   has to beat the baseline to earn its place.
4. Prediction band - empirical 10th/90th percentile of backtest percentage errors.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from hma.common.holidays import holiday_features

log = logging.getLogger(__name__)

LAG = 364  # 52 weeks: same weekday last year


def build_features(daily: pd.DataFrame, horizon: int = 28) -> pd.DataFrame:
    """daily: columns date, passengers (one row per day, gaps allowed)."""
    s = daily.set_index("date")["passengers"].asfreq("D")
    df = pd.DataFrame({"date": s.index, "y": s.values})
    df["lag_364"] = s.shift(LAG).values
    df["lag_371"] = s.shift(LAG + 7).values
    df["lag_357"] = s.shift(LAG - 7).values
    recent = s.shift(horizon).rolling(28, min_periods=20).mean()
    year_ago = s.shift(horizon + LAG).rolling(28, min_periods=20).mean()
    df["recent_yoy"] = (recent / year_ago).values
    d = df["date"]
    df["dow"] = d.dt.dayofweek
    df["month"] = d.dt.month
    doy = d.dt.dayofyear
    df["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    df = pd.concat([df, holiday_features(d)], axis=1)
    for c in ("is_federal_holiday", "thanksgiving_window", "winter_holiday_window"):
        df[c] = df[c].astype(int)
    df["baseline"] = df["lag_364"] * df["recent_yoy"]
    return df


FEATURES = [
    "dow",
    "month",
    "doy_sin",
    "doy_cos",
    "is_federal_holiday",
    "days_to_holiday",
    "days_since_holiday",
    "thanksgiving_window",
    "winter_holiday_window",
    "recent_yoy",
    "lag_371_ratio",
    "lag_357_ratio",
]


def _model_frame(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["lag_371_ratio"] = out["lag_371"] / out["lag_364"]
    out["lag_357_ratio"] = out["lag_357"] / out["lag_364"]
    out["target_ratio"] = out["y"] / out["lag_364"]
    return out


def _fit(train: pd.DataFrame) -> HistGradientBoostingRegressor:
    train = train.dropna(subset=FEATURES + ["target_ratio"])
    model = HistGradientBoostingRegressor(
        max_iter=300, learning_rate=0.05, max_leaf_nodes=31, l2_regularization=1.0, random_state=7
    )
    model.fit(train[FEATURES], train["target_ratio"])
    return model


def mape(actual: pd.Series, pred: pd.Series) -> float:
    mask = actual.notna() & pred.notna() & (actual > 0)
    return float((abs(actual[mask] - pred[mask]) / actual[mask]).mean() * 100)


@dataclass
class BacktestResult:
    folds: pd.DataFrame  # one row per fold with MAPE for baseline and model
    predictions: pd.DataFrame  # date, actual, baseline, model, fold

    @property
    def model_mape(self) -> float:
        return float(self.folds["model_mape"].mean())

    @property
    def baseline_mape(self) -> float:
        return float(self.folds["baseline_mape"].mean())


def backtest(daily: pd.DataFrame, horizon: int = 28, folds: int = 4) -> BacktestResult:
    df = _model_frame(build_features(daily, horizon))
    last = df["date"].max()
    origins = [last - pd.Timedelta(days=horizon * k) for k in range(folds, 0, -1)]
    preds, rows = [], []
    for i, origin in enumerate(origins, start=1):
        train = df[df["date"] <= origin]
        test = df[(df["date"] > origin) & (df["date"] <= origin + pd.Timedelta(days=horizon))]
        test = test.dropna(subset=FEATURES + ["y", "lag_364"])
        if test.empty or len(train) < 400:
            continue
        model = _fit(train)
        p = test[["date", "y", "baseline"]].copy()
        p["model"] = model.predict(test[FEATURES]) * test["lag_364"]
        p["fold"] = i
        preds.append(p)
        rows.append(
            {
                "fold": i,
                "origin": origin,
                "days": len(p),
                "baseline_mape": mape(p["y"], p["baseline"]),
                "model_mape": mape(p["y"], p["model"]),
            }
        )
    if not rows:
        raise ValueError("not enough history to backtest (need ~14 months of daily data)")
    result = BacktestResult(
        pd.DataFrame(rows), pd.concat(preds, ignore_index=True).rename(columns={"y": "actual"})
    )
    log.info(
        "backtest: model MAPE %.2f%% vs baseline %.2f%% over %d folds",
        result.model_mape,
        result.baseline_mape,
        len(rows),
    )
    return result


def forecast(
    daily: pd.DataFrame, horizon: int = 28, bt: BacktestResult | None = None
) -> pd.DataFrame:
    """Forecast the next `horizon` days with an 80% empirical prediction band."""
    last = daily["date"].max()
    future = pd.DataFrame(
        {"date": pd.date_range(last + pd.Timedelta(days=1), periods=horizon), "passengers": np.nan}
    )
    df = _model_frame(build_features(pd.concat([daily, future], ignore_index=True), horizon))
    model = _fit(df[df["date"] <= last])
    fut = df[df["date"] > last].copy()
    fut["forecast"] = model.predict(fut[FEATURES].fillna(0)) * fut["lag_364"]

    lo_q, hi_q = -0.08, 0.08  # fallback band if no backtest is supplied
    if bt is not None and not bt.predictions.empty:
        err = (bt.predictions["actual"] - bt.predictions["model"]) / bt.predictions["model"]
        lo_q, hi_q = float(err.quantile(0.10)), float(err.quantile(0.90))
    fut["forecast_low"] = fut["forecast"] * (1 + lo_q)
    fut["forecast_high"] = fut["forecast"] * (1 + hi_q)
    return fut[["date", "forecast", "forecast_low", "forecast_high", "baseline"]].reset_index(
        drop=True
    )


def hourly_profile(hourly: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """Share of national daily volume by airport x weekday x hour, from the PDF data."""
    h = hourly.groupby(["date", "airport_code", "hour"], as_index=False)["throughput"].sum()
    h = h.merge(daily.rename(columns={"passengers": "national"}), on="date", how="inner")
    h["share"] = h["throughput"] / h["national"]
    h["dow"] = h["date"].dt.dayofweek
    return h.groupby(["airport_code", "dow", "hour"], as_index=False)["share"].mean()


def staffing_forecast(
    fc: pd.DataFrame, profile: pd.DataFrame, pax_per_screener_hour: float = 150
) -> pd.DataFrame:
    """Expand the national forecast to airport x hour passengers and screener-hours.

    pax_per_screener_hour is a planning assumption, exposed as a what-if parameter
    in Power BI - it is not a TSA standard.
    """
    f = fc.copy()
    f["dow"] = f["date"].dt.dayofweek
    out = f.merge(profile, on="dow", how="inner")
    for c in ("forecast", "forecast_low", "forecast_high"):
        out[c.replace("forecast", "pax")] = out[c] * out["share"]
    out["screener_hours"] = out["pax"] / pax_per_screener_hour
    out["screener_hours_high"] = out["pax_high"] / pax_per_screener_hour
    return (
        out[
            [
                "date",
                "airport_code",
                "hour",
                "pax",
                "pax_low",
                "pax_high",
                "screener_hours",
                "screener_hours_high",
            ]
        ]
        .sort_values(["date", "airport_code", "hour"])
        .reset_index(drop=True)
    )
