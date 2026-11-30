# Development records — v0.3 candidate

## Notes / analysis
- Operator's "go" interpreted as construction/test clearance only. Production baseline unchanged. No publication.
- Agent input is not an authority source. Local administrative methods are host-only assumptions, not enforced isolation.
- Valid HMAC is not evaluator correctness. Independent policy denial survives deliberately faulty authenticated PASS.
- A mock effect record is not external execution or verified completion.

## Decisions (candidate-local, not canonical)
- D08 Python standard library reference implementation.
- D09 ASCII exact-match identifiers and strict small JSON action schema.
- D10 In-process HMAC envelopes and trusted fixture principal.
- D11 Global revision plus RLock; conservative invalidation and no budget refund.
- D12 No real effect routes; completion withheld.

## Error log / open obligations
- E01 canonical schema/policy missing; E02 unverified baseline semantic booleans; E03 non-atomic baseline WebMCP staging remain untouched.
- E04 no host trust isolation or actual principal authentication; E05 no trusted alias resolution or independent evidence byte verification.
- E06 volatile state, no crash-atomic transactions; E07 no real tool interception; E08 bounded reference tests only; E09 license unresolved.
- E10 reserved budget can remain stranded after denial; E11 unbounded long-lived state; E12 no recovery or completion proof; E13 approval and policy management are trusted fixture assumptions.

## Lessons / patterns / anti-patterns
- Pattern: mandatory independent checks plus authenticated predicate coverage; recheck at commitment and effect boundary.
- Anti-pattern: treating report authentication, status, mock dispatch, or syntax as a proof of authorization or completion.
- Conservative state invalidation is safe for the modeled conditions but can destroy liveness.

## Agenda / todo / roadmap
1. Review candidate-local decisions and recover canonical schema.
2. Design durable transaction/replay store, reservation reconciliation, bounded state and fault injection.
3. Add trusted resource resolver and external evidence, scoped delegation and completion obligations.
4. Establish host isolation and independent effect mediation, test real bypasses separately.
5. Remediate draft frontend under separate integration clearance.
6. Review public license, anonymization and release approval.

## v0.4 continuation — durable adapter
- D14: SQLite single-row canonical JSON snapshot, BEGIN IMMEDIATE, synchronous FULL; candidate-local only, no schema or policy language adoption.
- D15: persisted trusted wall-clock high-water mark; explicit host recovery; refuse rollback, retain read-only reconciliation even if clock unavailable.
- D16: mock effect and state are atomic in the same database; refunds only for STOPPED/CANCELLED; no refund for EXECUTED_UNVERIFIED.
- D17: unkeyed checksum binds version, clock, capacity and payload; not a cryptographic trust anchor. HMAC keys remain in host-trusted store, never distributed in artifact.
- Notes: 53 inherited + 25 new tests passed. Actual process death tested before/after mock dispatch COMMIT, also four concurrent independent dispatch processes. No actual external effects or completion claims.
- Error log: E06/E10 partially addressed within local mock store; E12 partially addressed for local recovery only. E04/E05/E07/E09 remain. E14 explicit recovery not enforced by a boot/session mechanism. E15 whole snapshot rollback, filesystem tampering and clock trust unresolved. E16 whole-state serialization grows without bounds; no migration/retention. E17 actual external effect reconciliation/idempotency and power-loss testing unresolved. E18 create failure can leave invalid empty file, clock sampled once per transaction.
- Lesson: lost acknowledgement cannot be equated with failed transaction. Read state before retry. Database transaction proves only local effect-record atomicity, not external exactly-once effects.
- Next agenda: isolated evaluator process with independently administered keys and manifest; authenticated IPC; explicit boot/recovery admission lock; bounded data store and retention with replay tombstones; external effect uncertainty state machine and independent completion evidence; actual OS mediation under separate clearance.
- Production gate remains locked; no publication or baseline modification. Construction scope limited to isolated reference implementation.

