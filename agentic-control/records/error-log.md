# Current error and obligation register

Earlier errors remain archived with version-qualified identifiers in the development ledger. The following groups reconcile status without overwriting historical IDs.

| ID | Status | Issue / next evidence |
|---|---|---|
| V11-E01 | Open, demonstrated | Joint gate/judgment rollback accepted; independent retained anchor required. |
| V11-E02 | Open | Legacy paths callable; no universal execution interceptor, no external effect authority. |
| V11-E03 | Open | Expired or inconsistent pending can permanently strand store; signed recovery design. |
| V11-E04 | Open | Signed timestamps do not prove causal ordering; gate challenge and trusted time absent. |
| V11-E05 | Open | Full replay, 64 KiB IPC cap, 32 MiB API bound; retention, quotas and replay tombstones pending. |
| V11-E06 | Open | Gate owner can replace its own history/effect ledger; independent attestation required. |
| V11-E07 | Partial | Separate gate UID tested; full separate judgment/sentinel/gate topology not exercised together. |
| V11-E08 | Open | Final clock sample precedes commit; exception faults only; new path process crash/power loss untested. |
| V11-E09 | Open | 93 inherited cases not rerun; no full cumulative validation claim. |
| V11-E10 | Open | Static config; key rotation, proof of possession, policy revision history. |
| V11-E11 | Open | Canonical schemas, resource alias resolution, independent external evidence, completion proof. |
| V11-E12 | Open | Public UI hard-coded semantic negatives, non-atomic staging; separate remediation. |
| V11-E13 | Open | License, release review, Windows deployment, dependency/build attestation. |
| V11-E14 | Partial | OS key ownership established in narrow UID fixture; host/root compromise and full confinement unaddressed. |
| V11-E15 | Open | Sentinel availability at finalization not independently established; no continuous supervision. |

No failed final test assertions in current runs. A known-limit test documents an accepted attack, not mitigation. Earlier open errors are not automatically closed by a new candidate.

## v0.12 update

V12-E01 offline witness not mandatory or independently deployed; V12-E02 joint rollback and dishonest signed checkpoints; V12-E03 retired pending can leave advanced judgment branch stranded; V12-E04 legacy adapter bypass/exclusion; V12-E05 ticket does not prove post-prepare causal order or independent time; V12-E06 4096 tombstone cap and full replay; V12-E07 93 inherited deferred, no new UID recovery fixture/power-loss testing; V12-E08 initial witness alias bug fixed and retested. All previous unresolved obligations retained.


## v0.13 update

V13-E01 joint rollback remains demonstrated; V13-E02 abandoned judgment branch unresolved; V13-E03 interruption can strand expired/unavailable evidence, no witnessed prepare; V13-E04 ordinary valid advance still available to compromised gate UID, recovery path not exclusive; V13-E05 combined IPC may exceed bound after local mutation; V13-E06 shared verifier, no trusted external time/atomic deadline; V13-E07 full historical witness-row verification and compaction pending; V13-E08 host-wide legacy exclusion and external effects absent; V13-E09 93 cases deferred, partial topology fixture, fork warning; V13-E10 gate relays receipt body, untrusted consumer must directly verify witness signature. Earlier V12-E01 partially resolved for v0.13 interface only; V12-E02 dishonest signed state tested, joint rollback open.


## v0.14 update

V14-E01: valid journal tail deletion without retained external head (demonstrated). V14-E02: alternate path not integrated with local gate. V14-E03: retired branch archive does not restore judgment. V14-E04: trusted role strings; no new OS service. V14-E05: shared verifier and clock trust. V14-E06: concurrent UID fixture interference and timeouts; judgment rerun passed, trust incomplete. V14-E07: limits block progress without retention. V14-E08: unsigned local head, no independent receipt client.


## v0.15 update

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


## v0.16 update

V16-E01: anchor rollback can masquerade as one-entry lead; joint rollback remains. V16-E02: expired or divergent entries remain blocked without repair. V16-E03: epoch carry-forward and branch resumption missing. V16-E04: reference role inputs and single-process lock; no new OS service or multiwriter fence. V16-E05: shared verifier/time and no off-host deployment. V16-E06: receipt/command aggregate retention and full replay cost. V16-E07: 77 inherited cases not rerun. V16-E08: initial fixture attribute collision corrected; combined inherited test command interrupted after completed domains; external_anchor rerun passed.

## v0.17 update

V17-E01: multiple separately signed successors can consume the same candidate; no globally unique epoch reservation. V17-E02: previous writer can still advance legacy stores; successor blocks upon detection only. V17-E03: unanchored successor tail deletion demonstrated; trusted caller pin not independently authenticated. V17-E04: source dependence; unobserved legacy evidence/identities not reconstructible. V17-E05: source with any pending ticket/stage cannot resume, even expired; no generic branch repair. V17-E06: in-process reference, trusted configuration and clock; no OS domain for registry. V17-E07: bounded but repetitive full-history replay; retention/compaction pending. V17-E08: rejected or unsubmitted new candidates not durably consumed. V17-E09: initial missing sqlite3 fixture import corrected; expiry check strengthened. V17-E10: 36 new + 392 inherited = 428 current completed-suite passes; 428 cumulative; 0 not fully revalidated.


## v0.18 update

V18-E01 competing authority instances remain possible; V18-E02 previous writer not physically revoked; V18-E03 authority plus stale pin rollback; V18-E04 repeated epoch and candidate retirement deferred; V18-E05 source-dependent public export, near-limit overhead and replay cost; V18-E06 no OS-isolated new service or independent time; V18-E07 168 inherited cases not fully rerun; V18-E08 malformed/reference interface and host trust assumptions remain.


## v0.19 — tranche 55 cutoff

V19-E01 joint authority/witness rollback demonstrated; E02 no OS-isolated v0.19 witness service; E03 duplicate independently provisioned witnesses/authorities not globally prevented; E04 legacy writes not physically revoked; E05 multi-epoch transition deferred; E06 independent time and source evidence unavailable; E07 168 inherited tests not rerun; E08 expired/multi-entry mismatches remain quarantined; E09 full bundle replay/storage limits; E10 release license/anonymization review pending; E11 wrapper has trusted in-process endpoint and key access, not an independently provisioned authenticated transport; E12 a valid stored receipt can be stale under joint rollback; E13 original source schema still missing.


## Tranche 55 post-freeze assurance supplement

H55-E01 HIGH OPEN: predecessor change after verification and before witness commit; signed selection/effect returned. H55-E02 HIGH OPEN: Operator and registry key aliasing accepted. Previous 168-test gap closed by full rerun, not by implementation changes.
