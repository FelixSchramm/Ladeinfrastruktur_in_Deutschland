"""Unit tests for pure DataFrame filter helpers in 01_app/filters.py."""

import pandas as pd
import pytest

from config import KAT_HPC, KAT_NORMAL, KAT_SCHNELL
from filters import (
    Filters,
    _apply_selection,
    apply_filters,
    apply_filters_for_map,
)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Build a compact DataFrame covering all columns read by the filters.

    :return: five-row DataFrame including a ``None`` operator for null safety
    """
    return pd.DataFrame(
        [
            ("Bayern", 2018, KAT_HPC, "München", "EnBW"),
            ("Bayern", 2022, KAT_NORMAL, "Nürnberg", "Tesla"),
            ("Hessen", 2020, KAT_SCHNELL, "Frankfurt am Main", "EnBW"),
            ("Hessen", 2024, KAT_HPC, "Kassel", "Stadtwerke"),
            ("Berlin", 2024, KAT_NORMAL, "Berlin", None),
        ],
        columns=[
            "Bundesland",
            "Jahr",
            "Leistungskategorie",
            "KreisKreisfreieStadt",
            "BetreiberBereinigt",
        ],
    )


def make_filters(**overrides) -> Filters:
    """Create a ``Filters`` instance that lets all ``sample_df`` rows pass.

    :param overrides: field values overriding the pass-all defaults
    :return: configured ``Filters`` dataclass instance
    """
    defaults = {
        "jahre": (2018, 2024),
        "bundeslaender": ["Bayern", "Hessen", "Berlin"],
        "leistungstypen": [KAT_HPC, KAT_SCHNELL, KAT_NORMAL],
        "kreise": [],
        "betreiber": [],
    }
    defaults.update(overrides)
    return Filters(**defaults)


def test_apply_filters_default_passes_all(sample_df):
    """Verify pass-all defaults return every row unchanged.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters())
    assert len(result) == len(sample_df)


def test_apply_filters_year_lower_bound_inclusive(sample_df):
    """Verify the lower year boundary excludes older rows and keeps exact hits.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters(jahre=(2020, 2024)))
    assert sorted(result["Jahr"].tolist()) == [2020, 2022, 2024, 2024]


def test_apply_filters_year_upper_bound_inclusive(sample_df):
    """Verify the upper year boundary excludes newer rows and keeps exact hits.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters(jahre=(2018, 2022)))
    assert sorted(result["Jahr"].tolist()) == [2018, 2020, 2022]


def test_apply_filters_bundesland(sample_df):
    """Verify filtering by a single federal state.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters(bundeslaender=["Hessen"]))
    assert set(result["Bundesland"]) == {"Hessen"}
    assert len(result) == 2


def test_apply_filters_leistungskategorie(sample_df):
    """Verify filtering by charging power category.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters(leistungstypen=[KAT_HPC]))
    assert set(result["Leistungskategorie"]) == {KAT_HPC}
    assert sorted(result["KreisKreisfreieStadt"].tolist()) == ["Kassel", "München"]


def test_apply_filters_combines_conditions_with_and(sample_df):
    """Verify multiple active filters combine with logical AND.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(
        sample_df,
        make_filters(bundeslaender=["Bayern"], jahre=(2020, 2024)),
    )
    assert result["KreisKreisfreieStadt"].tolist() == ["Nürnberg"]
    assert result["Jahr"].tolist() == [2022]


def test_apply_filters_empty_result(sample_df):
    """Verify unmatched filters return an empty DataFrame without crashing.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters(sample_df, make_filters(bundeslaender=["Saarland"]))
    assert isinstance(result, pd.DataFrame)
    assert result.empty


def test_apply_filters_for_map_ignores_bundesland(sample_df):
    """Verify the map invariant: ``bundeslaender`` is ignored for Germany-wide maps.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = apply_filters_for_map(sample_df, make_filters(bundeslaender=["Bayern"]))
    assert len(result) == len(sample_df)
    assert set(result["Bundesland"]) == {"Bayern", "Hessen", "Berlin"}


def test_apply_filters_for_map_applies_year_category_and_selection(sample_df):
    """Verify year, power category, and selection filters still apply on the map.

    :param sample_df: fixture DataFrame
    :return: None
    """
    # Check each condition independently so dropping any single filter fails.
    by_year = apply_filters_for_map(
        sample_df, make_filters(bundeslaender=["Bayern"], jahre=(2020, 2022))
    )
    assert sorted(by_year["Jahr"].tolist()) == [2020, 2022]

    by_category = apply_filters_for_map(
        sample_df, make_filters(bundeslaender=["Bayern"], leistungstypen=[KAT_HPC])
    )
    assert sorted(by_category["KreisKreisfreieStadt"].tolist()) == ["Kassel", "München"]

    by_selection = apply_filters_for_map(
        sample_df, make_filters(bundeslaender=["Bayern"], betreiber=["EnBW"])
    )
    assert sorted(by_selection["KreisKreisfreieStadt"].tolist()) == [
        "Frankfurt am Main",
        "München",
    ]


def test_apply_selection_kreise_multiselect(sample_df):
    """Verify district selection filters to exact selected district names.

    :param sample_df: fixture DataFrame
    :return: None
    """
    single = _apply_selection(sample_df, make_filters(kreise=["München"]))
    assert single["KreisKreisfreieStadt"].tolist() == ["München"]

    multiple = _apply_selection(sample_df, make_filters(kreise=["München", "Kassel"]))
    assert sorted(multiple["KreisKreisfreieStadt"].tolist()) == ["Kassel", "München"]


def test_apply_selection_betreiber_strips_whitespace(sample_df):
    """Verify operator matching ignores surrounding whitespace in data values.

    :param sample_df: fixture DataFrame
    :return: None
    """
    df_with_padding = sample_df.copy()
    # render_sidebar trims operator options, so data values may carry padding.
    df_with_padding.loc[0, "BetreiberBereinigt"] = "  EnBW  "

    result = _apply_selection(df_with_padding, make_filters(betreiber=["EnBW"]))
    assert sorted(result["KreisKreisfreieStadt"].tolist()) == [
        "Frankfurt am Main",
        "München",
    ]


def test_apply_selection_betreiber_handles_none(sample_df):
    """Verify ``None`` operator values do not crash or spuriously match.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = _apply_selection(sample_df, make_filters(betreiber=["Unbekannt"]))
    assert isinstance(result, pd.DataFrame)
    assert result.empty


def test_apply_selection_empty_lists_do_not_filter(sample_df):
    """Verify empty district and operator lists leave all rows intact.

    :param sample_df: fixture DataFrame
    :return: None
    """
    result = _apply_selection(sample_df, make_filters(kreise=[], betreiber=[]))
    assert len(result) == len(sample_df)