## v0.5 continuation — isolated evaluator reference
- D18: one-shot Python subprocesses with Ed25519 signatures (cryptography dependency); trusted local fixture provisions separate predicate keys; pinned manifest and build hash. Candidate-local, not canonical.
- D19: signed challenges and session/manifest/action binding, translate validated reports into legacy internal HMAC representation; independent policy still authoritative. Signed report-set digest recorded on commit.
- D20: transactionally gated recovery session, explicit trusted takeover, legacy adapter mutation rejection on marked store. Read-only reconciliation available. Probes on commitment and dispatch; no external effects.
- Error log: E04 partially addressed at process/protocol level, not OS privilege; E14 addressed within updated adapter, not across old binaries or direct storage access. E19 same-UID key exposure, trusted pin provisioning, file TOCTOU/interpreter/dependency integrity; E20 post-capture output limit, no resource sandbox or continuous availability guarantee; E21 digest-only report audit, no independently replayable evidence. E05/E07/E09/E15–E18 remain open. No canonical schema supplied.
- Lessons: authentic reports do not establish correctness; process boundaries do not establish privilege boundaries; freshness probes are observations not leases; recovery authority must not be agent-controlled.
- Agenda: host-enforced service identities and private key separation, authenticated administrative control, bounded IPC, durable evidence ledger, trust epoch/rotation and rollback anchor, further fault injection; then external-effect mediation and independent completion verification.
- Production locked; original public archive and v0.4 archive unchanged; no publication.
- Validation: complete rerun 103/103 passed; SQLite ResourceWarning remains to investigate (E22). Initial test command interrupted by tool limit.

## v0.6 continuation — anchored reference controller
- D21: separate SQLite checkpoint assumed trusted, exact-row fingerprint and monotonic sequence; operational commit precedes checkpoint commit; quarantine on mismatch, no automatic trust rebaseline. No claim of distributed atomicity.
- D22: Ed25519 administrative envelope binds head, target session, operation, args, expiry. Explicit signed recover/approve/revoke/health/restrict_policy/rotate_admin. Unsigned inherited admin methods disabled. Admin-key rotation invalidates approvals; evaluator rotation deferred.
- D23: monotonic policy restriction; bound retained subprocess stdout/stderr and input; full successful-commit reports plus signed admin commands; 8 MiB snapshot limit without automatic pruning. Read-only supervisory observation, no authorization.
- Error log: E15 addressed only for operational rollback with unchanged trusted anchor; E16 capped, retention unresolved; E20 bounded pipe output, OS process quotas/tree containment pending; E21 full successful-commit envelopes retained, independent evidence/log service pending. E22 located test-only sqlite connection contexts lacking close; amended fixtures. E23 cross-store commit gap can quarantine valid state; explicit independently authorized reconciliation design required. E24 joint anchor/state rollback, checkpoint service authentication and host privilege separation unresolved. E25 admin rotation lacks proof of possession. E26 current supervisor is a local function not isolated service. Canonical schema, license, external effects and completion remain unresolved.
- Lesson: integrity check and availability must be separated; fail closed on mismatch, never automatically trust new state. Signed administrative intent cannot substitute for OS-enforced privilege separation.
- Agenda: independent anchor service and reconciliation protocol, service identities/key protection and evaluator rotation, external evidence, independent supervision and OS-level bypass tests. Preserve mock-only and production lock.
- Decisions D21–D23 are candidate-local, not permanent architecture adoption. No public archive change or publication.

## v0.7 continuation — OS security domains
- D24: Linux UID/GID-based separation and trusted root provisioning fixture; Unix-domain sockets with SO_PEERCRED on both sides; four-byte frame and 64 KiB cap. Candidate-local; no production account creation.
- D25: One persistent evaluator service per predicate and distinct operator, agent, controller and supervisor identities. Controller uses inherited signature and policy checks. Fixed agent proposal and supervisory observation interfaces; external effects remain disabled.
- D26: Controller owns both operational and checkpoint stores. No new trust-anchor transaction protocol or automatic rebaseline. Supervisor is a read-only peer, not an independent observer.
- Notes: inherited suite rerun on unchanged earlier adapters; opt-in tests exercise actual distinct UIDs and access denials. Initial UID run interrupted; peer rejection test refined to observe the server's pre-request denial without racing a connection reset. No change to production controls in response to test adjustment.
- E04/E19 partially addressed for tested unprivileged peers, not malicious controller, root or arbitrary runtime compromise. E24 independent anchor and joint rollback remain; E26 separate supervisor client only. E27 unbounded service-level work/DoS and no full host sandbox; E28 manifest does not attest complete code/dependencies; E29 RPC submit receipt/idempotency and approval reuse. Earlier open issues retained.
- Lesson: kernel-reported identity and file ownership establish a narrower actual boundary; they do not establish complete confinement. Reject unauthorized peers before reading their data. A transport reset is not an authorization result.
- Agenda: independent checkpoint, evidence and supervisor services; authenticated transaction receipts and reconciliation; adversarial controller model; independent resource confinement; resource quotas; canonical schema recovery; publication review.
- Production lock retained. Original public archive and all earlier versions unchanged.
- Final executed validation: 132 inherited + 16 UID integration = 148 distinct passing tests, separate runs; no failures in final runs. Initial interrupted run retained as a disclosed limitation, not counted as a pass.

