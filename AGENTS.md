# AGENTS.md

Poelis Python SDK: the library published as `poelis-sdk` on PyPI, plus a MATLAB toolbox in `src/poelis_matlab/`. This repository is public.

## Rules

1. If the goal is still unclear after a look at the code and the guides, build on an assumption and put it at the top of the pull request. When the answer decides what gets built, or touches data or permissions, ask one question with your recommendation and wait.
2. Make the smallest change that does the job, in the client module that already owns the behavior.
3. Search before you write. Reuse the helper, model or query that exists.
4. Add no file, setting or dependency that the task does not need. A new runtime dependency reaches every user of the package.
5. Match the surrounding code. Add no fallback, try block, cast or check that the file does not already use.
6. The public API is a contract. Do not rename or remove a public name, argument or model field unless the task says so.
7. Types say which values are allowed. Comment only what someone changing the code would break without noticing. Public docstrings are user docs.
8. A behavior change comes with a test that fails without it. Never weaken, skip or delete a test to get a green run.
9. When a person corrects you, look for the same mistake elsewhere. If it can happen again and a lint rule or a test catches it without false alarms, add that check. Otherwise add nothing.
10. Every GraphQL document is named `query Sdk...` or `mutation Sdk...` and stays valid against the backend schema.
11. Change `version` in `pyproject.toml` only for a release. A merge to `main` with a new version publishes to PyPI.
12. No secrets, keys, customer data or internal hostnames in code, tests, commits, tickets or pull requests.
13. Never comment, reply or review on GitHub with a person's login, which is what `gh` uses here.
14. Say what you did not do or could not verify.
15. When you confirm a real problem during a task (app bug, failing test or CI run, broken script, stale doc), not a guess or a matter of style, look for a fix on `main`, an open pull request or a Linear ticket. If there is none, deal with it after your task: a small, safe fix in its own pull request, otherwise one Linear ticket (Bug template, Triage, assigned to the person you work for, in the project whose description fits best, or in none if unsure), with a screenshot of the wrong result if the app shows it, or a short recording if it takes steps, timing or movement to see it. Name that ticket on its own line in the description of the pull request you are working on, `Found on the way: ENG-…`, only its id, and never in a title, branch or commit, which would move it. Without Linear access, say it in your pull request. This repository is public, so a security problem always gets a ticket (priority Urgent if it can be exploited) and until the fix is released it is described only there or, without Linear access, to that person.

## Checks

CI requires `uv run ruff check .` and `uv run pytest` on Python 3.11 to 3.13.

- Locally run `uv run ruff check .` and `uv run pytest -q -m "not integration"`.
- Tests marked `integration` call a live API and skip without `POELIS_API_KEY`.
- The schema test in `tests/test_graphql_contracts.py` validates every query and mutation against `schema.graphql` of `poelis-be-py`. Run it after changing a query or mutation, with `poelis-be-py` checked out next to this repository. Without that checkout it skips, as in this repository's CI.

## Pull requests

- Open a pull request as a draft. Mark it ready for review only when its review has run, every finding is handled and all checks but `Owner OK` are green. That one can wait for a person, who is asked only once it is ready.
- The description fills in `.github/pull_request_template.md`. The title is a conventional commit, because it becomes the squash commit. A breaking change to the public API has `!` before the colon.
- Check each review finding against the current code. If it is correct, fix it. If it is not, put the reason in the pull request description and resolve the thread.
