#!/usr/bin/env python3
"""DuckAI lane: explicit BLOCKED until API contract is owner-verified."""
from __future__ import annotations

import os
import sys

message = (
    "BLOCKED: DuckAI provider integration is disabled. "
    "No endpoint, authentication scheme, or API contract has "
    "been verified. No network request was made."
)
print(message)

summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as output:
        output.write("\n## BLOCKED — DuckAI\n\n" + message + "\n")

# A blocked lane must not be mistaken for a successful review.
raise SystemExit(78)