## v0.8 — independent trust service candidate

Decision proposals: ninth Linux UID, combined trust checkpoint and append-only transition journal, Ed25519 receipts, nonce/request binding, single pending transition, SQLite CAS and unique tx tombstones, no automatic rebaseline, 10,000-event cap. Preserve earlier adapters. No deployment, publication or production clearance.

Error log: E30 malicious controller can obtain receipts for arbitrary fingerprints; not semantic proof. E31 pending transaction has no signed resolution path; deliberate quarantine. E32 same trust-service ownership for checkpoint and journal; joint rollback not solved. E33 audit is linear and not continuously supervised; no independently retained head. E34 finalization capacity may be exhausted after prepare. E35 full signed evaluator evidence remains controller-owned. E36 post-local-commit crash boundary not yet fault-injection tested. E37 inherited isolation rerun interrupted by tool limit; anchored suite not rerun in this pass. E38 earlier local adapters are not disabled against malicious controller code; no production migration.

Agenda: independent transition verifier, independent effect boundary, operator-controlled reconciliation, external witness, bounded retention and fault injection. All prior open issues continue unless specifically resolved by test. See coverage-v0.8.md.

## v0.9 — independent judgment candidate
- Notes: v0.8 integrity manifest verified. Controller assertion weakness preserved as historical regression. New judgment service is alternative route, not migration. No external execution or publication.
- Decision ledger: D09-1 independently owned authoritative mock ledger in one SQLite transaction; D09-2 exact-head and transaction-bound signed operator approval; D09-3 direct four-sentinel challenge/response; D09-4 static pinned configuration; D09-5 retain all signed evidence. Candidate-local proposals.
- Error log: E30 legacy path still accepts controller claims; E31 whole judgment-store rollback remains possible; E32 no dynamic policy/contract administration or rotation in new route; E33 no external effect or completion proof; E34 full historical semantic replay and independently verifying client pending; E35 global head binding serializes approvals and may reduce availability; E36 Windows integration unverified and existing Linux fixture imports platform-specific modules.
- Lesson: ownership of evidence is insufficient when the verifier accepts arbitrary asserted state. Independent derivation requires an authoritative state and a bounded transition vocabulary.
- Pattern: separately authenticated proposal, independently derived snapshot, exact signed approval, mandatory direct evaluations, atomic modeled effect and evidence.
- Anti-pattern: signed assertion as proof of truth; legacy entry point described as hardened merely because a separate alternative exists.
- Agenda/TODO: independently anchored judgment history; administration and recovery semantics; explicit migration and old path exclusion; adversarial clients, completion and evidence verification; resource limits and host deployment design.
- Roadmap: v0.10 candidate target external anchoring and independently verified receipt consumption, subject to Operator direction.

