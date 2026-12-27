# Decisions

One-line settled decisions from autonomous relay sessions.

- #24: Keep `n_stationen > 0` and `pd.notna(avg_power)` guards in `render_kpis` (with `–` fallback) because `data_loading.py` keeps rows with `ladestation_id = NaN`.
- #24: Format `_de_dec` with German thousands dot and decimal comma and reuse it for `Gesamtleistung`.
