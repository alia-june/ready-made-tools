# Error Log — R3

# R3 security disposition — production hold

Experimental mock-only reference. Not a secure service, production authorization gateway, or real-effect controller. No credentials, sensitive data or irreversible actions. Passing limitation tests reproduce defects.

| Finding | Disposition |
|---|---|
| H55-E01/E02 | Open in v0.19. R3 preserves R2's fixed genesis and distinct six role keys; original defects not repaired. |
| R3-E01 | Joint rollback of candidate and custody databases permits replay. Demonstrated. A retained current independent history is a prerequisite, not a locally proven fact. |
| R3-E02 | Duplicate roots with identical configuration and keys permit duplicate acceptance. Demonstrated. Same-root exclusive creation is not global uniqueness. |
| R3-E03 | Custodian not OS-isolated or authenticated; no independently signed custody receipt. Shared oracle/dependencies and trusted host. |
| R3-E04 | Candidate may advance after final snapshot. A verified historical receipt can still be accepted; subsequent staging blocks. No predecessor fencing or claim of fresh state at acceptance. Tested. |
| R3-E05 | Pending state cannot be automatically cleared, cancelled or replaced; divergence or unavailable candidate may cause indefinite loss of availability. |
| R3-E06 | Candidate time/keys/storage remain trusted. Historical acceptance after expiry is not fresh authorization. Physical power-loss behavior untested. |
| R3-E07 | Direct database writes or deletion can bypass custody assumptions. Pending preparation is not independently signed; retained receipt alone cannot prove custody. |
| R3-E08 | Inherited R1 SQLite resource warnings; no predecessor code modifications. |
| R3-E09 | Capacity, historical replay cost, lack of general semantic verification and external effect enforcement remain. |

Recovery may write only the custody record for the exact already existing candidate receipt. It may never create a candidate effect. The two stores are not transactionally atomic together. Separate-host custody, anti-rollback roots and unique provisioning require independently administered infrastructure not supplied here. No production release.