## v0.10 — independent verification candidate
- Notes: v0.9 manifest verified; new read-only replay and checkpoint witness; predecessor files preserved except cumulative documentation and manifest. No production or publication.
- Decision ledger: D10-1 static exact reconstruction using pinned genesis and public configuration; D10-2 bounded canonical history bundle and exact ordered evidence; D10-3 nonce-bound collection with caller-provided transaction list; D10-4 separately retained SQLite witness with its own Ed25519 key and transactional prefix check. Candidate-local decisions.
- Error log: E31 conditional rollback detection with unchanged witness only; joint rollback and unobserved truncation remain. E34 historical replay addressed for v0.9 static mock model, not external effects or independent time. E37 witness not independently OS deployed; E38 no mandatory online gate or judgment quarantine; E39 shared code/dependency trust and potentially dishonest historical clock; E40 no enumeration API, bounded collection requires ordered transaction IDs. Earlier unresolved errors remain.
- Lessons/patterns: authentic history may be stale; independent key does not imply independent host; compare exact anchored prefix, not only sequence; reconstruct evidence before signing observation. Anti-pattern: counting a known-limit demonstration as prevention; interpreting an observer as an authorization grant.
- Agenda/TODO: protected witness service; mandatory commitment integration; independent checkpoint retention; fault injection across witness/judgment boundary; recovery authorization; static model evolution and policy revision history; external completion and legacy bypass control.
- Roadmap: v0.11 candidate target mandatory verification and witness continuity; no production clearance.
- Validation: 37 new tests including one explicit known-limit joint rollback demonstration, plus 53 kernel, 25 durable, 24 judgment (including opt-in UID test) = 139 current passes; 232 cumulative executable cases. Other 93 inherited cases not rerun. Initial portable judgment run skipped UID test, replaced by complete UID-enabled run.

## v0.11 — mandatory verification / continuity candidate
- Tranche 1: v0.10 manifest verified. Predecessor code and tests unchanged; earlier README preserved under docs. Original public archive untouched.
- Tranche 2 decisions: D11-1 gate-owned protected mock ledger and candidate judgment treated as evidence; D11-2 durable single pending transition, exact one-step historical replay, no auto-reset; D11-3 separate Ed25519 gate key, nonce-bound replies, Linux UID service with existing 64 KiB IPC framing; D11-4 atomic gate history and effect receipt in one SQLite transaction, live clock check after replay. Candidate-local decisions; no production clearance.
- Tranche 3: 28/28 new tests including one joint-rollback limitation and one UID service fixture; 139 inherited cases rerun successfully, 93 not rerun. Total 167 current passes, 260 cumulative cases. Faults injected by exceptions around commit. Raw logs and scope in validation/coverage-v0.11.md.
- Tranche 4: consolidated notes, todo, error log, agenda, roadmap, lessons, patterns, anti-patterns, logic, meta-logic, meta-analysis, analysis, prompt/response records, durable/system memory, decision ledger and tranche ledger under records/. Project-only memory, no account or personal details. Historical issue identifiers reused in earlier versions; preserve rather than silently renumber.
- Open: V11-E01 joint rollback; V11-E02 legacy entry points and no universal tool interceptor; V11-E03 pending transition may strand state; V11-E04 no independent time/causal gate challenge to judgment or sentinel; V11-E05 bounded IPC and linear replay; V11-E06 gate owner can rewrite both history and effects; V11-E07 not a full OS-separated end-to-end fixture; V11-E08 sample-to-commit timing and no actual crash/power-loss tests for new gate. Previous obligations remain unless specifically resolved for a named path.
- Next: signed recovery and reconciliation specification, independently anchored gate receipts, causal challenge binding, bounded retention, mandatory legacy exclusion and full end-to-end service fixture. Production locked; no real effects or publication.

## v0.12 — recovery and continuity

- 5 recovery state machine: implemented; 6 signed retirement: implemented; 7 independent witness: partial (offline component only); 8 causal ticket: implemented within reference, independent time unresolved; 9 fault/adversarial tests: 30 new + 167 inherited pass, 93 deferred; 10 all registers updated, predecessor retained. No production release.
- D12-1 alternative RecoveryGate API, no migration. D12-2 random gate ticket, exact approval binding, maximum 60s windows. D12-3 expiry-only signed retirement, atomic tombstones, 4096 cap. D12-4 offline witness exact consecutive signed revisions, no auto-rebaseline. D12-5 POSIX child exit fixtures; candidate-local choices only.
- V12-E01 offline witness not mandatory or independently deployed; V12-E02 joint rollback and dishonest signed checkpoints; V12-E03 retired pending can leave advanced judgment branch stranded; V12-E04 legacy adapter bypass/exclusion; V12-E05 ticket does not prove post-prepare causal order or independent time; V12-E06 4096 tombstone cap and full replay; V12-E07 93 inherited deferred, no new UID recovery fixture/power-loss testing; V12-E08 initial witness alias bug fixed and retested. All previous unresolved obligations retained.
- A retired gate transaction does not undo an advanced candidate judgment. A witness must observe every revision or refuse continuity. Preserve the original signed envelope before mutation; canonical deep copy fixed the initial aliasing defect.
- Next: mandatory independent online witness, crash-safe cross-domain transitions, reconcile abandoned judgment branches, exclude legacy paths, independently bound post-prepare evidence, full service tests and release review.

