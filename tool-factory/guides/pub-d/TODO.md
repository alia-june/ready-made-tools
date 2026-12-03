# PUB-D — TODO and acceptance criteria

[Guide](README.md) · [Original release](../../pub-d/README.md) · [Master TODO](../../TODO.md)

The 3 selected interfaces are published as research previews. The tasks below are proposed follow-on engineering work, not adopted contract changes or production commitments.

| ID | Priority | Open task | Acceptance evidence |
| --- | --- | --- | --- |
| D-01 | P1 | Bind assessment to a stable subject | Design a detached evidence record or explicit revalidation rule; test post-assessment mutation and stale evidence rejection. |
| D-02 | P1 | Reconcile proof and diagnostic claims | Document supported modes and operations; preserve unverified outcomes for unsupported proof domains and distinguish residual tests from mathematical proof. |
| D-03 | P1 | Specify replay identity and migration | Declare included/excluded fields, version and size limits; test incompatible versions and distinguish projection equality from full identity. |
| D-04 | P1 | Reconcile replay and contract admission | Test the intersection of both limits; any proposed combined admission profile must remain opt-in until reviewed. |
| D-05 | P0 | Keep independent trust separate | Specify witness/anchor provenance, freshness, revocation and rollback checks without allowing mathematical results to grant authority. |

## Completion checklist for a new candidate

- [ ] Record source version, dependency profile and explicit scope.
- [ ] Preserve historical expectations and show any proposed contract changes separately.
- [ ] Add negative and boundary tests with observed outcomes.
- [ ] Reproduce normal and optimized test modes from the exact distribution.
- [ ] Review notices, limitations and disclosure; update the new version's manifest.
- [ ] Obtain release clearance for the exact revised candidate.

No new qualification or implementation change is represented by this TODO.
