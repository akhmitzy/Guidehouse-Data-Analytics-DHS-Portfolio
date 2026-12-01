import pandas as pd
import pytest

from hma import samples
from hma.tsa import forecast as tf
from hma.tsa import parse as tp
from hma.tsa.extract import parse_daily_html

HEADER = ["Date", "Hour of Day", "Airport", "City", "State", "Checkpoint", "Throughput"]


def test_rows_to_frame_forward_fills_grouped_values():
    rows = [
        HEADER,
        ["1/3/2021", "00:00", "ATL", "Atlanta", "GA", "Main Checkpoint", "60"],
        [None, None, "DEN", "Denver", "CO", "North", "1,049"],
        [None, "01:00", "ATL", "Atlanta", "GA", "Main Checkpoint", "48"],
        HEADER,  # repeated header on the next page
        [None, None, "DEN", "Denver", "CO", "North", ""],
    ]
    df = tp.rows_to_frame(rows)
    assert len(df) == 4
    assert (df["date"] == pd.Timestamp("2021-01-03")).all()
    assert df["hour"].tolist() == [0, 0, 1, 1]
    assert df.loc[1, "throughput"] == 1049
    assert pd.isna(df.loc[3, "throughput"])


def test_explode_multiline_cells():
    row = ["1/3/2021", "00:00", "ANC\nATL", "Anchorage\nAtlanta", "AK\nGA", "S\nMain", "5\n7"]
    out = tp.explode_multiline(row)
    assert len(out) == 2
    assert out[1][2] == "ATL" and out[1][0] is None and out[1][6] == "7"


def test_header_mapping_handles_new_layout():
    hdr = [
        "Date",
        "Hour of Day",
        "Airport Code",
        "Airport Name",
        "City",
        "State",
        "Checkpoint",
        "Total Throughput",
    ]
    assert tp._map_header(hdr) == [
        "date",
        "hour",
        "airport_code",
        "airport_name",
        "city",
        "state",
        "checkpoint",
        "throughput",
    ]


def test_parse_real_pdf(tmp_path):
    reportlab = pytest.importorskip("reportlab")  # noqa: F841
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

    data = [HEADER] + [
        [
            "1/24/2021" if i == 0 else "",
            f"{i:02d}:00",
            "JFK",
            "New York",
            "NY",
            "Terminal 4",
            str(100 + i),
        ]
        for i in range(24)
    ]
    path = tmp_path / "tsa-throughput-sample.pdf"
    t = Table(data)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, "black")]))
    SimpleDocTemplate(str(path), pagesize=letter).build([t])

    df = tp.parse_pdf(path)
    assert len(df) == 24
    assert df["throughput"].sum() == sum(100 + i for i in range(24))
    assert (df["date"] == pd.Timestamp("2021-01-24")).all()


def test_parse_daily_html():
    html = (
        "<table><tr><th>Date</th><th>Numbers</th></tr>"
        "<tr><td>5/26/2025</td><td>2,794,349</td></tr>"
        "<tr><td>5/25/2025</td><td>2,455,905</td></tr></table>"
    )
    df = parse_daily_html(html)
    assert df["passengers"].tolist() == [2455905, 2794349]


def test_backtest_beats_naive_noise(tsa_daily):
    bt = tf.backtest(tsa_daily, horizon=28, folds=2)
    assert len(bt.folds) == 2
    assert bt.model_mape < 8 and bt.baseline_mape < 8


def test_forecast_band_and_staffing(tsa_daily):
    bt = tf.backtest(tsa_daily, horizon=28, folds=2)
    fc = tf.forecast(tsa_daily, horizon=28, bt=bt)
    assert len(fc) == 28
    assert (fc["forecast_low"] <= fc["forecast"]).all()
    assert (fc["forecast"] <= fc["forecast_high"]).all()

    hourly = samples.tsa_hourly_samples(tsa_daily, weeks=4)
    staff = tf.staffing_forecast(fc, tf.hourly_profile(hourly, tsa_daily), 150)
    assert set(staff["hour"]) == set(range(24))
    assert (staff["screener_hours"] == staff["pax"] / 150).all()
