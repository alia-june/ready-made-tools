# Persistent obligation ledger

**Scratch SQLite writes · Modeled state, not operational authority**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-05.json)


Standalone research model of cleanup obligations using a caller-supplied SQLite connection. Seven states and ten permitted edges. APIs: initialize(db), begin(db, tx), advance(db, tx, expected_revision, target), pending(db). IDs are 32 lowercase hexadecimal characters. State updates check the expected revision and permitted transition, then insert a history row.

## Safety and use boundary

Use only a new, dedicated, exclusively owned scratch database. The raw primitive assumes legacy transaction control, non-None isolation_level, no pre-existing transaction and no concurrent use. It does not enforce these conditions; its connection context can commit or roll back unrelated work if misused. Initialization can be partial if the second CREATE TABLE fails. Prefer the adjacent [transaction adapter](../ledger-transaction-glue/README.md) for guarded writes. Neither component proves connection ownership or schema integrity.

The model creates tables and inserts and updates its own ledger rows using parameterized data. It does not acquire database paths, delete operational data, control processes, release resources, or perform recovery. No live ledger data is included. Use synthetic IDs and do not publish live observations.

## Example

In a disposable, owned connection, initialize(db), begin(db, "a"*32), then advance(db, "a"*32, 0, "SPAWN_UNCERTAIN"). pending(db) returns the nonterminal claim at revision 1. A recorded claim is not an authenticated external fact. A fabricated no-child/release sequence can pass. No physical durability, hostile-caller, crash, replay or concurrent-writer assurance is established.

## Tests

From this directory run python -B -m unittest -v test_obligations and repeat with -OB in disposable scratch. The tests create their own database and directly reset test rows, delete test history and inject a trigger failure. These test operations must never be applied to real ledger data. The historical reopen test does not explicitly close the reopened connection.

Prior source-bound qualification on Linux 6.18.64 x86_64, Python 3.13.5 and SQLite 3.46.1: seven methods passed per ordinary/optimized mode, zero skips; 49 transition-pair fixtures, 10 permitted and 39 refused. This is historical evidence, not a fresh publication run. See ../SOURCE-IDENTITIES-TRANCHE-05.json and ../LICENSE.
