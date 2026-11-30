# v0.18 regression accounting

v0.17 manifest verified before construction. 31 new + 260 inherited = 291 current completed-suite passes; 459 cumulative cases; 168 inherited cases not fully revalidated. No complete current cumulative pass. The evaluator-isolation suite timed out; its partial log is retained and excluded from totals. Remaining older suites were not run in this pass. Historical v0.17 complete run remains preserved.

| Suite | Current complete passes |
|---|---:|
| Fencing | 31 |
| Kernel | 53 |
| Durable | 25 |
| Epoch | 36 |
| Verification | 37 |
| Witnessed | 27 |
| Reconcile | 24 |
| Recovery | 30 |
| Continuity | 28 |
| Total | 291 |

Deferred/not fully rerun: isolated 25, anchored 29, trust 23, domains 16, judgment 24, online 26, external_anchor 25 = 168. UID integration was enabled for completed inherited suites where applicable. No new UID-separated authority fixture. New 31 tests include two known-limit demonstrations (duplicate separately provisioned authorities and rollback with stale head); these are not attack-prevention results. Initial 27-case suite passed; four additional cases cover expiry at final verification, key reuse and selection rollback. Final 31-case suite passed.
