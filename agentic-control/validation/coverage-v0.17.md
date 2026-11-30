# v0.17 regression accounting

Predecessor manifest verified. 36 new + 392 inherited = 428 current completed-suite passes; 428 cumulative; 0 not fully revalidated.

| Suite | Tests passed in complete suite |
|---|---:|
| kernel | 53 / 53 |
| durable | 25 / 25 |
| verification | 37 / 37 |
| witnessed | 27 / 27 |
| reconcile | 24 / 24 |
| recovery | 30 / 30 |
| continuity | 28 / 28 |
| isolated | 25 / 25 |
| anchored | 29 / 29 |
| trust | 23 / 23 |
| domains | 16 / 16 |
| judgment | 24 / 24 |
| online | 26 / 26 |
| external_anchor | 25 / 25 |
| epoch | 36 / 36 |

New tests: committed and retired archived branch continuation, conservative reserve, stale pin, source divergence/rollback, old identity and challenge replay, authority non-expansion, signed command and exact history checks, expiry during verification, concurrency and injected pre/post commit faults. Initial 35-test run had a missing sqlite3 test import; corrected and passed. Final 36 cases include known-limit demonstrations of unanchored successor tail rollback and separately authorized duplicate successors accepting the same candidate. Those tests are not attack prevention. No new UID isolation claim. Partial suites are excluded; historical results preserved.
