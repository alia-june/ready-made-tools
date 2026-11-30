# Security disposition

Production use prohibited for this research profile. The original v0.19 release blockers H55-E01 (live predecessor validation-to-commit race) and H55-E02 (key-role aliasing) were reproduced by the original four finding tests. Neither is closed in that baseline. R1 is intentionally not a drop-in replacement.

| Finding | Disposition in R1 |
|---|---|
| H55-E01 | Live predecessor feature omitted entirely; scope-reduction result, not a fix of the original race. |
| H55-E02 | All 15 pairs among six fixed public keys rejected; key possession/custody and provisioning trust remain assumptions. |
| R1-E01 | Known limitation: valid tail deletion/rollback can allow repeated mock effects. |
| R1-E02 | Known limitation: duplicate separately provisioned stores can accept the same signed request. |
| R1-E03 | No independent OS identity, external witness or trusted time. |
| R1-E04 | Authorized-envelope denial can consume identity; bounded capacity and history cost. |
| R1-E05 | Physical commit deadline gap, actual hardware power loss untested. |
| R1-E06 | No live predecessor continuity, general natural-language semantic verification or production effect gateway. |

The ledger is the modeled effect. No external action is invoked. Passing tests that reproduce vulnerabilities are not attack-prevention passes. See README for full scope and assumptions.
