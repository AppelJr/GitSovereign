#!/usr/bin/env python3
"""Duck review lane via owner-configured OpenAI-compatible endpoint.

Duck.ai has no official public REST API. This lane does not invent one.
It calls DUCK_API_BASE_URL (required) — typically a sovereign Duck bridge
or local OpenAI-compatible relay pointed at Duck.
"""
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
        base_url = require_env("DUCK_API_BASE_URL").rstrip("/")
        # Key may be empty for open local relays; still pass a non-empty
        # string so the SDK accepts the client.
        api_key = os.environ.get("DUCK_API_KEY", "").strip() or "duck-local"
        model = os.getenv("DUCK_REVIEW_MODEL", "gpt-4o-mini")
        diff = load_diff()
        client = OpenAI(
            api_key=api_key,
            base_url=base_url if base_url.endswith("/v1") else f"{base_url}/v1",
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
        print_result("DUCK", text)
    except Exception as exc:
        fail("DUCK", exc)


if __name__ == "__main__":
    main()
