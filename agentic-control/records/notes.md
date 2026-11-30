# Notes

- Project: Agentic Control; public v0.1 is a proposal-only browser drafting interface. Kernel v0.3–0.11 is a separate reference architecture, not integrated with that UI.
- Current v0.11: independently owned continuity ledger, durable prepare, one-step history validation, signed gate receipt, mock-only. All earlier code and tests retained unchanged.
- Gate owner and trusted provisioning remain trusted. No external effects or completion. Pending remains blocked on failed finalize.
- 167 currently passing assertions; 260 cumulative cases; 93 not rerun. Known-limit tests are not prevention. See coverage.
- Production locked. Original public release candidate unchanged. Publication and license unresolved.

## v0.12 update

v0.12: baseline verified; recovery.py alternative API adds signed retirement, causal ticket, offline witness. 197 current passes / 290 cumulative / 93 deferred. No external effects, production or publication.


## v0.13 update

New witness owns v0.13 mock-effect receipts and independently derives successor state; direct supervisor retrieval is necessary when gate is untrusted. Local commit is only a candidate until witness acceptance. No external effects.


## v0.14 update

Alternate witness journal: durable stage, exact signed commit/abort, signed retired branch archive, reconstruction and optional prefix pin. Local candidate writes are not synchronized.


## v0.15 update

ExternalAnchor owns a complete independently replayed copy of accepted journal entries; AnchoredJournal requires exact head agreement before new mutation. Mock only; local state may lead anchor after a failure and is then quarantined. 25 new + 266 inherited = 291 current passes; 368 cumulative; 77 deferred.


## v0.16 update

Exact-entry signed reconciliation implemented in an alternate in-process anchor. Branch resumption and off-host trust architecture specified only. 24 new + 291 inherited = 315 current passes; 392 cumulative; 77 deferred.

## v0.17 update

Single-successor registry derives source carry-forward from exact matching signed v0.16 journal and anchor; retains original source evidence by reference and full new candidate bundles. Old writers not revoked. No external execution.


## v0.18 update

One provisioned authority selects one immutable successor and retains signed receipts after independent reconstruction. Prior writer can still mutate legacy stores; new boundary blocks on divergence.


## v0.19 — tranche 55 cutoff

Authenticated continuity witness stores a signed full bundle and enforces exact one-step extension; direct authority records are candidates only in v0.19. Construction stops at tranche 55.


## Tranche 55 post-freeze assurance supplement

Build verified; 479 frozen tests plus 14 hammer tests executed. Four finding tests reproduce two open control defects.
