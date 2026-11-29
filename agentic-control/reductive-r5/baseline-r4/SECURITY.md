# R4 security disposition — research only

**Do not deploy. No external actions, real credentials, personal data or production access decisions.**

| ID | Finding / disposition |
|---|---|
| H55-E01/E02 | Open in frozen v0.19. R4 omits mutable predecessor import and rejects six-role key aliases; not a patch to the original system. |
| R4-E01 | Joint ledger/checkpoint rollback permits replay. Deliberately reproduced. No locally provable current-history root. |
| R4-E02 | Duplicate roots with identical instance configuration and keys can both accept the same request. Deliberately reproduced. Exclusive provisioning is path-local. |
| R4-E03 | Checkpoint retention and exact pending request custody are external requirements. R3 local durable custody is absent by design; stale caller-provided checkpoints are not authoritative merely because valid. |
| R4-E04 | Same-process trust: pure evaluator has no mutation interface, but Python is not an isolation boundary. Oracle, witness and writer share host and dependencies. Arbitrary code, direct filesystem access, compromised keys or oracle can invalidate guarantees. |
| R4-E05 | Clock authenticity, commit-time physical clock, power loss, storage durability beyond tested SQLite/process behavior, bounded retention and whole-host integrity remain unresolved. |
| R4-E06 | Permanent denial can consume a valid transaction identity. Exhausted record capacity blocks new transactions, no reset. Exact recovery requires retained request and one extension. |
| R4-E07 | R1 inherited resource warnings; R4 initial harness ordering failure corrected. No prior source changed. |

R3's cross-store candidate/acceptance race is absent from R4's modeled path because there is no candidate store. R4 does not preserve R3's independently retained local pending record or its caller-independent checkpoint mechanism. This is an explicit availability/custody tradeoff, not monotonic improvement of every property.

Passing limitation tests are evidence of vulnerabilities, not evidence that these weaknesses have been fixed. Independent checkpoint custody and authoritative globally unique identity provisioning need trust roots outside this prototype. No actual independent deployment or global assurance established. No security reporting channel or license selected.
