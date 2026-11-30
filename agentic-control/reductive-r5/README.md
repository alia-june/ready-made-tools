# Agentic Control — Reductive R5 (tranches 80–89)

**Experimental research only. No external actions, production access control, real credentials or personal data.** This is a local simulator of a trust root, not an independently deployed trust service or a non-rollbackable hardware root. Read SECURITY.md before testing.

## Architectural change

R4 requires a caller to retain an authoritative checkpoint. R5 moves current-state ownership into one authoritative root. A stateless client reads public configuration, state and logical time, and invokes the existing pure evaluator. The root serializes registration and admission, reconstructs its own history using oracle4, rebinds the proposed observation to root time, validates the transition, signs and inserts a receipt, verifies the inserted state and commits. The only R5 mock effect is a committed root row with state EFFECT_RECORDED. A locally signed R4-compatible receipt, uncommitted proposal or caller snapshot is not R5 acceptance.

```
registrar authorization -> fixed namespace / instance registration
client request -> root view -> pure proposal -> root CAS + oracle
              -> root-owned signed ledger / historical lookup
```

Registry uniqueness applies within one intact root database only. Registering an authority requires a signed registrar statement binding root identifier and fixed public configuration, plus a matching configured witness private key. Namespaces and instance IDs must be unique, and role keys may not alias the registrar or any other registered authority key. Registration retry returns the same pin; there is no removal, rotation, reset or rebaseline route. Up to 16 registrations and 256 terminal records per authority. The inherited R4 request/receipt wire format is retained; a receipt does not contain a root-specific origin proof.

Client view is read-only; accept is a single transactional compare-and-append. A new stale proposal is rejected. Identical existing requests retrieve historical receipts even with stale proposals or expired approvals; different content under the same identity conflicts. No automatic retries. An unavailable root prevents new effects; no offline fallback. A one-second maximum proposal observation age is a candidate parameter, not a trusted-time guarantee. Root time replaces caller observation for commitment; if the proposed decision no longer matches, it is rejected.

## Trust decomposition

| Dependency | Simulator implementation | Deployment obligation |
|---|---|---|
| Identity allocation | Pinned root ID and signed registration; unique SQL constraints | Exclusive globally authoritative namespace, non-clonable or externally coordinated root |
| State freshness | Root-owned append-only interface and exact compare-and-append | Non-rollbackable durable authority history or independently retained quorum |
| Decision validity | Existing R4 oracle, evaluated at root time | Integrity of oracle, verifier, execution environment and configuration |
| Key custody | In-memory supplied private witness keys | Exclusive protected key custody; no alternate signing path |
| Transport authenticity | Direct Python object call | Authenticated endpoint and origin-bound responses |
| Time | Injected root clock and bounds | Trusted monotonic and expiry semantics under faults |

Copyability boundary: two replicas of identical root state, code, input and private keys can produce identical decisions. Local deterministic logic cannot distinguish them without a non-copyable or externally coordinated fact. The two local guarantees are therefore conditional, not proofs of global uniqueness or rollback resistance.

## Detailed how-to

The [extensive R5 guide](HOWTO.md) walks through synthetic registration, a complete client/root session, recorded denials, replay, uncertain outcomes, state custody, model exploration, and troubleshooting. The [v0.19 guide](../HOWTO.md) covers the separate frozen witness track.

## Reproduce

Use a disposable isolated environment, Python 3.13 and pinned dependency in requirements.txt. From this directory:

```
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_trustroot.py -v
python trustmodel.py
python -m unittest discover -s tests -v
cd comparison/v019
python -m unittest discover -s tests -v
```

Process-exit tests use POSIX fork and skip when unavailable. Prior R1 tests emit SQLite ResourceWarnings. The combined run was terminated by the 200-second tool timeout after all 167 inherited reductive cases recorded OK and before the final R5 run was complete. R5 was separately run to completion after final changes: 42/42, including two process exits. Elementary v0.19 separately 53/53. Thus 262 distinct test cases observed passing across runs; not a completed single cumulative run. Four R5 cases deliberately show limitations, eight earlier cases likewise. Full historical 479-case v0.19 suite not rerun.

The bounded abstract model explores 27 reachable states and 783 transitions across 29 operations (two transaction identities, two possible registrations, one namespace, budget two). It checks append-only history, unique transaction identities, budget, monotonic registration and repeated-operation idempotency. This is not a proof of implementation equivalence or a full protocol model.

## Files

- trustroot.py: authoritative local simulator; trustclient.py: stateless adapter; trustmodel.py: finite state exploration.
- pure.py and oracle4.py: unchanged evaluator and independent history reconstruction from R4.
- tests/test_trustroot.py: new test suite; validation/r5-* contains evidence.
- baseline-r4/ and records-r4/: preserved R4 documentation and register snapshot; earlier history retained.
- SHA256SUMS: distribution integrity, not a signature or deployment certification.

Construction authorized; production locked. No publication, external execution or licensing selection. R5 does not repair the frozen v0.19 findings. No deployment guarantee established.
