# AGENTS.md

Python library. `uv run pytest -q -m "not integration"`. `uv run ruff check .`

`uv run python scripts/lint_baseline.py` also runs in CI. It fails when a file in `src/` gains a broad `except Exception`, a swallowed exception, a `try` that only re-raises, or `Any` in a signature. `ruff-baseline.json` holds the count of old findings per file. Fix the new finding instead of raising the count. After removing old ones, run the script with `--prune`.

Pull requests: the description fills in `.github/pull_request_template.md`. The title is a conventional commit, because it becomes the squash commit.
