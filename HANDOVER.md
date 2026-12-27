---
next_role: REVIEWER
current_issue: 27
current_pr: 166
integration_branch: agents/kpis-and-tests
issues: [24, 18, 27, 22, 20, 21, 23]
---

# HANDOVER

Living handover document for the autonomous multi-CLI relay (configurable CLI cascade per role).
Updated after every completed Worker and Reviewer session. Keep it short: settled decisions go to `docs/decisions.md`.

## Done

- Issue **#24** — PR #164 merged (`737460e`) and closed: second KPI row (8 tiles) in `01_app/sections/kpis.py` and `tests/test_kpis.py`.
- Issue **#18** — PR #165 merged (`bebddb7`) and closed: `pythonpath` updated with `"scripts"`, `tests/__init__.py` and `tests/test_setup_sanity.py` added.

## In progress

- Issue **#27** — PR #166 open (`issue-27-update-data-official-tests`): 16 offline unit tests for `etl/bnetza/update_data_official.py` in `tests/test_update_data_official.py`.

## Next step

- Review and merge PR #166 for issue **#27** as `REVIEWER`, then close issue #27 manually.

## Open questions / decisions taken

- No `.env` / R2 credentials are present in the worktree; Streamlit UI verification uses `AppTest.from_function` on synthetic DataFrames instead of live R2 data.
- `gh issue view <n>` without `--json` fails on this `gh` version due to deprecated `projectCards`; use `gh issue view <n> --json ...`.
- `build_target()` calls `pd.DataFrame(rows)` without explicit columns, so a payload with zero connectors overall raises `KeyError: 'Inbetriebnahmedatum'`; left untouched (out of scope for #27).

## Known pitfalls

- Never force-push `agents/kpis-and-tests`.
- Issue PRs target `agents/kpis-and-tests`, not the default branch; the reviewer closes issues manually after merging.
