---
next_role: REVIEWER
current_issue: 24
current_pr: 164
integration_branch: agents/kpis-and-tests
issues: [24, 18, 27, 22, 20, 21, 23]
---

# HANDOVER

Living handover document for the autonomous multi-CLI relay (configurable CLI cascade per role).
Updated after every completed Worker and Reviewer session. Keep it short: settled decisions go to `docs/decisions.md`.

## Done

- (nothing yet — relay initialized)

## In progress

- Issue **#24** — PR #164 (`issue-24-kpis-zweite-reihe` -> `agents/kpis-and-tests`): second KPI row (8 tiles) and `tests/test_kpis.py`.

## Next step

- Review and merge PR **#164** for issue **#24** as `REVIEWER`, then close #24 manually.

## Open questions / decisions taken

- No `.env` / R2 credentials are present in the worktree, so verification ran via Streamlit `AppTest.from_function` on synthetic DataFrames instead of `AppTest.from_file('01_app/app.py')` against live R2 data.
- `gh issue view 24` without `--json` fails on this `gh` version due to deprecated `projectCards`; use `gh issue view <n> --json ...`.

## Known pitfalls

- Never force-push `agents/kpis-and-tests`.
- Issue PRs target `agents/kpis-and-tests`, not the default branch; the reviewer closes issues manually after merging.
