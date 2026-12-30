# GitSovereign Third-Party Acquisition and Component Intake v1.0-DRAFT

**Status:** Draft process; no blanket component approval.
**Scope:** Direct/transitive runtime and build dependencies, Git submodules, GitHub Actions, runner images, package registries, and externally supplied artifacts.

## Intake requirements
For every component, record name, ecosystem, exact version or commit, source URL, publisher identity, license, transitive dependencies, integrity digest, purpose, runtime/build classification, maintenance state, known advisories, and owner.
Reject or quarantine an item with unknown source, mutable/unpinned reference, incompatible license, unresolved critical advisory, unexplained binary payload, or unverifiable digest.

## Review gates
1. **Identity/provenance:** verify canonical upstream source and immutable version/commit.
2. **Integrity:** verify lockfile integrity, signature where available, and artifact digest.
3. **License:** identify declared license and preserve notices; legal compatibility review is separate from automated detection.
4. **Vulnerability:** query authoritative ecosystem advisories and record retrieval timestamp, affected range, and disposition.
5. **Necessity:** document why the dependency is required and whether a smaller or standard-library alternative exists.
6. **Approval:** record owner-approved use or an explicitly delegated approval. CI success is not acquisition approval.
7. **Monitoring:** re-evaluate on advisory, version, license, or source changes.

## Prohibited shortcuts
- No unpinned package installation in release workflows.
- No floating tags or unverified download URLs.
- No silent substitution of dependency sources.
- No credentials in manifests, logs, SBOMs, or evidence receipts.

## Required evidence
A component is approved only with a completed inventory row, exact source identity, integrity evidence, license disposition, vulnerability assessment, approval reference, and review timestamp. The existing inventory remains INVENTORIED_NOT_AUDITED until these checks are performed.
