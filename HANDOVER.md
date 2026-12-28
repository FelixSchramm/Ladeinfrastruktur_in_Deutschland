---
next_role: DONE
current_issue: null
current_pr: null
integration_branch: agents/kpis-and-tests
issues: [24, 18, 27, 22, 20, 21, 23]
---

# HANDOVER

Living handover document for the autonomous multi-CLI relay (configurable CLI cascade per role).
Updated after every completed Worker and Reviewer session. Keep it short: settled decisions go to `docs/decisions.md`.

## Done

- Issue **#24** — PR #164 merged (`737460e`) and closed: second KPI row (8 tiles) in `01_app/sections/kpis.py` and `tests/test_kpis.py`.
- Issue **#18** — PR #165 merged (`bebddb7`) and closed: `pythonpath` updated with `"scripts"`, `tests/__init__.py` and `tests/test_setup_sanity.py` added.
- Issue **#27** — PR #166 merged (`0b2b280`) and closed: 16 offline unit tests for `etl/bnetza/update_data_official.py` in `tests/test_update_data_official.py`; follow-up #167 opened for pre-existing empty-payload `KeyError` in `build_target()`.
- Issue **#22** — PR #168 merged (`0027c15`) and closed: parametrized threshold/range tests (9 cases) and NaN documentation test for `01_app/data_loading.py::_leistungskategorie` added to `tests/test_data_loading.py`.
- Issue **#20** — PR #169 merged (`43da5ef`) and closed: offline unit tests for `scripts/update_kba_data.py::transform` in `tests/test_update_kba_data.py` (7 functions / 14 cases, `black` + `ruff` clean).
- Issue **#21** — PR #170 merged (`2e18b06`) and closed: 13 offline unit tests in `tests/test_filters.py` for `apply_filters`, `apply_filters_for_map`, and `_apply_selection` (review fix `c7301cd` strengthened independent map-filter assertions; `black` + `ruff` clean).
- Issue **#23** — PR #171 merged (`14dfdc4`) and closed: `tests/test_smoke.py` (3 offline `AppTest.from_file` tests with stubbed `_read_r2_parquet` + 1 `skipif`-guarded live R2 test; review fix `c4ee368` asserts no warnings on the happy-path smoke run; `63 passed, 1 skipped`, `ruff` + `black` clean).

## In progress

- None.

## Next step

- Queue complete (`[24, 18, 27, 22, 20, 21, 23]` all merged and closed). Ready for manual integration of `agents/kpis-and-tests`.

## Open questions / decisions taken

- No `.env` / R2 credentials are present in the worktree; Streamlit UI verification uses `AppTest.from_function` on synthetic DataFrames instead of live R2 data.
- `gh issue view <n>` without `--json` fails on this `gh` version due to deprecated `projectCards`; use `gh issue view <n> --json ...`.

## Known pitfalls

- Never force-push `agents/kpis-and-tests`.
- Issue PRs target `agents/kpis-and-tests`, not the default branch; the reviewer closes issues manually after merging.
