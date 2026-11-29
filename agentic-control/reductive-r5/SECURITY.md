# R5 security disposition — research only

**Production HOLD. No real effects or production authorization.**

- R5-E01 (open): rolling back the trusted root database itself permits reacceptance of a request. Demonstrated by restoring a valid snapshot. Root freshness is an assumption, not enforced by the simulator.
- R5-E02 (open): cloning root state, root identity and private keys permits independent duplicate acceptance. Demonstrated. Registry uniqueness is strictly scoped to a single intact root.
- R5-E03 (open): the stateless client does not authenticate root views or endpoints. A fabricated view can yield the same proposal; authoritative root checks protect its own ledger only. Real authenticated transport is absent.
- R5-E04 (open): R4-compatible witness receipts lack root-specific origin binding. A local writer with the same witness key can produce an identical receipt even when the root has no record. Actual root history and exclusive key custody are required. Deliberately demonstrated.
- R5-E05 (open): root time authenticity, host integrity, power-loss durability beyond tested process exits, storage quotas and denial-of-service resilience not established. Signed requests can permanently consume transaction IDs via valid denials. The registry and ledger are copyable SQLite data. Root verification audits registrations and the selected authority's history, not all hosts or ledgers.
- R5-E06 (open): same-process evaluator, oracle, root and test key material have no independently enforced security-domain isolation. The root simulator relies on trusted provisioning, caller binding to the correct root object and trusted storage. No network service is present. No offline execution.
- R5-E07 (validation): cumulative process timed out after all inherited cases logged OK; separate final R5 and elementary suites completed. Inherited R1 resource warnings retained; incidental addresses in interrupted transcript redacted. No full v0.19 regression rerun.

H55-E01/E02 remain open in frozen v0.19. R1–R4 remain historical profiles with their own limitations. R5 is a fresh compatible research protocol, not a production fix. Model exploration excludes root rollback/cloning by design; limitation tests explicitly exercise those cases outside its assumptions.
