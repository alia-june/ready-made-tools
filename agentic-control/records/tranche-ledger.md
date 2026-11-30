# Tranche ledger — v0.11

| Tranche | Output | Evidence | Status |
|---|---|---|---|
| 1 baseline audit | v0.10 integrity and scope review | SHA256SUMS verified | Complete |
| 2 construction | continuity.py, gate-owned mock state | implementation and specification | Complete |
| 3 validation | test_continuity.py, five current suite logs | 28 new + 139 inherited assertions passed | Complete for stated scope; 93 deferred |
| 4 consolidation | records/, README, development ledger, manifest | packaged documentation and checksums | Complete at package creation |

No production or publication clearance. Known-limit and untested properties remain open.

## v0.12 update

5 recovery state machine: implemented; 6 signed retirement: implemented; 7 independent witness: partial (offline component only); 8 causal ticket: implemented within reference, independent time unresolved; 9 fault/adversarial tests: 30 new + 167 inherited pass, 93 deferred; 10 all registers updated, predecessor retained. No production release.


## v0.13 update

11 mandatory witness: implemented and UID-tested; 12 cross-domain recovery: partial, exact signed reconciliation and quarantine tested but no witnessed prepare/exclusive recovery; 13 branch repair deferred; 14 legacy exclusion partial (witness-owned ledger, no host confinement); 15 adversarial validation 26 new + 197 inherited cases passed, 93 deferred; 16 all records updated and package integrity verified at packaging.


## v0.14 update

17 partial archive only; 18 reference stage before protected effect; 19 reference exclusive signed decisions; 20 reference historical replay with optional prefix; 21 27 new tests passed; 22 records and packaging. No local synchronization or new UID topology.


## v0.15 update

23 authenticated separate journal/anchor UID service (tested); 24 mandatory exact checkpoint and receipt verification (implemented); 25 branch resumption (deferred); 26 local/anchor coordination (partial; quarantine, no repair); 27 25 new and 266 inherited passing cases (77 older deferred); 28 all current registers updated, predecessor snapshot retained.


## v0.16 update

29 resumption semantics specified; 30 resumption kernel deferred; 31 exact-entry reconciliation implemented in-process; 32 off-host trust architecture specified only; 33 315 completed-suite passes including 24 new; 34 records consolidated.

## v0.17 update

35 ontology implemented; 36 observed durable identity carry-forward implemented; 37 signed checkpoint implemented; 38 writer exclusion partial (change detection only); 39 mock branch continuation implemented; 40 independent retained pin interface partial (no online service); 41 validation: 36 new + 392 inherited = 428 current completed-suite passes; 428 cumulative; 0 not fully revalidated. 42 all registers consolidated and predecessor preserved.


## v0.18 update

43 implemented single-authority selection; 44 partial fencing only within ledger; 45 partial exact retained pin, independent deployment pending; 46 partial export and public-key replay dependent on source evidence; 47 repeated epochs and retirement deferred; 48 31 new + 260 inherited passed, 168 not fully rerun; 49 records consolidated and package integrity checked at packaging.


## v0.19 — tranche 55 cutoff

50 authenticated reference request/reply implemented, actual service deployment deferred; 51 mandatory witness on new boundary implemented in-process; 52 pinned authority per witness store, global uniqueness unresolved; 53 exact fence and witnessed ledger, physical revocation unresolved; 54 repeated epochs deferred; 55 completed-suite validation and all-record consolidation, construction frozen.


## Tranche 55 post-freeze assurance supplement

Tranche 55 assurance supplement, not tranche 56. 479 inherited tests completed; 14 new assurance tests (4 finding reproductions).
