#!/usr/bin/env python3
"""xAI / Grok review lane via OpenAI-compatible API at api.x.ai."""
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
        key = require_env("XAI_API_KEY")
        model = os.getenv("XAI_REVIEW_MODEL", "grok-4.6")
        diff = load_diff()
        client = OpenAI(
            api_key=key,
            base_url="https://api.x.ai/v1",
            timeout=120,
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": make_prompt(diff)},
            ],
            max_tokens=3000,
        )
        text = response.choices[0].message.content or ""
        print_result("XAI_GROK", text)
    except Exception as exc:
        fail("XAI_GROK", exc)


if __name__ == "__main__":
    main()
