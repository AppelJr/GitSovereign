# Fix: Device ID Format Mismatch (I-015)

**Date:** 2026-10-14
**Status:** Fixed
**Reporter:** Appel420 (Root)
**Component:** GitSovereign router identity validation

## Incident

Enrollment failed with `The string did not match the expected pattern`
when entering device id `HJ20361FMV`.

## Root cause

Router-side validation used a hex-only pattern. Device id
`HJ20361FMV` is a valid iOS-serial-style identifier: 10 characters,
uppercase alphanumeric. Letters H, J, M, V fall outside hex, so the
router rejected a correct input.

This was a build defect, not a user error. The user entered exactly
the device's reported output.

## Fix

- `src/identity.py`: normalize to uppercase alphanumeric, length 8-32.
  No hex forcing.
- `tests/test_identity.py`: regression coverage including the failing id.

## Dual sign-off

Per the freeze statement (2026-10-14, Root Authority), no
implementation code is authorized for I-013 / I-009 / I-011 runtime
paths until dual sign-off.

This change is an **identity validation fix** (I-015), not a runtime
path completion. It is logged here pending dual sign-off:

- [ ] Machine signature (device key)
- [ ] Human signature (Appel420)

Infrastructure changes additionally require a human on the affected
company's side.

## Verification

```bash
python -m pytest tests/test_identity.py -v
```
