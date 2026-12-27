"""KPI-Kacheln im Überblick-Tab (2 Reihen à 4 Kacheln)."""

import pandas as pd
import streamlit as st

from config import HPC_THRESHOLD_KW
from sections.timeseries import render_zubau_charts

_METRIC_LABEL_STYLE = """
    <style>
    [data-testid="stMetricLabel"] p { font-size: 1.2rem !important; }
    </style>
"""


def _de(value: int) -> str:
    """Formatiert eine Ganzzahl mit Punkt als Tausendertrennzeichen."""
    return f"{value:,}".replace(",", ".")


def _de_dec(value: float, decimals: int = 1) -> str:
    """Format a float with dot as thousands and comma as decimal separator.

    :param value: Numeric value to format.
    :param decimals: Number of digits after the decimal comma.
    :return: Formatted string in German number notation.
    """
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def render_kpis(df_filtered: pd.DataFrame):
    """Zeichnet die acht KPI-Kacheln aus den gefilterten Daten."""
    df_stationen = df_filtered.drop_duplicates(subset="ladestation_id")
    n_stationen = df_stationen["ladestation_id"].nunique()
    n_ladepunkte = len(df_filtered)

    st.markdown(_METRIC_LABEL_STYLE, unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ladestationen", _de(n_stationen))
    col2.metric("Ladepunkte", _de(n_ladepunkte))
    col3.metric(
        "HPC-Ladepunkte",
        _de(len(df_filtered[df_filtered["LadeleistungInKW"] >= HPC_THRESHOLD_KW])),
    )
    gesamtleistung_gw = df_stationen["InstallierteLadeleistungNLL"].sum() / 1_000_000
    col4.metric("Gesamtleistung", f"{_de_dec(gesamtleistung_gw, 2)} GW")

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Betreiber", _de(df_filtered["BetreiberBereinigt"].nunique()))

    avg_power = df_filtered["LadeleistungInKW"].mean()
    col6.metric(
        "Ø Leistung je Ladepunkt",
        f"{_de_dec(avg_power)} kW" if pd.notna(avg_power) else "–",
    )
    col7.metric(
        "Ø Ladepunkte je Station",
        _de_dec(n_ladepunkte / n_stationen) if n_stationen > 0 else "–",
    )
    col8.metric("Orte mit Ladeinfrastruktur", _de(df_filtered["Ort"].nunique()))

    st.header("Jährlicher Zubau")
    render_zubau_charts(df_filtered)
