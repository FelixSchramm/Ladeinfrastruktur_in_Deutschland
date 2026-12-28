"""End-to-end smoke tests for ``01_app/app.py`` using Streamlit ``AppTest``."""

import os
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import data_loading

REPO_ROOT = Path(__file__).resolve().parent.parent
APP = REPO_ROOT / "01_app" / "app.py"
# AppTest limits wall-clock time, so a busy machine fails a healthy app. The
# first run also reads the shapefile: about 4 s on an idle Raspberry Pi, more
# than 30 s under heavy load. The limit only has to catch a hanging app.
APP_TIMEOUT_SECONDS = 180
_R2_ENV_VARS = (
    "R2_ENDPOINT",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
)


def _has_r2_credentials() -> bool:
    """Check whether all required R2 environment variables are set.

    :return: True if every R2 credential variable is present and non-empty.
    """
    return all(os.environ.get(name) for name in _R2_ENV_VARS)


def _sample_charging_df() -> pd.DataFrame:
    """Build a minimal connector-level charging register DataFrame.

    Includes two federal states, three power categories, multiple years, and
    one multi-connector EVSE so ``load_data`` aggregation runs end-to-end.

    :return: Synthetic DataFrame matching the raw BNetzA parquet schema.
    """
    return pd.DataFrame(
        {
            "ladestation_id": ["s1", "s1", "s2", "s3"],
            "ladepunkt_id": [
                "EVSE-1#Type2",
                "EVSE-1#CCS",
                "EVSE-2#CCS",
                "EVSE-3#Type2",
            ],
            "Inbetriebnahmedatum": [
                "2019-06-01",
                "2019-06-01",
                "2023-03-15",
                "2025-01-10",
            ],
            "Bundesland": [
                "Schleswig-Holstein",
                "Schleswig-Holstein",
                "Berlin",
                "Berlin",
            ],
            "KreisKreisfreieStadt": [
                "Flensburg, Stadt",
                "Flensburg, Stadt",
                "Berlin, Stadt",
                "Berlin, Stadt",
            ],
            "ARS": ["01001", "01001", "11000", "11000"],
            "Ort": ["Flensburg", "Flensburg", "Berlin", "Berlin"],
            "PLZ": ["24937", "24937", "10115", "10117"],
            "Strasse": ["Nordstrasse", "Nordstrasse", "Mitte", "Linden"],
            "Hausnummer": ["1", "1", "2", "3"],
            "BetreiberBereinigt": ["Op Nord", "Op Nord", "Op Berlin", "Op Berlin"],
            "LadeleistungInKW": [22.0, 150.0, 50.0, 22.0],
            "InstallierteLadeleistungNLL": [150_000.0, 150_000.0, 50_000.0, 22_000.0],
            "Steckertyp": ["AC Typ 2", "DC CCS", "DC CCS", "AC Typ 2"],
            "ArtLadeeinrichtung": [
                "Schnellladeeinrichtung",
                "Schnellladeeinrichtung",
                "Schnellladeeinrichtung",
                "Normalladeeinrichtung",
            ],
            "Breitengrad": [54.78, 54.78, 52.52, 52.51],
            "Laengengrad": [9.43, 9.43, 13.40, 13.38],
        }
    )


def _sample_kba_df() -> pd.DataFrame:
    """Build a minimal KBA EV-stock DataFrame matching the synthetic ARS codes.

    :return: Synthetic DataFrame matching the KBA parquet schema.
    """
    return pd.DataFrame(
        {
            "AGS": ["01001", "11000"],
            "bev_bestand": [2000, 30000],
            "phev_bestand": [1000, 15000],
            "Berichtszeitpunkt": ["2025.01", "2025.01"],
        }
    )


def _make_r2_reader(charging_df: pd.DataFrame, kba_df: pd.DataFrame | None):
    """Create a stub replacement for ``data_loading._read_r2_parquet``.

    :param charging_df: DataFrame returned for ``CHARGING_KEY``.
    :param kba_df: DataFrame returned for ``KBA_KEY``, or None to simulate failure.
    :return: Callable matching ``_read_r2_parquet(key)``.
    """

    def _reader(key: str) -> tuple[pd.DataFrame, str | None]:
        if key == data_loading.CHARGING_KEY:
            return charging_df.copy(), "2026-12-01"
        if key == data_loading.KBA_KEY:
            if kba_df is None:
                raise FileNotFoundError("KBA dataset unavailable")
            return kba_df.copy(), "2026-12-01"
        raise KeyError(f"Unexpected R2 key: {key}")

    return _reader


