# v0.14 — Witness-owned preparation and decision journal

Candidate only. Production locked; no external execution or publication. Alternate reference path, not migration of online.py.

## Protocol
The gate presents a proposed signed successor snapshot and exact transition/effect evidence. WitnessedJournal reconstructs the transition using the existing v0.13 OnlineWitness transition validator, then durably records a signed stage entry without advancing the authoritative snapshot or effect list. An Operator signature bound to the exact witness journal head, operation, proposal digest, context, and finite validity window is mandatory for commit or abort. Commit re-evaluates the original transition using the witness clock, including original approval expiration; abort never advances the snapshot. A proposal ID remains consumed after either decision. Recovery additionally requires the original signed retirement command validated by the inherited transition predicate. No gate-only commit or recovery route is exposed by this class's handle method.

This is a deliberately restrictive candidate-local choice: every transition requires a second explicit Operator decision. It does not imply that such approval overhead is the final design. The test fixture generates candidate snapshots using a local RecoveryGate that has already mutated its own non-authoritative store. No synchronization, pre-local-mutation coordination, or operational deployment is implemented. Role arguments are trusted harness inputs, not authenticated peer identities; a separate service wrapper is required. The old online path remains separately available.

## Branch archival
A valid one-event candidate extension of the current witnessed judgment head can be archived only after its exact pending action and approval were retired by a witnessed recovery and an Operator signs the branch digest. Full historical evidence is replayed, the exact retired action/approval and preparation time are checked, and evidence is retained in the signed journal. Neither original judgment nor witness effect history is overwritten. This classifies and preserves a retired branch; it does NOT restore the judgment service to a usable branch, repair divergence, permit a forked history to become active, or authorize a retry.

## Journal reconstruction
Every stage, commit, abort and archive is recorded in one SQLite transaction with a signed sequence, predecessor digest, operation, evidence, context and witness timestamp. Each read reconstructs history from pinned genesis; past validity is evaluated against recorded times. The optional audit(seq,head) compares a caller-retained prefix. Missing or divergent prefixes fail. A local, valid tail truncation remains possible without an external retained head. Head reads are local and unsigned; no independent network audit or authenticated receipt delivery is implemented. Code shares the existing transition verifier and clock trust. The journal has 4096 entries, 2 MiB per entry and 32 MiB aggregate limits; hitting capacity blocks further changes. It has no compaction or retention protocol.

## Tranches
17 partial: preserve and classify abandoned one-event branch, no restoration.
18 implemented in reference path: durable witness stage before witness effect, not before local candidate mutation.
19 implemented in reference path: exact Operator-signed commit or abort including recovery, not an authenticated deployed service.
20 implemented in reference path: full journal reconstruction and optional retained prefix check, not independent verifier diversity.
21 executed: 27 new tests including documented tail rollback limitation, injected faults and concurrency. No new OS topology or process-kill test.
22 complete records consolidation. See validation/coverage-v0.14.md for actual reruns.
