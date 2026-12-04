# Offline Handshake Review — Public Source Kit (v0.8.0)

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

**Offline experimental candidate · source-only review · not adopted · not production-authenticated.**

This repository subdirectory contains a derivative, author-unattributed release of a five-message handshake validator and related non-authorizing adapters. It includes JSON Schemas, synthetic fixtures, peer-key pin and detached-signature experiments, ZIP-inspection guards, an advisory SQLite replay inspector, and an offline validation harness.

## Publication and development status (December 1, 2026)

| Version | Availability | Scope |
| --- | --- | --- |
| **v0.8.0** | **Published on `main`** | The source archive linked in [Public distribution](#public-distribution) is the current downloadable GitHub release. |
| v0.9.0 | Locally verified candidate; **not uploaded** | Adds a strict peer-key policy snapshot, externally supplied revision and SHA-256 checkpoint, and non-authorizing transition review. |
| v0.10.0 | Locally verified candidate; **not uploaded** | Adds detached Ed25519 policy-transition witness checks and bounded revision-chain review against separately supplied checkpoints. |

The local v0.9.0 and v0.10.0 verification reports record **298** and **331** passing offline tests, respectively. These are reported local test results, not GitHub CI results or independent security certification. The v0.10.0 source archive and wheel are **not present in this GitHub directory**, so the current README cannot be used to install or verify those new adapters from GitHub alone.

[PR #9](https://github.com/alia-june/ready-made-tools/pull/9) merged a publication-gate record, **not** the v0.10.0 implementation. Publishing v0.10.0 still requires uploading its sanitized source, independently verifying the uploaded archive digest, reviewing the changed files, and only then updating the published release links and version label.

**Authority boundary for every version:** signatures, witnesses, hashes, and checkpoints establish consistency only against separately supplied inputs. They do not establish trusted identity, key custody, fresh rollback-resistant state, policy adoption, live authentication, or SafeAPI execution permission.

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
