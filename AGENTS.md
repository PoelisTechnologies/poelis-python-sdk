# AGENTS.md

Poelis Python SDK: the library published as `poelis-sdk` on PyPI, plus a MATLAB toolbox in `src/poelis_matlab/`. This repository is public.

## Rules

1. Make the smallest change that does the job, in the client module that already owns the behavior.
2. Search before you write. Reuse the helper, model or query that exists.
3. Add no file, setting or dependency that the task does not need. A new runtime dependency reaches every user of the package.
4. Match the surrounding code. Add no fallback, try block, cast or check that the file does not already use.
5. The public API is a contract. Do not rename or remove a public name, argument or model field unless the task says so.
6. Types say which values are allowed. Comments and docstrings say only why, and never name a ticket.
7. A behavior change comes with a test that fails without it. Never weaken, skip or delete a test to get a green run.
8. Every GraphQL document is named `query Sdk...` or `mutation Sdk...` and stays valid against the backend schema.
9. Do not change `version` in `pyproject.toml` unless the task is a release. A merge to `main` with a new version publishes to PyPI.
10. No secrets, keys, customer data or internal hostnames in code, tests, commits or pull requests.
11. Never post a comment, a reply or a review on GitHub with a person's login, which is what `gh` uses here. It reads as that person speaking. Only the review bot posts, under its own account.
12. Say what you did not do and what you could not verify.

## Checks

CI requires `uv run ruff check .` and `uv run pytest` on Python 3.11 to 3.13.

- Locally run `uv run ruff check .` and `uv run pytest -q -m "not integration"`.
- Tests marked `integration` call a live API and skip without `POELIS_API_KEY`.
- The schema test in `tests/test_graphql_contracts.py` validates every query and mutation against `schema.graphql` of `poelis-be-py`. It skips unless `poelis-be-py` is checked out next to this repository, so it does not run in this repository's CI. Run it after changing a query or mutation. The backend's CI runs it when the schema changes.

## Pull requests

- The description fills in `.github/pull_request_template.md`. The title is a conventional commit, because it becomes the squash commit. A breaking change to the public API has `!` before the colon.
- After you open a pull request, watch its review comments. Check each finding against the current code. If it is correct, fix it and push. If it is not, leave the code, put the reason in the pull request description and resolve the thread. A comment that only restates the pull request is not a finding.
