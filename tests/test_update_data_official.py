"""Tests for the daily BNetzA API pipeline (etl/bnetza/update_data_official.py)."""

import pandas as pd
import pytest
import requests

from etl.bnetza import update_data_official
from etl.bnetza.update_data_official import (
    MAX_MISSING_REGION_RATIO,
    MAX_NAT_RATIO,
    MAX_RETRIES,
    MIN_RECORDS,
    PLAUSIBILITY_MIN_RATIO,
    REGION_COLUMNS,
    ExportNotReadyError,
    build_target,
    fetch_export,
    validate,
)


def _valid_df(
    n_stations: int = MIN_RECORDS,
    date: str = "2026-08-01",
) -> pd.DataFrame:
    """Build a minimal DataFrame that satisfies every guard in validate().

    :param n_stations: number of unique station rows to create
    :param date: ISO date string assigned to Inbetriebnahmedatum
    :return: DataFrame with the columns checked by validate()
    """
    return pd.DataFrame(
        {
            "ladestation_id": range(n_stations),
            "Inbetriebnahmedatum": pd.Timestamp(date),
            "Bundesland": "Bayern",
            "KreisKreisfreieStadt": "Muenchen",
        }
    )


def _station(
    station_id: str = "1001",
    company: str = "Beispiel Energie GmbH",
    evses: list[dict] | None = None,
    **overrides,
) -> dict:
    """Build a minimal valid charging-station payload dict.

    :param station_id: value for the mandatory id field
    :param company: value for operator.companyName
    :param evses: optional list of EVSE dicts; omitted if None
    :param overrides: extra or replacement top-level station fields
    :return: station dict matching the BNetzA JSON API shape
    """
    payload = {
        "id": station_id,
        "operator": {"companyName": company},
        "street": "Hauptstrasse",
        "house_no": "1",
        "address_addition": "Hinterhof",
        "postal_code": "80331",
        "city": "Muenchen",
        "state": "Bayern",
        "district_independent_city": "Muenchen",
        "coordinates": {"latitude": 48.137, "longitude": 11.576},
        "go_live_date": "15.03.2024",
        "max_electric_power_station": 172.0,
        "type": "Schnellladeeinrichtung",
    }
    if evses is not None:
        payload["evses"] = evses
    payload.update(overrides)
    return payload


class _FakeResponse:
    """Minimal stand-in for requests.Response in fetch_export() tests."""

    def __init__(self, status_code: int, payload: dict | None = None):
        """Initialize the fake HTTP response.

        :param status_code: HTTP status code to report
        :param payload: JSON payload returned by json()
        :return: None
        """
        self.status_code = status_code
        self._payload = payload or {}

    def raise_for_status(self) -> None:
        """Raise HTTPError for 4xx/5xx status codes.

        :return: None
        """
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self) -> dict:
        """Return the configured JSON payload.

        :return: payload dict
        """
        return self._payload


# ---------------------------------------------------------------------------
# validate(df, df_previous)
# ---------------------------------------------------------------------------


def test_validate_min_records_boundary():
    """:return: None; fails below MIN_RECORDS and passes exactly at it."""
    with pytest.raises(ValueError, match="Nur"):
        validate(_valid_df(MIN_RECORDS - 1), None)

    validate(_valid_df(MIN_RECORDS), None)


def test_validate_nat_ratio_boundary():
    """:return: None; fails above MAX_NAT_RATIO and passes exactly at it."""
    allowed_nat = int(MIN_RECORDS * MAX_NAT_RATIO)

    df_ok = _valid_df(MIN_RECORDS)
    df_ok.iloc[:allowed_nat, df_ok.columns.get_loc("Inbetriebnahmedatum")] = pd.NaT
    validate(df_ok, None)

    df_bad = _valid_df(MIN_RECORDS)
    df_bad.iloc[: allowed_nat + 1, df_bad.columns.get_loc("Inbetriebnahmedatum")] = (
        pd.NaT
    )
    with pytest.raises(ValueError, match="Inbetriebnahmedaten"):
        validate(df_bad, None)


@pytest.mark.parametrize("column", REGION_COLUMNS)
def test_validate_missing_region_ratio_boundary(column: str):
    """:return: None; each region column fails above MAX_MISSING_REGION_RATIO."""
    allowed_missing = int(MIN_RECORDS * MAX_MISSING_REGION_RATIO)

    df_ok = _valid_df(MIN_RECORDS)
    df_ok.iloc[:allowed_missing, df_ok.columns.get_loc(column)] = None
    validate(df_ok, None)

    df_bad = _valid_df(MIN_RECORDS)
    df_bad.iloc[: allowed_missing + 1, df_bad.columns.get_loc(column)] = None
    with pytest.raises(ValueError, match=column):
        validate(df_bad, None)