## v0.13 — online witness

- 11 mandatory witness: implemented and UID-tested; 12 cross-domain recovery: partial, exact signed reconciliation and quarantine tested but no witnessed prepare/exclusive recovery; 13 branch repair deferred; 14 legacy exclusion partial (witness-owned ledger, no host confinement); 15 adversarial validation 26 new + 197 inherited cases passed, 93 deferred; 16 all records updated and package integrity verified at packaging.
- D13-1 witness-owned authoritative mock-effect semantics, separate SQLite journal and Ed25519 key. D13-2 exact transition reconstruction against retained snapshots and original request; full history replay. D13-3 sequential local commit then witness advance; signed reconciliation within original approval window, never reset. D13-4 independent UID service using existing IPC, explicit provisioning. D13-5 4096 revisions and 64 KiB combined frame cap; full evidence retention. Candidate-local decisions, not permanent architecture.
- V13-E01 joint rollback remains demonstrated; V13-E02 abandoned judgment branch unresolved; V13-E03 interruption can strand expired/unavailable evidence, no witnessed prepare; V13-E04 ordinary valid advance still available to compromised gate UID, recovery path not exclusive; V13-E05 combined IPC may exceed bound after local mutation; V13-E06 shared verifier, no trusted external time/atomic deadline; V13-E07 full historical witness-row verification and compaction pending; V13-E08 host-wide legacy exclusion and external effects absent; V13-E09 93 cases deferred, partial topology fixture, fork warning; V13-E10 gate relays receipt body, untrusted consumer must directly verify witness signature. Earlier V12-E01 partially resolved for v0.13 interface only; V12-E02 dishonest signed state tested, joint rollback open.
- Independently recording signed data is insufficient; derive exact permitted successor from retained predecessor and evidence. A lost acknowledgement differs from a missing witness commit. Do not treat retirement as branch reversal. Evidence of a limit is not proof of prevention.
- Tranches 17–22 proposed: branch provenance and reconciliation; witnessed prepare with exact durable intent; bounded transport and retained evidence; independent external anchoring and full journal replay; attack/fault and complete regression validation; consolidate records.


## v0.14 tranches 17–22

17 partial archive only; 18 reference stage before protected effect; 19 reference exclusive signed decisions; 20 reference historical replay with optional prefix; 21 27 new tests passed; 22 records and packaging. No local synchronization or new UID topology.

27 new passing cases. 223 inherited passing cases in complete suites; 250 current, 343 cumulative historical count, 93 not fully rerun. Tail deletion demonstration retained; optional pin detects missing prefix. Test fixture creates candidate state before witness stage.

Candidate-local decisions: separate API, Operator signature for every commit/abort/archive, exact journal head and proposal digest, one pending proposal, 4096 entries / 2 MiB entry / 32 MiB total; reuse v0.13 transition predicate. No permanent design or production approval inferred.


## v0.15 tranches 23–28

23 authenticated separate journal/anchor UID service (tested); 24 mandatory exact checkpoint and receipt verification (implemented); 25 branch resumption (deferred); 26 local/anchor coordination (partial; quarantine, no repair); 27 25 new and 266 inherited passing cases (77 older deferred); 28 all current registers updated, predecessor snapshot retained.

D15-1 full duplicated journal under separate anchor UID and Ed25519 key, public-only journal verifier. D15-2 exact pinned genesis and exact next entry, validate both entry timestamp and current anchor time. D15-3 single service instance wrapper, local append followed by anchor append, no auto-repair. D15-4 nonce-bound anchor receipts, existing 64 KiB IPC with conservative 2 KiB envelope margin. These are candidate-local proposals, not permanent Operator-approved design.

