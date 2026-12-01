"""Run P2 end to end: daily volumes + hourly PDFs -> validated silver -> forecast gold."""

from __future__ import annotations

import logging

import pandas as pd

from hma.common.fiscal import date_dimension
from hma.common.storage import read_table, write_table
from hma.config import Settings
from hma.quality import rules as q
from hma.quality import validate, write_dq_results
from hma.tsa import extract as tx
from hma.tsa import forecast as tf
from hma.tsa import parse as tp

log = logging.getLogger(__name__)

DAILY_RULES = [
    q.not_null("date", "passengers"),
    q.in_range("passengers", low=50_000, high=4_000_000),
    q.unique_key("date"),
    q.min_rows(400),
    q.fresh_within("date", days=10),
]

HOURLY_RULES = [
    q.not_null("date", "hour", "airport_code", "checkpoint"),
    q.in_range("hour", low=0, high=23),
    q.in_range("throughput", low=0, high=20_000),
    q.not_null("throughput", severity="warn"),
    q.unique_key("date", "hour", "airport_code", "checkpoint"),
]


def reconcile(hourly: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """Sum of hourly airport data vs national daily total - catches dropped pages."""
    h = hourly.groupby("date", as_index=False)["throughput"].sum()
    r = h.merge(daily, on="date", how="left")
    r["coverage_share"] = r["throughput"] / r["passengers"]
    return r


def run(settings: Settings, skip_extract: bool = False) -> None:
    dd = settings.data_dir
    cfg = settings.section("tsa")
    horizon = int(cfg.get("forecast_horizon_days", 28))

    if skip_extract:
        daily = read_table(dd, "bronze", "tsa", "daily_raw")
    else:
        daily = tx.extract_daily(settings)
        write_table(daily, dd, "bronze", "tsa", "daily_raw")
    d_check = validate(daily, DAILY_RULES, dataset="tsa_daily")
    write_dq_results(d_check, dd)
    daily = d_check.clean
    write_table(daily, dd, "silver", "tsa", "daily")

    pdf_dir = dd / cfg.get("pdf_dir", "bronze/tsa/pdfs")
    hourly_bronze = dd / "bronze" / "tsa" / "hourly_raw.parquet"
    if pdf_dir.exists() and any(pdf_dir.glob("*.pdf")):
        hourly = tp.parse_folder(pdf_dir)
    elif hourly_bronze.exists():
        hourly = pd.read_parquet(hourly_bronze)
    else:
        hourly = pd.DataFrame()
        log.warning("no hourly PDFs found in %s - skipping the staffing forecast", pdf_dir)

    bt = tf.backtest(daily, horizon=horizon, folds=int(cfg.get("backtest_folds", 4)))
    fc = tf.forecast(daily, horizon=horizon, bt=bt)
    write_table(bt.folds, dd, "gold", "tsa", "backtest_folds")
    write_table(bt.predictions, dd, "gold", "tsa", "backtest_predictions")
    write_table(fc, dd, "gold", "tsa", "forecast_daily")

    if not hourly.empty:
        h_check = validate(hourly, HOURLY_RULES, dataset="tsa_hourly")
        write_dq_results(h_check, dd)
        hourly = h_check.clean
        write_table(hourly, dd, "silver", "tsa", "hourly")
        write_table(reconcile(hourly, daily), dd, "gold", "tsa", "reconciliation")
        heat = (
            hourly.assign(dow=hourly["date"].dt.dayofweek)
            .groupby(["airport_code", "dow", "hour"], as_index=False)["throughput"]
            .mean()
        )
        write_table(heat, dd, "gold", "tsa", "peak_heatmap")
        profile = tf.hourly_profile(hourly, daily)
        staff = tf.staffing_forecast(fc, profile, cfg.get("passengers_per_screener_hour", 150))
        write_table(staff, dd, "gold", "tsa", "staffing_forecast")

    start = str(daily["date"].min().date())
    end = str((fc["date"].max() + pd.Timedelta(days=365)).date())
    write_table(date_dimension(start, end), dd, "gold", "tsa", "dim_date")
    log.info(
        "P2 done. Backtest MAPE: model %.2f%%, baseline %.2f%%", bt.model_mape, bt.baseline_mape
    )