def test_validate_station_drop_against_previous_boundary():
    """:return: None; fails below PLAUSIBILITY_MIN_RATIO of previous count."""
    previous_count = 120_000
    min_allowed = int(PLAUSIBILITY_MIN_RATIO * previous_count)
    df_previous = _valid_df(previous_count)

    with pytest.raises(ValueError, match="eingebrochen"):
        validate(_valid_df(min_allowed - 1), df_previous)

    validate(_valid_df(min_allowed), df_previous)


def test_validate_skips_relative_checks_when_previous_is_none():
    """:return: None; first run without prior parquet does not fail."""
    validate(_valid_df(MIN_RECORDS), None)


def test_validate_older_max_date_warns_without_raising(capsys):
    """:return: None; stale max Inbetriebnahmedatum only prints a warning."""
    df_previous = _valid_df(MIN_RECORDS, date="2026-08-10")
    df_older = _valid_df(MIN_RECORDS, date="2026-08-01")

    validate(df_older, df_previous)

    captured = capsys.readouterr()
    assert "Warnung" in captured.out


# ---------------------------------------------------------------------------
# build_target(data)
# ---------------------------------------------------------------------------


def test_build_target_flattens_to_one_row_per_connector_and_counts_evses():
    """:return: None; verifies row count, AnzahlLadepunkteBNetzA and derived cols."""
    data = {
        "chargingStations": [
            _station(
                evses=[
                    {
                        "evse_id": "DE*ABC*E1",
                        "connectors": [
                            {
                                "connector_type": "CCS",
                                "max_electric_power_connector": 150.0,
                            },
                            {
                                "connector_type": "Type2",
                                "max_electric_power_connector": 22.0,
                            },
                        ],
                    },
                    {
                        "evse_id": "DE*ABC*E2",
                        "connectors": [
                            {
                                "connector_type": "CCS",
                                "max_electric_power_connector": 50.0,
                            }
                        ],
                    },
                ]
            )
        ]
    }

    df = build_target(data)

    assert len(df) == 3
    assert (df["AnzahlLadepunkteBNetzA"] == 2).all()
    assert list(df["Steckertyp"]) == ["CCS", "Type2", "CCS"]
    assert list(df["LadeleistungInKW"]) == [150.0, 22.0, 50.0]
    assert pd.api.types.is_datetime64_any_dtype(df["Inbetriebnahmedatum"])
    assert (df["Inbetriebnahmedatum"] == pd.Timestamp("2024-03-15")).all()
    assert (df["BetreiberBereinigt"] == "Beispiel Energie GmbH").all()
    assert (df["NennleistungBNetzA"] == 172.0).all()
    assert (df["LadeUseCase"] == "Unbekannt").all()
    assert list(df["ladepunkt_id"]) == [
        "DE*ABC*E1#CCS",
        "DE*ABC*E1#Type2",
        "DE*ABC*E2#CCS",
    ]


def test_build_target_unparseable_date_becomes_nat():
    """:return: None; invalid go_live_date is coerced to NaT."""
    data = {
        "chargingStations": [
            _station(
                go_live_date="2024-03-15",
                evses=[
                    {
                        "evse_id": "DE*ABC*E1",
                        "connectors": [{"connector_type": "CCS"}],
                    }
                ],
            )
        ]
    }

    df = build_target(data)

    assert pd.api.types.is_datetime64_any_dtype(df["Inbetriebnahmedatum"])
    assert pd.isna(df["Inbetriebnahmedatum"].iloc[0])


def test_build_target_ladepunkt_id_stable_and_falls_back_without_evse_id():
    """:return: None; ladepunkt_id is deterministic with and without evse_id."""
    data = {
        "chargingStations": [
            _station(
                station_id="42",
                evses=[
                    {
                        "evse_id": "DE*XYZ*E1",
                        "connectors": [{"connector_type": "CCS"}],
                    },
                    {
                        "evse_id": None,
                        "connectors": [{"connector_type": "Type2"}],
                    },
                ],
            )
        ]
    }

    first = build_target(data)
    second = build_target(data)

    assert list(first["ladepunkt_id"]) == list(second["ladepunkt_id"])
    assert list(first["ladepunkt_id"]) == ["DE*XYZ*E1#CCS", "42-1#Type2"]


