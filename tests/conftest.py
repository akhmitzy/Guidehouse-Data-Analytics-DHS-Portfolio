import pytest

from hma import samples


@pytest.fixture(scope="session")
def fema_raw():
    return samples.fema_samples(n_disasters=12)


@pytest.fixture(scope="session")
def tsa_daily():
    return samples.tsa_daily_samples(start="2023-01-01", end="2026-11-29")


@pytest.fixture(scope="session")
def budget_raw():
    return samples.budget_samples([2023, 2024, 2025, 2026, 2027])
