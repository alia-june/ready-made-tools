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
