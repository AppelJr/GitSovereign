# GitSovereign Secure Coding Standard v1.0-DRAFT

**Status:** Proposed engineering standard; adoption and training are not evidenced.
**Scope:** Python, JavaScript/Node.js, shell, YAML, JSON, and future native components in this repository.

## Mandatory practices
- Validate all external input at trust boundaries; reject unknown fields where schemas are closed.
- Use allowlists for repository, branch, path, operation, and capability scope.
- Resolve filesystem paths and enforce repository-root confinement; reject traversal and symlink escapes.
- Use parameterized database operations; enforce transactions and idempotency for state changes.
- Avoid shell interpolation of untrusted values; use argument arrays and strict error handling.
- Never log tokens, passwords, private keys, prompt content, or unnecessary personal data.
- Use cryptographically secure randomness only for security-sensitive values; never use simulation PRNGs for keys, nonces, or authorization tokens.
- Pin dependencies and verify lockfile/source integrity.
- Handle errors explicitly; scanner, verifier, and policy errors must not become success.
- Use constant-time comparison for secret-derived MAC/signature material where required.
- Keep identity, authorization, provenance, and policy decisions in separate typed fields and verification steps.
- Add negative tests for denial paths, malformed input, replay, expiry, path escape, tampering, and unavailable dependencies.
- Preserve append-only evidence; never rewrite or silently delete audit records.
- Require review for security-sensitive changes and keep reviewer identity separate from author identity.

## Review checklist
Reviewers inspect trust boundaries, authorization checks, path handling, secret exposure, dependency changes, failure behavior, evidence semantics, and regression coverage. A checklist completion is not proof of reviewer independence; retain the actual review record.

## Adoption
This standard is a draft. Do not mark training, organizational adoption, or independent review PASS until recorded.
