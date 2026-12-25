"""Fail when a file in src/ has more findings of a baselined Ruff rule than ruff-baseline.json allows.

The baseline holds the findings that existed when a rule was switched on, as a count per file and rule.
Run with --prune after removing findings: it lowers the counts and never raises them.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "ruff-baseline.json"
# Broad and swallowed exceptions, a try that only re-raises, and Any in a signature.
RULES = "BLE001,S110,S112,TRY203,ANN401"


def main() -> int:
    ruff = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "src",
            "--select",
            RULES,
            "--output-format",
            "json",
            "--exit-zero",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    found: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for finding in json.loads(ruff.stdout):
        path = Path(finding["filename"]).relative_to(ROOT).as_posix()
        row = finding["location"]["row"]
        found[path][finding["code"]].append(
            f"{path}:{row}: {finding['code']} {finding['message']}"
        )

    allowed: dict[str, dict[str, int]] = json.loads(
        BASELINE.read_text(encoding="utf-8")
    )

    if "--prune" in sys.argv:
        pruned = {
            path: counts
            for path, rules in sorted(allowed.items())
            if (
                counts := {
                    code: min(count, len(found[path][code]))
                    for code, count in sorted(rules.items())
                    if found[path][code]
                }
            )
        }
        BASELINE.write_text(json.dumps(pruned, indent=2) + "\n", encoding="utf-8")
        return 0

    failed = False
    for path, rules in sorted(found.items()):
        for code, lines in sorted(rules.items()):
            limit = allowed.get(path, {}).get(code, 0)
            if len(lines) > limit:
                failed = True
                print(
                    f"{path}: {len(lines)} {code}, the baseline allows {limit}. One of these is new:"
                )
                print("\n".join(f"  {line}" for line in lines))
    if failed:
        print(
            "\nFix the new finding. Where it is needed, put `# noqa: <code>` and the reason on that line."
            "\nDo not raise a count in ruff-baseline.json. A renamed file keeps its counts under the new path."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
