# Agentic Control — Reductive R4 (tranches 72–79)

**EXPERIMENTAL SYNTHETIC RESEARCH ONLY — PRODUCTION RELEASE HOLD.** No real external actions, secrets, personal data, production security enforcement or irreversible operations. See [SECURITY.md](SECURITY.md). This is a research candidate, not a sanitized publication package.

## Architectural reduction

R4 removes the mutable candidate ledger and the local custody journal from its operational path. `pure.propose` computes an immutable unsigned transition from canonical public configuration, canonical request, reconstructed state and explicit logical time. It has no store, clock, witness private key, or dispatch interface. `oracle4.audit` independently reconstructs signed historical rows and checks the unsigned proposed extension. `single.Single` holds the sole local effect ledger and signs only after the independent unsigned check. It then inserts and verifies the signed row in the same SQLite transaction before commit. A signed receipt is returned after commit. No external effect is dispatched.

The evaluator is logically pure, not OS-confined; the oracle is separately implemented, not independently administered. Both share dependencies and a trusted Python process. The original R1–R3 modules remain for regression only. No predecessor state is imported.

```
signed request + independently retained current checkpoint
    -> single writer locks and reconstructs history
    -> pure unsigned proposal
    -> independent oracle validates proposal
    -> sign / insert / verify / commit
    -> historical receipt
```

## Operating contract

- `Single.provision(root,cfg,pin,witness,clock)` creates one new authority store at a trusted root using exclusive file creation. Pin configuration externally; use six distinct Ed25519 keys and a unique instance identifier. No global uniqueness guarantee.
- `snapshot(cp)` verifies the ledger against the current retained checkpoint.
- `submit(raw,cp)` validates signed approval, four mandatory signed sentinel reports, scope, budget and logical time. An identical recorded request returns its existing receipt when the current checkpoint matches, including after approval expiry. A changed request under the same identity conflicts. Definitive denials are terminal recorded states, not effects.
- `recover(raw,cp)` is read-only: returns a verified receipt for the exact request if it constitutes exactly one extension of the supplied checkpoint. No resubmission, cancellation or rebaseline.
- `pure.advance_checkpoint(cp,receipt,cfg)` validates a signed exact extension, not full transition semantics. The trusted holder must maintain the current checkpoint independently and retain the exact request until its outcome is known. R4 deliberately does **not** supply this holder or R3's durable pending slot. If that information is lost, fail closed rather than reconstruct trust from the ledger itself.

The transaction is atomic for local SQLite mock-effect records under the assumed trusted host and SQLite behavior. This is not an exactly-once external action guarantee. Time is checked before commit, not at an externally guaranteed atomic instant. Maximum 256 records, 16 KiB packet size, maximum approval window 60 seconds; no rotation or operational epochs.

## Validation

Python 3.13, cryptography 46.0.4. Use a disposable test environment and synthetic keys. No elevated privileges needed. The process-termination test requires POSIX fork and is skipped on platforms without it.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_single.py -v
python -m unittest discover -s tests -v
(cd comparison/v019 && python -m unittest discover -s tests -v)
```

Recorded execution: R4 41/41; cumulative reductive suites 167/167 (45 R1, 40 R2, 41 R3, 41 R4); elementary v0.19 53/53; 220 total distinct test cases across these suites, no skips reported on Linux. R4 was also executed separately. The full historical 479-case v0.19 suite was not rerun. Eight cases across R1–R4 deliberately reproduce rollback or duplicate-provisioning limitations. The initial R4 test failure was caused by mocking the signing helper before constructing the signed input; fixture order corrected, no kernel change for that failure. Inherited R1 SQLite resource warnings remain.

R4 test iterations include 16 binary sentinel combinations, 28 non-PASS variants, 4 missing reports, 4 forged reports, 15 key aliases, 512 malformed inputs, 11 proposed body field mutations, 12 same-checkpoint contenders, 8 competing requests, 8 same-root provisioners, two real process exits and 16 cross-profile differential vectors. The differential test compares terminal state, reason and cost on a bounded common input subset, not full semantic equivalence. Incorrect evaluator admission is rejected before witness signing. Actual database snapshot rollback is detected if the trusted checkpoint is retained.

## Files

`pure.py`, `oracle4.py`, `single.py`, `tests/test_single.py` constitute R4. Earlier source/tests are retained byte-identically. See `records/`, `validation/r4-*.txt`, and `validation/r4-summary.json`. R3 documents and manifests are preserved under `baseline-r3/`, its records under `records-r3/`, its logs under `validation-r3/`. Check `sha256sum -c SHA256SUMS` before execution. Checksums are integrity inventory, not authenticity proof.

Construction unlocked; production locked; no GitHub publication or deployment. License pending. Tranche 79 is consolidation, not production clearance.
