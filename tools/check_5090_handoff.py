"""Verify the reviewed 5090 source handoff using local Git only, not the live show."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess


# Newest first. The handoff instructions themselves ship *after* PR #52.
SERIES = {
    52: "57169c609aa5b377e635ec54bc775c93886450f4",
    51: "0f15b3014031200fb18debe942eb0a08c4ad7937",
    50: "0b557f66b58f479def602a280dc1de84eeb0159c",
    49: "57edf27bc47bc4198645f7da5c4b58d02638adc0",
    48: "80dc053b2cbbb017f5e501d98f714a95a0a78118",
    47: "a06728ed86a5efbd88b93f7c824ea0a0a5a7c404",
    46: "d8d04ba2b6773905f7f992c8db20371c36ff6a4d",
}
BASE = SERIES[52]
BASE_TREE = "dba0bb77239386558fabb3589942a1ba120e5637"
HANDOFF_FILES = {
    "README.md", "docs/5090_MIGRATION.md", "docs/SHOW_READINESS.md",
    "docs/DEPENDENCY_MAINTENANCE.md", "scripts/Test-FlexShowRelease.ps1",
    "tools/check_5090_handoff.py", "tests/test_5090_handoff.py",
}


def git(*args: str) -> str:
    # Keep filenames, paths and Git diagnostics out of the operator report.
    return subprocess.run(
        ["git", "--no-lazy-fetch", "--no-replace-objects", "--no-optional-locks",
         "-c", "core.fsmonitor=false", *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=45,
    ).stdout.decode("utf-8", errors="replace").rstrip("\n")


def check(expected: str) -> str:
    if Path(git("rev-parse", "--show-toplevel")).resolve() != Path.cwd().resolve():
        return "run_from_repo_root"
    if git("branch", "--show-current") != "main":
        return "stop_not_main"
    if git("status", "--porcelain=v1", "--untracked-files=normal", "--ignore-submodules=none"):
        return "stop_local_changes"
    if git("rev-parse", "--is-shallow-repository") != "false":
        return "stop_incomplete_history"
    head = git("rev-parse", "--verify", "HEAD")
    if head != expected:
        if head in SERIES.values() and head != BASE:
            return "behind_reviewed_source"
        common = git("merge-base", head, expected)
        if common == head:
            return "behind_reviewed_source"
        return "review_newer_source" if common == expected else "stop_diverged"
    if git("rev-list", "--first-parent", "-7", BASE).splitlines() != list(SERIES.values()):
        return "stop_history_mismatch"
    if git("rev-parse", BASE + "^{tree}") != BASE_TREE:
        return "stop_tree_mismatch"
    if head != BASE:
        if git("merge-base", BASE, head) != BASE:
            return "stop_not_based_on_pr52"
        paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", BASE, head, "--")
        if set(paths.split("\0")) - {""} - HANDOFF_FILES:
            return "review_changes_outside_handoff"
    return "verified_source_only"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-commit", default=BASE,
                        help="full reviewed merge SHA from GitHub; defaults to PR #52")
    expected = parser.parse_args(argv).expected_commit.lower()
    if not re.fullmatch("[0-9a-f]{40}", expected):
        parser.error("provide the full 40-character reviewed commit ID")
    try:
        status = check(expected)
    except (OSError, subprocess.SubprocessError):
        status = "stop_git_unavailable_or_missing_history"
    print(json.dumps(dict(status=status, expected_commit=expected, baseline=BASE,
                          reviewed_prs=sorted(SERIES), hardware_checked=False,
                          live_checked=False, workers_checked=False, changes_applied=False),
                     indent=2))
    return 0 if status == "verified_source_only" else 2


if __name__ == "__main__":
    raise SystemExit(main())
