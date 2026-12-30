# Private generation-waste retention

**Status:** Implemented as a local library component; integration into a generation
pipeline is not claimed.

## Boundary and data flow

`backend/privacy/private_septic_tank.py` provides one SQLite-backed tank for one
owner/provider lane. The caller supplies a stable boundary identifier and a
high-entropy secret. Generation content is encrypted with AES-256-GCM before
persistence. A scrypt-derived credential verifier is stored separately from the
derived encryption key. The boundary identifier, creation timestamp, and
category are authenticated as AES-GCM associated data.

The private read API requires the boundary secret again. The metrics API returns
only aggregate integer counters and a density value in parts per million. It
does not return content, category labels, record identifiers, or boundary
identifiers.

## Operational requirements

- Provision a directory owned by the service OS identity with mode `0700`.
- Keep the database on a filesystem controlled by that identity; database mode
  is constrained to `0600`.
- Generate and protect a high-entropy boundary secret outside the database.
- Use a separate database and secret for every owner/provider boundary.
- Install the Python dependency `cryptography`.
- Run the Python CI suite before treating this component as verified.

## Security boundary and limitations

This is local containment, not hardware-backed isolation. The host OS,
filesystem, process identity, backups, swap, crash dumps, and deployment
boundary remain in scope. A privileged host administrator or process compromise
can bypass application-level controls.

The API exposes no network client, content export, cross-boundary query,
deletion, or provider-routing operation. The database is not tamper-proof:
SQLite files can be modified by a sufficiently privileged actor, and the
sequence check detects only a count mismatch, not arbitrary content replacement
or rollback. This component does not produce a signed SCAR receipt, Merkle
proof, remote anchor, or hardware attestation.

The one-megabyte content limit and signed 64-bit token-counter limits are
enforced at ingestion. Aggregate metrics are numeric-only by API contract; they
are not an anonymization guarantee against inference from small populations.
