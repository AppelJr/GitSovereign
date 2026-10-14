#!/usr/bin/env python3
"""GitSovereign identity normalization.

The enrollment failure was a router-side format mismatch, not a user error.
Device id HJ20361FMV is a valid iOS-serial-style identifier (10 chars,
uppercase alphanumeric). The router was validating against a hex-only
pattern, which rejected letters H, J, M, V.

Fix: accept the device's actual output format. Normalize to uppercase
alphanumeric, length 8-32. Do not force hex.
"""
from __future__ import annotations

import re

DEVICE_ID_RE = re.compile(r"^[A-Z0-9]{8,32}$")


def normalize_device_id(raw: str) -> str:
    """Normalize a device id. Raises ValueError on invalid input."""
    s = raw.strip().upper()
    if not DEVICE_ID_RE.fullmatch(s):
        raise ValueError("device id must be 8-32 uppercase alphanumeric chars")
    return s


def normalize_login_id(raw: str) -> str:
    """Normalize a login id. Raises ValueError on invalid input."""
    s = raw.strip()
    if not s:
        raise ValueError("login id must be non-empty")
    return s
