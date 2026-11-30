# v0.5 regression coverage

The new suite exercises manifest pin mismatch, build substitution, per-predicate key mismatch, missing keys, process exit, timeout (simulated and actual), signed envelope alteration, wrong/missing/duplicate predicate, cross-attempt and session replay, signed probe substitution, probe replay, recovery gating, transactional takeover, rollback on recovery fault, policy denial even with valid faulty PASS signatures, policy change, revocation, expiry, and mock dispatch/replay. Inherited regression files remain present.

Coverage is local reference behavior. Process isolation is not OS privilege isolation. Tests do not establish continuous availability, a malicious-host boundary, canonical schema compatibility, real external effect mediation, independent evidence verification, full completion attestation, snapshot anti-rollback, or bounded runtime resource usage. The 68 original specifications are not all closed by these additions. See actual test-run-v0.5.txt for executed status.

Executed: 103/103 tests passed (78 inherited, 25 new). ResourceWarning about an unclosed SQLite connection appeared during inherited corruption tests / garbage collection; no test failed. Warning source needs further investigation. Initial run interrupted by tool time limit; complete rerun exited 0. Log workspace paths and memory addresses redacted.
