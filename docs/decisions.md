# Decisions

One-line settled decisions from autonomous relay sessions.

- #24: Keep `n_stationen > 0` and `pd.notna(avg_power)` guards in `render_kpis` (with `–` fallback) because `data_loading.py` keeps rows with `ladestation_id = NaN`.
- #24: Format `_de_dec` with German thousands dot and decimal comma and reuse it for `Gesamtleistung`.
- #18: Keep `pythonpath = ["01_app", ".", "scripts"]` and `testpaths = ["tests", "etl/afir/tests"]` so `01_app`, `scripts/` shims (aliasing `etl.*`), and `etl.*` imports all resolve offline.
- #18: Keep `"."` in `pythonpath` and `"etl/afir/tests"` in `testpaths` alongside `"01_app"` and `"scripts"` so both `etl.*` packages and `scripts/` shims remain importable.
- #27: Track pre-existing `build_target()` zero-connector `KeyError: 'Inbetriebnahmedatum'` as follow-up issue #167 instead of modifying production code inside the test PR.
- #22: Assert `_leistungskategorie` against literal kW values and imported `config` category constants (`KAT_HPC`, `KAT_SCHNELL`, `KAT_NORMAL`) to catch threshold-constant regressions without coupling to label strings.
- #21: Test `01_app/filters.py::_apply_selection` (exact multiselect with `.str.strip()`) instead of the stale `_apply_search` referenced in the issue/plan, leaving `01_app/filters.py` untouched.
- #23: Stub `data_loading._read_r2_parquet` for offline `AppTest.from_file` smoke tests (using the real checked-in `VG250_KRS.shp`) and guard the live R2 smoke test with `skipif` on `R2_*` env vars, since parquets moved from local `02_data/` to R2.
