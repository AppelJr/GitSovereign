# GitSovereign Developer Endpoint Security Baseline v1.0-DRAFT

**Status:** Baseline proposal; no developer endpoint is certified by this document.
**Scope:** Workstations and mobile development environments with repository or signing-key access.

## Minimum baseline
- Supported, security-patched operating system; automatic security updates enabled.
- Full-device encryption and strong device unlock; short automatic lock interval.
- MFA for Git hosting and identity provider; phishing-resistant MFA preferred.
- Per-user, least-privilege accounts; no shared administrator credentials.
- Hardware-backed or OS-protected key storage where available; private keys never committed or copied into CI logs.
- Git credentials scoped to minimum repositories and permissions; short-lived tokens preferred.
- Host firewall enabled; remote administration disabled unless explicitly required and authenticated.
- Endpoint protection and malware controls enabled where supported.
- Developer tools and package managers maintained; dependency installation restricted to approved sources.
- Backups encrypted and restore-tested; security logs retained without secret payloads.
- Lost-device, key-compromise, and credential-revocation procedures documented and exercised.

## Verification record required per endpoint
Record device identifier (non-public pseudonym), OS/build, encryption state, update state, MFA status, endpoint-protection state, firewall state, key-storage method, last assessment time, assessor, exceptions, and remediation. Do not collect personal files or unrelated user telemetry.

## Limitation
This document does not attest to the state of any actual iPhone, workstation, runner, or developer endpoint. Endpoint compliance remains BLOCKED/UNPROVEN until the device-level evidence is independently checked.
