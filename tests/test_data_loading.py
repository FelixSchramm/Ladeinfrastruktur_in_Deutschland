"""Tests for connector aggregation and power category classification."""

import numpy as np
import pandas as pd
import pytest

from config import KAT_HPC, KAT_NORMAL, KAT_SCHNELL
from data_loading import _aggregate_to_ladepunkte, _leistungskategorie


def _connector_rows():
    """Build a small connector-level frame incl. a missing station id."""
    return pd.DataFrame(
        {
            "ladestation_id": ["s1", "s1", "s1", np.nan, np.nan],
            "ladepunkt_id": [
                "e1#CCS",
                "e1#Type2",
                "e2#CCS",
                "e3#CCS",
                "e3#CHAdeMO",
            ],
            "LadeleistungInKW": [150.0, 22.0, 50.0, 11.0, 22.0],
            "Steckertyp": ["CCS", "Type2", "CCS", "CCS", "CHAdeMO"],
        }
    )


def test_one_row_per_evse():
    """:return: None; connectors of one EVSE collapse into one row."""
    assert len(_aggregate_to_ladepunkte(_connector_rows())) == 3


def test_max_power_and_combined_plugs():
    """:return: None; power is the maximum, plug types are joined."""
    result = _aggregate_to_ladepunkte(_connector_rows())
    first = result.iloc[0]
    assert first["LadeleistungInKW"] == 150.0
    assert first["Steckertyp"] == "CCS, Type2"


def test_missing_station_id_is_kept():
    """:return: None; rows without station id are aggregated, not dropped."""
    result = _aggregate_to_ladepunkte(_connector_rows())
    assert result["LadeleistungInKW"].iloc[2] == 22.0


@pytest.mark.parametrize(
    ("leistung", "expected"),
    [
        # HPC boundary is inclusive (>= 150 kW)
        (150, KAT_HPC),
        (149.9, KAT_SCHNELL),
        # Fast-charging range
        (99, KAT_SCHNELL),
        (50, KAT_SCHNELL),
        (23, KAT_SCHNELL),
        # Fast-charging boundary is exclusive (> 22 kW)
        (22.0001, KAT_SCHNELL),
        (22, KAT_NORMAL),
        # Normal-charging range
        (11, KAT_NORMAL),
        (0, KAT_NORMAL),
    ],
)
def test_leistungskategorie_thresholds(leistung, expected):
    """Verify kW-to-category classification including inclusive/exclusive boundaries.

    :param leistung: charging power in kW
    :param expected: expected category constant from ``config``
    :return: None
    """
    assert _leistungskategorie(leistung) == expected


def test_leistungskategorie_nan_falls_back_to_normal():
    """Document current NaN handling in ``_leistungskategorie``.

    Both ``>=`` and ``>`` evaluate to ``False`` for NaN, so execution falls
    through to the ``else`` branch and returns ``KAT_NORMAL``. Keeping this
    explicit makes any future behavioral change visible.

    :return: None
    """
    assert _leistungskategorie(float("nan")) == KAT_NORMAL
