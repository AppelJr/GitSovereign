#!/usr/bin/env python3
"""Fail closed when a provider secret is missing. Exit 78 = BLOCKED."""
from __future__ import annotations

import os
import sys

name = sys.argv[1] if len(sys.argv) > 1 else ""
if not name or not name.replace("_", "").isalnum():
    raise SystemExit("Invalid secret name")

if os.environ.get(name, "").strip():
    print(f"SECRET_CHECK=PASS ({name})")
    raise SystemExit(0)

message = (
    f"BLOCKED: {name} is unavailable. "
    "No provider request was made. "
    "This is not a successful review."
)
print(message)

summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as output:
        output.write(f"\n## BLOCKED — {name}\n\n{message}\n")

# Non-zero so the job cannot appear green.
raise SystemExit(78)