@pytest.fixture(autouse=True)
def _isolate_loader_caches():
    """Clear data loader caches before and after each smoke test.

    :return: Generator yielding control to the test body.
    """
    data_loading.load_data.clear()
    data_loading.load_kba_data.clear()
    yield
    data_loading.load_data.clear()
    data_loading.load_kba_data.clear()


def test_app_runs_without_exception_with_synthetic_data(monkeypatch):
    """Verify full app startup and rendering across all tabs without R2 access.

    :param monkeypatch: Pytest fixture for patching environment and attributes.
    :return: None; asserts no exceptions and core UI elements are rendered.
    """
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setattr(
        data_loading,
        "_read_r2_parquet",
        _make_r2_reader(_sample_charging_df(), _sample_kba_df()),
    )

    at = AppTest.from_file(str(APP), default_timeout=APP_TIMEOUT_SECONDS).run()

    assert not at.exception, at.exception
    assert not at.error, at.error
    assert not at.warning, at.warning
    assert [t.value for t in at.title] == ["Ladeinfrastruktur in Deutschland"]
    assert len(at.metric) == 8
    assert [tab.label for tab in at.tabs] == [
        "Überblick",
        "Analysen",
        "Landkreise",
        "Daten",
        "Hinweise",
    ]
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Ladestationen"] == "3"
    assert metrics["Ladepunkte"] == "3"


def test_app_filter_rerun_without_exception(monkeypatch):
    """Verify sidebar filter interaction triggers a clean re-run and updates KPIs.

    :param monkeypatch: Pytest fixture for patching environment and attributes.
    :return: None; asserts no exceptions and filtered count decreases.
    """
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setattr(
        data_loading,
        "_read_r2_parquet",
        _make_r2_reader(_sample_charging_df(), _sample_kba_df()),
    )

    at = AppTest.from_file(str(APP), default_timeout=APP_TIMEOUT_SECONDS).run()
    assert not at.exception, at.exception
    unfiltered_lp = {m.label: m.value for m in at.metric}["Ladepunkte"]
    assert unfiltered_lp == "3"

    at.sidebar.multiselect(key="flt_bundesland").select("Berlin").run()

    assert not at.exception, at.exception
    assert not at.error, at.error
    filtered_lp = {m.label: m.value for m in at.metric}["Ladepunkte"]
    assert filtered_lp == "2"


def test_app_runs_without_geodata_and_kba(monkeypatch, tmp_path):
    """Verify app degrades cleanly when shapefile and KBA data are unavailable.

    :param monkeypatch: Pytest fixture for patching environment and attributes.
    :param tmp_path: Temporary directory providing a nonexistent shapefile path.
    :return: None; asserts no exceptions and fallback warning/header text.
    """
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setattr(
        data_loading,
        "_read_r2_parquet",
        _make_r2_reader(_sample_charging_df(), None),
    )
    monkeypatch.setattr(data_loading, "SHAPEFILE", tmp_path / "missing.shp")
    data_loading.load_geodata.clear()

    try:
        at = AppTest.from_file(str(APP), default_timeout=APP_TIMEOUT_SECONDS).run()
    finally:
        data_loading.load_geodata.clear()

    assert not at.exception, at.exception
    assert not at.error, at.error
    assert any("Shapefile" in w.value for w in at.warning)
    assert any("KBA: –" in m.value for m in at.markdown)
    assert len(at.metric) == 8


@pytest.mark.skipif(
    not _has_r2_credentials(),
    reason="R2 credentials not configured (offline/CI)",
)
def test_app_runs_against_live_r2(monkeypatch):
    """Verify full app startup against the live R2 parquet datasets when configured.

    :param monkeypatch: Pytest fixture for setting the working directory.
    :return: None; asserts no exceptions and eight KPI tiles are rendered.
    """
    monkeypatch.chdir(REPO_ROOT)

    at = AppTest.from_file(str(APP), default_timeout=APP_TIMEOUT_SECONDS).run()

    assert not at.exception, at.exception
    assert not at.error, at.error
    assert len(at.metric) == 8
