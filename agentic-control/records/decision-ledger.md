# Current decision ledger

| ID | Candidate-local choice | Reason / status |
|---|---|---|
| D11-1 | Gate-owned protected mock ledger | Enforce independent continuity for defined resource; alternative path only. |
| D11-2 | Single pending exact one-step transition | Prevent skipped or divergent history; may strand state. |
| D11-3 | Distinct Ed25519 key and Linux UID service; existing 64 KiB framing | Reuse tested peer identity and signing; bounded fixture. |
| D11-4 | One SQLite gate transaction; full replay; final clock resample | Local atomicity and evidence integrity, not distributed proof. |
| D11-5 | Preserve all historical files/records; version-scoped error IDs | Avoid rewriting earlier validation. |

Choices not explicitly selected by Operator are candidate-local implementation proposals. Permanent topology, retention, recovery, policy language, license and deployment await decisions.

## v0.12 update

D12-1 alternative RecoveryGate API, no migration. D12-2 random gate ticket, exact approval binding, maximum 60s windows. D12-3 expiry-only signed retirement, atomic tombstones, 4096 cap. D12-4 offline witness exact consecutive signed revisions, no auto-rebaseline. D12-5 POSIX child exit fixtures; candidate-local choices only.


## v0.13 update

D13-1 witness-owned authoritative mock-effect semantics, separate SQLite journal and Ed25519 key. D13-2 exact transition reconstruction against retained snapshots and original request; full history replay. D13-3 sequential local commit then witness advance; signed reconciliation within original approval window, never reset. D13-4 independent UID service using existing IPC, explicit provisioning. D13-5 4096 revisions and 64 KiB combined frame cap; full evidence retention. Candidate-local decisions, not permanent architecture.


## v0.14 update

Candidate-local decisions: separate API, Operator signature for every commit/abort/archive, exact journal head and proposal digest, one pending proposal, 4096 entries / 2 MiB entry / 32 MiB total; reuse v0.13 transition predicate. No permanent design or production approval inferred.


## v0.15 update

D15-1 full duplicated journal under separate anchor UID and Ed25519 key, public-only journal verifier. D15-2 exact pinned genesis and exact next entry, validate both entry timestamp and current anchor time. D15-3 single service instance wrapper, local append followed by anchor append, no auto-repair. D15-4 nonce-bound anchor receipts, existing 64 KiB IPC with conservative 2 KiB envelope margin. These are candidate-local proposals, not permanent Operator-approved design.


## v0.16 update

Candidate-local proposals: additional Operator signature on every anchor advance (including ordinary), exact one-entry lead, domain-separated anchor identity, SQLite command/receipt atomic storage, revalidate original decision at acceptance, no catch-up/reset. Off-host provider, epoch semantics and policy remain undecided; production locked.

## v0.17 update

Candidate-local D17-1: exact v0.16 source pin, require aligned source stores and no active ticket or pending state. D17-2: restriction-only policy update; freeze contract/principal/admin/manifest; new deployment/judgment key. D17-3: conservative reserve per distinct observed uncommitted (tx, action digest). D17-4: signed continuation + signed exact successor commit; 32 MiB / 1000 effects / 65536 known identities; SQLite source locks. D17-5: mock-only ledger; no host-wide fencing or automatic reset. No permanent choices inferred.


## v0.18 update

D18-1 one selection slot per authority DB; D18-2 Operator exact selection signature; D18-3 public selection-derived fence and exact retained receipt head; D18-4 public-key-only verification adapter reuses existing replay; D18-5 atomic record and receipt with 32 MiB bound. All candidate-local, not production commitments.


## v0.19 — tranche 55 cutoff

Operator instruction: "ok lets stop at 55". Candidate-local design: separate SQLite witness bundle, Ed25519 signed authority requests and nonce-bound replies, exact successor extension, 60-second request bound, current original authorization expiry check, no automatic catch-up. These are reference choices, not production decisions.


## Tranche 55 post-freeze assurance supplement

Post-freeze audit only; no kernel edits. Local choices: deterministic fault injection, seeded mutation workloads, sequential UID-enabled suite, separate supplemental archive.
