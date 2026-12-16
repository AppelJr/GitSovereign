#!/usr/bin/env python3
"""Build PR base..head diff with size ceiling. No PR code execution."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

MAX_DIFF_BYTES = 120_000


def run_git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def main() -> None:
    base = os.environ["PR_BASE_SHA"]
    head = os.environ["PR_HEAD_REF"]
    output = Path(os.environ["PR_DIFF_PATH"])

    if not re.fullmatch(r"[0-9a-fA-F]{40,64}", base):
        raise ValueError("Invalid base commit identifier")
    if not re.fullmatch(r"refs/remotes/pull/[0-9]+/head", head):
        raise ValueError("Invalid PR head reference")

    run_git("cat-file", "-e", f"{base}^{{commit}}")
    run_git("cat-file", "-e", f"{head}^{{commit}}")

    result = run_git(
        "diff",
        "--no-ext-diff",
        "--no-renames",
        "--unified=3",
        base,
        head,
    )
    diff = result.stdout
    if not diff:
        raise ValueError("No textual diff available for review")
    if len(diff) > MAX_DIFF_BYTES:
        raise ValueError(
            f"Diff is {len(diff)} bytes; maximum is {MAX_DIFF_BYTES}"
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(diff)
    print("DIFF_STATUS=PASS")
    print(f"DIFF_BYTES={len(diff)}")
    print("DIFF_LIMIT_BYTES=120000")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(
            f"DIFF_PREPARATION_FAILED: {type(exc).__name__}",
            file=sys.stderr,
        )
        raise SystemExit(2)
