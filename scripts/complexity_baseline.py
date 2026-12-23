"""Complexity ratchet: no function may exceed a cognitive complexity of 15 unless the baseline lists it.

`complexity-baseline.json` records every Rust function above the limit with its score. The
check fails for a function that is not listed or that scores higher than its entry, so the
baseline may only shrink. Scores come from lizard's cognitive extension.

    uvx --from lizard==1.26.2 python scripts/complexity_baseline.py check
    uvx --from lizard==1.26.2 python scripts/complexity_baseline.py update   # refuses growth
    uvx --from lizard==1.26.2 python scripts/complexity_baseline.py init     # first write
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import lizard  # pyright: ignore[reportMissingImports]

LIMIT = 15
ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "complexity-baseline.json"
PATHS = ["src", "tests", "fuzz"]
EXCLUDES = ["*/target/*"]


def scores() -> dict[str, int]:
    analyzer = lizard.FileAnalyzer(lizard.get_extensions(["cognitive"]))
    found: dict[str, int] = {}
    for path in lizard.get_all_source_files(
        [str(ROOT / p) for p in PATHS], EXCLUDES, ["rust"]
    ):
        source = Path(path).read_text("utf-8", errors="replace")
        rel = Path(path).relative_to(ROOT).as_posix()
        for fn in analyzer.analyze_source_code(path, source).function_list:
            if fn.cognitive_complexity > LIMIT:
                key = f"{rel}::{fn.name}"
                found[key] = max(found.get(key, 0), fn.cognitive_complexity)
    return dict(sorted(found.items()))


def write(now: dict[str, int]) -> None:
    doc = {"limit": LIMIT, "tool": "lizard==1.26.2 (cognitive)", "functions": now}
    BASELINE.write_text(json.dumps(doc, indent=2) + "\n", "utf-8")


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) == 2 else ""
    if mode not in {"check", "update", "init"}:
        print(__doc__, file=sys.stderr)
        return 2
    now = scores()
    if mode == "init":
        write(now)
        return 0
    listed = json.loads(BASELINE.read_text("utf-8"))["functions"]
    problems = [
        f"new function above {LIMIT}: {key} scores {score}"
        if key not in listed
        else f"{key} grew from {listed[key]} to {score}"
        for key, score in now.items()
        if key not in listed or score > listed[key]
    ]
    if problems:
        print("\n".join(problems), file=sys.stderr)
        print("Simplify the function; the baseline may only shrink.", file=sys.stderr)
        return 1
    if mode == "update":
        write(now)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
