# v0.6 validation scope

New tests cover lifecycle with full signed evidence, unsigned administration, missing recovery, forged/mutated/expired/replayed commands, cross-session replay, takeover, legacy adapter rejection, operational snapshot rollback, payload modification with recomputed checksum, missing anchor, injected failures before operational commit and before/after checkpoint commit, admin key rotation, monotonic restrictions and mandatory predicate retention, concurrent admin replay, output/stderr caps and timeout, worker loss and forged report, supervisory observation/no mutation, evaluator loss and rollback.

The cross-store fault tests inject Python exceptions at transaction boundaries; they are not process-kill or hardware power-loss tests. Prior subprocess crash tests remain inherited. All results apply to mock effects and a trusted checkpoint; joint rollback and direct host compromise are not claimed covered. Signed evidence retention is not completion verification. Full canonical schema and real OS isolation remain missing.

## Executed results

- 103 inherited tests passed on the v0.6 persistence changes before fixture cleanup and supervisor addition.
- 29 anchored tests passed after supervisor addition and fixture cleanup.
- 25 durable tests rerun after fixture cleanup, all passed without the previous ResourceWarning. These overlap the inherited 103; unique total 132 tests, not 157.
- No failed tests in these runs. This is not a single final-tree full-suite execution; unchanged kernel/isolation tests were exercised in the inherited run. The historical warnings are retained with transient memory addresses normalized.
