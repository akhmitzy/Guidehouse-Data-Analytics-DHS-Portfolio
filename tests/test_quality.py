import pandas as pd
import pytest

from hma.quality import rules as q


@pytest.fixture
def df():
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 3],
            "amount": [10.0, -5.0, None, 20.0],
            "cat": ["A", "B", "X", "A"],
        }
    )


def test_error_rules_quarantine_rows_with_reason(df):
    res = q.validate(df, [q.not_null("amount"), q.in_range("amount", low=0)], "t")
    assert len(res.clean) == 2
    assert set(res.quarantined["dq_reject_reason"]) == {"not_null[amount]", "in_range[amount]"}
    assert not res.passed


def test_warn_rules_keep_rows(df):
    res = q.validate(df, [q.allowed_values("cat", {"A", "B"})], "t")
    assert len(res.clean) == 4
    row = res.results.iloc[0]
    assert row["rows_failed"] == 1 and row["severity"] == "warn"
    assert res.passed  # warnings never fail the run


def test_table_rules(df):
    res = q.validate(df, [q.unique_key("id"), q.min_rows(10)], "t")
    assert res.results["passed"].tolist() == [False, False]
    assert "1 duplicate" in res.results.iloc[0]["detail"]


def test_rule_needs_exactly_one_check():
    with pytest.raises(ValueError):
        q.Rule("bad", "no checks")


def test_write_dq_results_appends(tmp_path, df):
    res = q.validate(df, [q.min_rows(1)], "t")
    q.write_dq_results(res, tmp_path)
    q.write_dq_results(res, tmp_path)
    out = pd.read_parquet(tmp_path / "gold" / "quality" / "dq_results.parquet")
    assert len(out) == 2
