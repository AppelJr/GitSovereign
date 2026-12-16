#!/usr/bin/env python3
"""OpenAI review lane. Read-only findings to stdout."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from openai import OpenAI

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
        key = require_env("OPENAI_API_KEY")
        model = os.getenv("OPENAI_REVIEW_MODEL", "gpt-4.1")
        diff = load_diff()
        client = OpenAI(api_key=key, timeout=120, max_retries=1)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": make_prompt(diff)},
            ],
            max_tokens=3000,
        )
        text = response.choices[0].message.content or ""
        print_result("OPENAI", text)
    except Exception as exc:
        fail("OPENAI", exc)


if __name__ == "__main__":
    main()