def test_build_target_skips_station_without_evses_and_evse_without_connectors():
    """:return: None; empty stations and EVSEs yield no rows and do not crash."""
    data = {
        "chargingStations": [
            _station(station_id="empty-no-key"),
            _station(station_id="empty-list", evses=[]),
            _station(
                station_id="no-connectors",
                evses=[{"evse_id": "E-EMPTY", "connectors": []}],
            ),
            _station(
                station_id="valid",
                evses=[
                    {
                        "evse_id": "E-OK",
                        "connectors": [{"connector_type": "CCS"}],
                    }
                ],
            ),
        ]
    }

    df = build_target(data)

    assert list(df["ladestation_id"]) == ["valid"]


def test_build_target_missing_optional_fields_yield_none_or_na():
    """:return: None; omitted optional fields do not raise KeyError."""
    minimal_station = {
        "id": "99",
        "operator": {"companyName": "Minimal GmbH"},
        "coordinates": {"latitude": 52.52, "longitude": 13.405},
        "evses": [{"evse_id": "E99", "connectors": [{}]}],
    }

    df = build_target({"chargingStations": [minimal_station]})

    row = df.iloc[0]
    for column in [
        "Strasse",
        "Hausnummer",
        "Adresszusatz",
        "PLZ",
        "Ort",
        "Bundesland",
        "KreisKreisfreieStadt",
        "ArtLadeeinrichtung",
        "Steckertyp",
    ]:
        assert row[column] is None
    assert pd.isna(row["Inbetriebnahmedatum"])
    assert pd.isna(row["InstallierteLadeleistungNLL"])
    assert pd.isna(row["LadeleistungInKW"])
    assert row["ladepunkt_id"] == "E99#"


# ---------------------------------------------------------------------------
# fetch_export()
# ---------------------------------------------------------------------------


def test_fetch_export_404_raises_without_retry(monkeypatch):
    """:return: None; HTTP 404 raises ExportNotReadyError on the first attempt."""
    calls = []

    def _fake_get(url, headers, timeout):
        calls.append(url)
        return _FakeResponse(404)

    monkeypatch.setattr(update_data_official.requests, "get", _fake_get)
    monkeypatch.setattr(
        update_data_official.time,
        "sleep",
        lambda _: pytest.fail("sleep must not be called on HTTP 404"),
    )

    with pytest.raises(ExportNotReadyError):
        fetch_export()

    assert len(calls) == 1


def test_fetch_export_retries_network_error_and_raises_last(monkeypatch):
    """:return: None; retries MAX_RETRIES times and re-raises the final error."""
    attempts = []
    sleeps = []

    def _fake_get(url, headers, timeout):
        attempts.append(len(attempts) + 1)
        raise requests.ConnectionError(f"boom {len(attempts)}")

    monkeypatch.setattr(update_data_official.requests, "get", _fake_get)
    monkeypatch.setattr(update_data_official.time, "sleep", sleeps.append)

    with pytest.raises(requests.ConnectionError, match=f"boom {MAX_RETRIES}"):
        fetch_export()

    assert len(attempts) == MAX_RETRIES
    assert len(sleeps) == MAX_RETRIES - 1


def test_fetch_export_retries_http_500_and_raises(monkeypatch):
    """:return: None; HTTP 500 is retried up to MAX_RETRIES before failing."""
    attempts = []

    def _fake_get(url, headers, timeout):
        attempts.append(1)
        return _FakeResponse(500)

    monkeypatch.setattr(update_data_official.requests, "get", _fake_get)
    monkeypatch.setattr(update_data_official.time, "sleep", lambda _: None)

    with pytest.raises(requests.HTTPError, match="500"):
        fetch_export()

    assert len(attempts) == MAX_RETRIES


def test_fetch_export_succeeds_on_second_attempt(monkeypatch):
    """:return: None; transient error on attempt 1 recovers on attempt 2."""
    expected = {
        "documentDate": "01.08.2026",
        "documentTime": "06:00:00",
        "chargingStations": [],
    }
    responses = [
        requests.ConnectionError("temporary glitch"),
        _FakeResponse(200, expected),
    ]
    sleeps = []

    def _fake_get(url, headers, timeout):
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(update_data_official.requests, "get", _fake_get)
    monkeypatch.setattr(update_data_official.time, "sleep", sleeps.append)

    result = fetch_export()

    assert result == expected
    assert len(sleeps) == 1
