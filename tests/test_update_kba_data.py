"""Offline unit tests for scripts/update_kba_data.py::transform."""

import pandas as pd
import pytest

from update_kba_data import transform

EXPECTED_COLUMNS = [
    "AGS",
    "zulassungsbezirk",
    "bev_bestand",
    "phev_bestand",
    "Berichtszeitpunkt",
]


def _raw_kba_df(**overrides) -> pd.DataFrame:
    """Build a fresh single-row DataFrame using the raw KBA API column names.

    A new frame is created per call because ``transform()`` writes derived
    columns directly onto the renamed frame.

    :param overrides: column values replacing the default sample row
    :return: single-row DataFrame matching the ArcGIS response schema
    """
    row = {
        "Schluessel_Zulbz": "08111",
        "Zulassungsbezirk": "Stuttgart",
        "Pkw_insgesamt": 100000,
        "Pkw_BEV_Anteil": 10.0,
        "Pkw_Plug_In_Hybrid_Anteil": 5.0,
        "Berichtszeitpunkt": "2026-01-01",
    }
    row.update(overrides)
    return pd.DataFrame([row])


def test_output_schema_and_rename():
    """:return: None; verifies exact output columns, order, and renamed values."""
    result = transform(_raw_kba_df())
    assert list(result.columns) == EXPECTED_COLUMNS
    assert result["AGS"].iloc[0] == "08111"
    assert result["zulassungsbezirk"].iloc[0] == "Stuttgart"
    assert result["Berichtszeitpunkt"].iloc[0] == "2026-01-01"


def test_bev_calculation():
    """:return: None; verifies BEV stock from 100,000 cars at 10.0%."""
    result = transform(_raw_kba_df(Pkw_insgesamt=100000, Pkw_BEV_Anteil=10.0))
    assert result["bev_bestand"].iloc[0] == 10000


def test_phev_calculation():
    """:return: None; verifies PHEV stock from 100,000 cars at 5.0%."""
    result = transform(_raw_kba_df(Pkw_insgesamt=100000, Pkw_Plug_In_Hybrid_Anteil=5.0))
    assert result["phev_bestand"].iloc[0] == 5000


@pytest.mark.parametrize(
    ("pkw_insgesamt", "anteil", "expected"),
    [
        (12345, 1.0, 123),
        (10001, 1.0, 100),
        (12355, 1.0, 124),
    ],
)
def test_rounding(pkw_insgesamt, anteil, expected):
    """Verify rounding of derived BEV and PHEV stock counts.

    :param pkw_insgesamt: total passenger cars in the district
    :param anteil: share percentage for BEV and PHEV
    :param expected: expected rounded absolute count
    :return: None
    """
    result = transform(
        _raw_kba_df(
            Pkw_insgesamt=pkw_insgesamt,
            Pkw_BEV_Anteil=anteil,
            Pkw_Plug_In_Hybrid_Anteil=anteil,
        )
    )
    assert result["bev_bestand"].iloc[0] == expected
    assert result["phev_bestand"].iloc[0] == expected


@pytest.mark.parametrize("raw_ags", ["8111", 8111, "08111"])
def test_ags_zfill(raw_ags):
    """Verify AGS codes are zero-padded to five characters.

    :param raw_ags: raw district key as string or integer
    :return: None
    """
    result = transform(_raw_kba_df(Schluessel_Zulbz=raw_ags))
    assert result["AGS"].iloc[0] == "08111"


def test_count_dtypes_are_int64():
    """:return: None; verifies derived stock columns are int64, not float."""
    result = transform(_raw_kba_df())
    assert result["bev_bestand"].dtype == "int64"
    assert result["phev_bestand"].dtype == "int64"


@pytest.mark.parametrize(
    "overrides",
    [
        # KBA replaces suppressed values with "." for privacy reasons.
        {"Pkw_BEV_Anteil": ".", "Pkw_Plug_In_Hybrid_Anteil": "."},
        {"Pkw_BEV_Anteil": None, "Pkw_Plug_In_Hybrid_Anteil": None},
        {"Pkw_insgesamt": "."},
        {"Pkw_insgesamt": None},
    ],
)
def test_suppressed_and_missing_values_become_zero(overrides):
    """Verify KBA suppression markers and nulls coerce to 0 without crashing.

    :param overrides: column overrides simulating suppressed or missing inputs
    :return: None
    """
    result = transform(_raw_kba_df(**overrides))
    assert result["bev_bestand"].iloc[0] == 0
    assert result["phev_bestand"].iloc[0] == 0
    assert result["bev_bestand"].dtype == "int64"
    assert result["phev_bestand"].dtype == "int64"
