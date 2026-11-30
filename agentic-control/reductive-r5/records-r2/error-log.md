# Error Log — R2

# R2 security disposition — production hold

Synthetic research only. No secrets, real tool execution, production authorization or irreversible actions. Passing known-limit tests demonstrate defects, not successful prevention.

| ID | Disposition |
|---|---|
| H55-E01 | Open in original v0.19; R2 has no live predecessor capability. |
| H55-E02 | Open in original v0.19; R2 rejects all 15 alias pairs among its six fixed keys. |
| R2-E01 | Current independently retained pin detects deletion/rollback, including actual SQLite snapshot restoration. Simultaneous stale-pin and ledger rollback still allows repeated acceptance. Demonstrated. |
| R2-E02 | Same protected-root provisioning is exclusive, and distinct instance identifiers bind approvals. Separately provisioned roots with copied identity and keys still accept the identical request. Demonstrated. |
| R2-E03 | Pin provenance, freshness and custody assumed. Caller can supply an obsolete pin; no independent deployment, authenticated checkpoint holder or off-host retention is established. |
| R2-E04 | Two code paths, one trust domain and shared dependencies; common-mode defects and malicious host modification are unresolved. `advance_checkpoint` checks signature and prefix only, not semantic correctness. |
| R2-E05 | Trusted time and commit-instant deadline uncertainty; power loss not tested. Physical commit may follow the last successful time check. |
| R2-E06 | Permanent blocked IDs and finite capacity (256 records) create availability tradeoffs. Invalid approvals do not consume IDs; authentic approvals with bad reports can. Full history reconstruction on each mutation is expensive. |
| R2-E07 | Fixed root is a provisioning convention enforced with exclusive creation; host path replacement, hard links, copied roots and malicious filesystem/admin access remain outside assurance. |
| R2-E08 | No general semantic verifier, independent deployed sentinel service or external effect boundary. |
| R2-E09 | Initial R2 test fixture leaked SQLite connections; corrected and rerun clean. Earlier R1 source/test fixtures remain unchanged. |

Missing, stale or mismatched pin => no new mutation. Recovery retrieves only a matching single extension and does not update the pin or dispatch anything. An operation that committed before a lost acknowledgement is not a failed effect; only a read-only recovery query is appropriate. Do not regenerate the transaction identity to retry an uncertain action.

The independent holder must retain the exact configuration, receipt head, sequence and outstanding request outside the authority rollback domain. The host must provision distinct roles and unique instance identifiers, protect configuration and code, and prevent duplicate authority provisioning. R2 neither verifies these environmental guarantees nor substitutes a claimed PASS for them.

