# Notes

- Project: Agentic Control; public v0.1 is a proposal-only browser drafting interface. Kernel v0.3–0.11 is a separate reference architecture, not integrated with that UI.
- Current v0.11: independently owned continuity ledger, durable prepare, one-step history validation, signed gate receipt, mock-only. All earlier code and tests retained unchanged.
- Gate owner and trusted provisioning remain trusted. No external effects or completion. Pending remains blocked on failed finalize.
- 167 currently passing assertions; 260 cumulative cases; 93 not rerun. Known-limit tests are not prevention. See coverage.
- Production locked. Original public release candidate unchanged. Publication and license unresolved.

## v0.12 update

v0.12: baseline verified; recovery.py alternative API adds signed retirement, causal ticket, offline witness. 197 current passes / 290 cumulative / 93 deferred. No external effects, production or publication.
