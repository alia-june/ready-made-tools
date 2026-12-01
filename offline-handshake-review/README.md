# Offline Handshake Review — Public Source Kit (v0.8.0)

**Offline experimental candidate · source-only review · not adopted · not production-authenticated.**

This repository subdirectory contains a derivative, author-unattributed release of a five-message handshake validator and related non-authorizing adapters. It includes JSON Schemas, synthetic fixtures, peer-key pin and detached-signature experiments, ZIP-inspection guards, an advisory SQLite replay inspector, and an offline validation harness.

## Boundaries

- No live transport, network service, automatic peer enrollment, trusted key source, host approval or SafeAPI dispatch is provided.
- Signature verification against caller-supplied pins is **not** verified real-world identity or authorization.
- Local SQLite records are advisory and neither rollback-proof nor a distributed replay authority.
- Original historical archives, author/workspace lineage, and private build reports are deliberately **not distributed**. The 13 preserved fixture files remain byte-pinned in `harness/baseline_v060.json`; the original 14th protected file was an excluded archive.
- The internal Python import namespace `sister_handshake` and some protocol/contract identifiers are retained for compatibility. They are **not** claims about a named author, deployment, or adopting authority.

## Locally verify (Python 3.10+)

```sh
python -m pip install 'jsonschema>=4.18,<5' 'cryptography>=41,<47' setuptools wheel
python harness/hardening_harness.py --report reports/public-hardening-result.json
```

The harness runs project test code on your machine and writes local build/test outputs. Review that code before executing it; it does not execute input handshake payloads. No network downloads occur during the harness itself.

## Package layout

- `src/sister_handshake/`: validation and evidence adapters, no runtime permission grant
- `schemas/`, `reference/component_contracts/`: machine-readable candidate data
- `tests/`, `fixtures/`: repeatable offline tests and synthetic payloads
- `harness/`: deterministic test and wheel checking tools
- `docs/`: protocol rationale, constraints, and test/receipt boundaries

**Provenance note:** this is a sanitized derivative. Removing attribution does not imply original authorship is unknown, public-domain licensing, or independent certification. No license grant is asserted by this document; reuse is governed by the repository's applicable terms and rights.
## Public distribution

- [Download the sanitized source archive](releases/offline-handshake-review-v0.8.0-public.tar.xz) (tar.xz; source, tests, fixtures and harness)
- [Verification report](PUBLIC_VERIFICATION.md)
- SHA-256 of the downloadable archive: `3bfa7039e2d942801372a548b8fb7ea4a5da0f51b6c7b44d0985457a8f75ad25`
- The archive was SHA-256 checked locally and the published Git blob was verified against its Git object ID.

The public archive is an anonymized derivative, not an anonymous GitHub account. Commit ownership remains visible.
