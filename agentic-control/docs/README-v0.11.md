# Agentic Control — Mandatory Verification v0.11

Development candidate; production locked; no real external effects. Prior adapters are historical reference paths, not secured by the new gate. The protected mock effect is defined solely by the continuity service's ledger. A judgment record is evidence, not that effect.

## Tranches
1. Baseline: verified v0.10 SHA256SUMS; preserved all predecessor code and tests.
2. Construction: `continuity.py` implements durable prepare, exact one-step historical replay and atomic gate-owned effect recording, signed responses, independently owned Linux service.
3. Validation: 28 new tests and 139 inherited tests passed; 93 inherited cases not rerun. One new test demonstrates joint rollback, not successful prevention.
4. Documentation: consolidated current registers in `records/`, historical ledger in `docs/development-ledger.md`, coverage and raw test logs in `validation/`.

## Reproduce
Install `requirements.txt` and run `python -m unittest discover -s tests -p test_continuity.py -v`. The Linux UID integration test requires an explicitly disposable root-controlled Linux host, unassigned fixture UIDs, `setpriv` and `AC_RUN_UID_TESTS=1`. It creates only temporary files/processes, no OS accounts. Prior Linux integration instructions are in the historical READMEs. The service uses the existing 64 KiB RPC frame limit; large histories will block. The Python API also enforces the 32 MiB bundle limit. No production provisioning guide is supplied.

## Reference path
Independently provision a Verifier from pinned genesis, configuration and judgment public key. Explicitly create a Continuity store with a distinct signing key. Prepare an exact signed Operator-approved action with `prepare`; obtain the candidate judgment evidence; supply the complete ordered history with `finalize`. The gate independently reconstructs exactly one extension and records a signed `MOCK_EFFECT_RECORDED` receipt atomically with the retained history. Use `receipt` after lost acknowledgement. `status` is observation, not authority. No reset, abort or automatic trust rebaseline. An unresolved or expired prepare can strand the reference system; do not recreate the store to clear it.

See `docs/continuity-v0.11.md`, `records/README.md`, `validation/coverage-v0.11.md` and `docs/development-ledger.md`. License and canonical schemas remain unresolved; no publication authorization.
