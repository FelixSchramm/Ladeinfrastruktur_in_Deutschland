---
next_role: REVIEWER
current_issue: 20
current_pr: 169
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

## In progress

- Issue **#20** — PR #169 open on `issue-20-update-kba-data-tests` (`d516167`): offline unit tests for `scripts/update_kba_data.py::transform` in `tests/test_update_kba_data.py` (7 functions / 14 cases, `black` + `ruff` clean).

## Next step

- Review and merge PR #169 for issue **#20** as `REVIEWER`, then close #20 and move to issue **#21**.

## Open questions / decisions taken

- No `.env` / R2 credentials are present in the worktree; Streamlit UI verification uses `AppTest.from_function` on synthetic DataFrames instead of live R2 data.
- `gh issue view <n>` without `--json` fails on this `gh` version due to deprecated `projectCards`; use `gh issue view <n> --json ...`.

## Known pitfalls

- Never force-push `agents/kpis-and-tests`.
- Issue PRs target `agents/kpis-and-tests`, not the default branch; the reviewer closes issues manually after merging.
