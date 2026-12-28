"""Tests for KPI formatting and the two-row KPI overview section."""

from streamlit.testing.v1 import AppTest

from sections.kpis import _de_dec

# The AppTest default of 3 s is wall-clock time and too tight for a busy machine.
APP_TIMEOUT_SECONDS = 60


def test_de_dec_formatting():
    """:return: None; verifies German decimal comma and thousands separator."""
    assert _de_dec(65.1) == "65,1"
    assert _de_dec(1.84, 1) == "1,8"
    assert _de_dec(12.345, 2) == "12,35"
    assert _de_dec(1234.5, 1) == "1.234,5"


def test_render_kpis_shows_eight_tiles_with_expected_values():
    """:return: None; verifies all 8 KPI labels and formatted values."""

    def _app():
        import pandas as pd

        from config import KAT_HPC, KAT_NORMAL
        from sections.kpis import render_kpis

        df = pd.DataFrame(
            {
                "ladestation_id": ["s1", "s1", "s2"],
                "LadeleistungInKW": [150.0, 22.0, 150.0],
                "InstallierteLadeleistungNLL": [172_000.0, 172_000.0, 150_000.0],
                "BetreiberBereinigt": ["Op A", "Op A", "Op B"],
                "Ort": ["Berlin", "Berlin", "Hamburg"],
                "Jahr": [2024, 2024, 2025],
                "Leistungskategorie": [KAT_HPC, KAT_NORMAL, KAT_HPC],
            }
        )
        render_kpis(df)

    at = AppTest.from_function(_app, default_timeout=APP_TIMEOUT_SECONDS).run()
    assert not at.exception, at.exception

    metrics = {m.label: m.value for m in at.metric}
    assert len(at.metric) == 8
    assert list(metrics.keys()) == [
        "Ladestationen",
        "Ladepunkte",
        "HPC-Ladepunkte",
        "Gesamtleistung",
        "Betreiber",
        "Ø Leistung je Ladepunkt",
        "Ø Ladepunkte je Station",
        "Orte mit Ladeinfrastruktur",
    ]
    assert metrics["Ladestationen"] == "2"
    assert metrics["Ladepunkte"] == "3"
    assert metrics["HPC-Ladepunkte"] == "2"
    assert metrics["Gesamtleistung"] == "0,32 GW"
    assert metrics["Betreiber"] == "2"
    assert metrics["Ø Leistung je Ladepunkt"] == "107,3 kW"
    assert metrics["Ø Ladepunkte je Station"] == "1,5"
    assert metrics["Orte mit Ladeinfrastruktur"] == "2"


def test_render_kpis_handles_missing_station_ids_and_power():
    """:return: None; verifies fallback dash instead of crash or 'nan kW'."""

    def _app():
        from unittest.mock import patch

        import pandas as pd

        from sections.kpis import render_kpis

        df = pd.DataFrame(
            {
                "ladestation_id": [float("nan"), float("nan")],
                "LadeleistungInKW": [float("nan"), float("nan")],
                "InstallierteLadeleistungNLL": [0.0, 0.0],
                "BetreiberBereinigt": ["Op A", "Op A"],
                "Ort": ["Berlin", "Berlin"],
            }
        )
        with patch("sections.kpis.render_zubau_charts"):
            render_kpis(df)

    at = AppTest.from_function(_app, default_timeout=APP_TIMEOUT_SECONDS).run()
    assert not at.exception, at.exception

    metrics = {m.label: m.value for m in at.metric}
    assert len(at.metric) == 8
    assert metrics["Ladestationen"] == "0"
    assert metrics["Ladepunkte"] == "2"
    assert metrics["Ø Leistung je Ladepunkt"] == "–"
    assert metrics["Ø Ladepunkte je Station"] == "–"