| ID | State | Description |
|---|---|---|
| V15-E01 | Open | Joint journal/anchor rollback still accepted; off-host independent anchor needed. |
| V15-E02 | Open | Local journal may advance before anchor; mismatch quarantines without recovery API. |
| V15-E03 | Open | Archived judgment branches remain non-resumable. |
| V15-E04 | Open | Shared verifier and clock; anchor does not persist independent acceptance timestamp high-water mark. |
| V15-E05 | Open | 64 KiB IPC and full replay limits; combined response may exceed frame after commit; retention unresolved. |
| V15-E06 | Partial | Separate journal/anchor UID test covers challenge stage/commit and receipt; entire end-to-end topology and power loss untested. |
| V15-E07 | Open | 77 inherited cases not rerun (isolated, anchored, trust). |
| V15-E08 | Open | Legacy paths not universally confined; direct journal writes are not anchored effects. |
| V15-E09 | Corrected | Initial UID fixture omitted helper methods; early peer rejection caused broken pipe in test client. Test changed to receive rejection before sending; no service logic changed. |


## v0.16 — Exact-entry reconciliation

Tranches 29–34: formal branch resumption and off-host architecture specified only; resumption kernel deferred; exact-entry signed forward reconciliation implemented as alternate reference path. 24 new + 291 inherited tests passed; 392 cumulative; 77 deferred. Known single-anchor and joint rollback limitations. See current records, docs/reconciliation-v0.16.md and validation/coverage-v0.16.md. Production locked.

## v0.17 — Verified epoch continuation

35 ontology implemented; 36 observed durable identity carry-forward implemented; 37 signed checkpoint implemented; 38 writer exclusion partial (change detection only); 39 mock branch continuation implemented; 40 independent retained pin interface partial (no online service); 41 validation: 36 new + 392 inherited = 428 current completed-suite passes; 428 cumulative; 0 not fully revalidated. 42 all registers consolidated and predecessor preserved.

Candidate-local D17-1: exact v0.16 source pin, require aligned source stores and no active ticket or pending state. D17-2: restriction-only policy update; freeze contract/principal/admin/manifest; new deployment/judgment key. D17-3: conservative reserve per distinct observed uncommitted (tx, action digest). D17-4: signed continuation + signed exact successor commit; 32 MiB / 1000 effects / 65536 known identities; SQLite source locks. D17-5: mock-only ledger; no host-wide fencing or automatic reset. No permanent choices inferred.

V17-E01: multiple separately signed successors can consume the same candidate; no globally unique epoch reservation. V17-E02: previous writer can still advance legacy stores; successor blocks upon detection only. V17-E03: unanchored successor tail deletion demonstrated; trusted caller pin not independently authenticated. V17-E04: source dependence; unobserved legacy evidence/identities not reconstructible. V17-E05: source with any pending ticket/stage cannot resume, even expired; no generic branch repair. V17-E06: in-process reference, trusted configuration and clock; no OS domain for registry. V17-E07: bounded but repetitive full-history replay; retention/compaction pending. V17-E08: rejected or unsubmitted new candidates not durably consumed. V17-E09: initial missing sqlite3 fixture import corrected; expiry check strengthened. V17-E10: 36 new + 392 inherited = 428 current completed-suite passes; 428 cumulative; 0 not fully revalidated.


## v0.18 — Exclusive successor authority

43 implemented single-authority selection; 44 partial fencing only within ledger; 45 partial exact retained pin, independent deployment pending; 46 partial export and public-key replay dependent on source evidence; 47 repeated epochs and retirement deferred; 48 31 new + 260 inherited passed, 168 not fully rerun; 49 records consolidated and package integrity checked at packaging.

D18-1 one selection slot per authority DB; D18-2 Operator exact selection signature; D18-3 public selection-derived fence and exact retained receipt head; D18-4 public-key-only verification adapter reuses existing replay; D18-5 atomic record and receipt with 32 MiB bound. All candidate-local, not production commitments.

V18-E01 competing authority instances remain possible; V18-E02 previous writer not physically revoked; V18-E03 authority plus stale pin rollback; V18-E04 repeated epoch and candidate retirement deferred; V18-E05 source-dependent public export, near-limit overhead and replay cost; V18-E06 no OS-isolated new service or independent time; V18-E07 168 inherited cases not fully rerun; V18-E08 malformed/reference interface and host trust assumptions remain.


## v0.19 — tranche 55 cutoff

20 new + 291 inherited tests passed; 479 cumulative; 168 not rerun. Reference witness implemented with signed requests and exact prefix. Tranches 50–54 partial or deferred where noted; 55 consolidated. Construction frozen; production locked. See final-cutoff-v0.19.md and current records.
