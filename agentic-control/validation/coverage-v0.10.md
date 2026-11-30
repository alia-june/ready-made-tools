# v0.10 validation accounting

| Suite | Current result |
|---|---|
| Verification | 37/37 |
| Kernel | 53/53 |
| Durable | 25/25 |
| Judgment (AC_RUN_UID_TESTS=1) | 24/24 |
| Other inherited suites | 93 cases not rerun |
| Current passes | 139 |
| Cumulative executable cases | 232 |

The 37 new cases include a passing test of a known limitation: simultaneous rollback of both judgment and witness stores is accepted. This is not a successful security prevention. Tests demonstrate actual judgment database restoration, same-length and longer valid forks, invalid signed evidence with recomputed hashes, policy denial despite authentic signatures, nonce-bound response collection, concurrent checkpoint updates, missing store rejection and type confusion rejection. No OS isolation tests for the new witness, no online gating, no external effects. The inherited UID-enabled judgment test is a v0.9 integration test only.
