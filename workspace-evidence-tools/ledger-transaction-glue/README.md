# Ledger transaction glue (G02)

**Guarded scratch SQLite writes · Python 3.12+ API**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-05.json)


Optional research adapter retaining the original obligations.py as an unchanged local dependency. Use initialize, begin, advance and pending through ledger_glue.py. Requires Python 3.12+ SQLite autocommit API; tested on Python 3.13.5.

Only exact sqlite3.Connection instances in legacy transaction control with a non-None isolation level and no active transaction are admitted. Each mutation starts BEGIN IMMEDIATE and delegates commit/rollback to the original primitive. On exception it attempts rollback if still active. This avoids touching an existing transaction under the tested contract and makes the two-table initialization atomic in the tested failure case.

Use a new, dedicated, exclusively owned scratch database, never an operational or shared connection. The checks do not establish ownership, schema integrity, absence of triggers, exclusive access, hostile-caller safety, physical durability or rollback-failure behavior. Closed connections and all exceptions are not normalized. No process actions, actual resource release, authentication or recovery authority. No live records distributed.

Run python -B -m unittest -v test_ledger_glue and repeat with -OB from this directory. Tests use their own in-memory databases and synthetic fixtures, including deliberate trigger creation/removal and rollback. Prior source-bound Linux/Python 3.13.5/SQLite 3.46.1 qualification: five tests passed per mode, zero skips. No fresh publication run or production assurance. See ../SOURCE-IDENTITIES-TRANCHE-05.json and ../LICENSE.
