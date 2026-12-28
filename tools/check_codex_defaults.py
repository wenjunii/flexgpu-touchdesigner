"""Check the optional FlexGPU project defaults without starting Codex or MCP."""

from __future__ import annotations

import argparse
from pathlib import Path


EXPECTED = {"model": "gpt-6.3-astra", "model_reasoning_effort": "xhigh"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1],
        help="FlexGPU checkout containing .codex/config.toml (default: this checkout)",
    )
    root = parser.parse_args(argv).root
    try:
        import tomllib
    except ImportError:
        print("This optional check requires Python 3.11 or newer.")
        return 2

    # Never echo local paths, file contents, or parser errors into a report.
    try:
        with (root / ".codex" / "config.toml").open("rb") as stream:
            config = tomllib.load(stream)
    except FileNotFoundError:
        print("No local .codex/config.toml. Project defaults are optional.")
        return 2
    except (OSError, ValueError):
        print("Cannot read .codex/config.toml as UTF-8 TOML.")
        return 2

    mismatches = [key for key, value in EXPECTED.items() if config.get(key) != value]
    if mismatches:
        print("Missing or different top-level settings: " + ", ".join(mismatches))
        return 1
    print("Project defaults match: GPT-6.3 Astra / Extra High. Active session not checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
