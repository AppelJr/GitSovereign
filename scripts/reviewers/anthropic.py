#!/usr/bin/env python3
"""Anthropic review lane. Read-only findings to stdout."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from anthropic import Anthropic

from common import (
    SYSTEM_PROMPT,
    fail,
    load_diff,
    make_prompt,
    print_result,
    require_env,
)


def main() -> None:
    try:
        key = require_env("ANTHROPIC_API_KEY")
        model = os.getenv("ANTHROPIC_REVIEW_MODEL", "claude-sonnet-4-5")
        diff = load_diff()
        client = Anthropic(api_key=key, timeout=120, max_retries=1)
        response = client.messages.create(
            model=model,
            max_tokens=3000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": make_prompt(diff)}],
        )
        text = "\n".join(
            block.text
            for block in response.content
            if getattr(block, "type", None) == "text"
        )
        print_result("ANTHROPIC", text)
    except Exception as exc:
        fail("ANTHROPIC", exc)


if __name__ == "__main__":
    main()
