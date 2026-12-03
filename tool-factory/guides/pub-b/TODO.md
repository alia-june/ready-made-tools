# PUB-B — TODO and acceptance criteria

[Guide](README.md) · [Original release](../../pub-b/README.md) · [Master TODO](../../TODO.md)

The 4 selected interfaces are published as research previews. The tasks below are proposed follow-on engineering work, not adopted contract changes or production commitments.

| ID | Priority | Open task | Acceptance evidence |
| --- | --- | --- | --- |
| B-01 | P1 | Separate output quota from work budget | Define a deterministic inspected-edge budget and an explicit exhaustion state; test repeated, cyclic and empty finite graphs. |
| B-02 | P1 | Clarify grammar completeness | Document manual vocabulary, tree limits and truncated alternatives; test ambiguous full-span cases and refusal behavior. |
| B-03 | P1 | Keep resolution distinct from authorization | Test synthetic alias matching, Unicode expansion and catalog boundary cases with no file or command dispatch. |
| B-04 | P1 | Constrain proposal and history contracts | Test mutation isolation and callback failure reporting; do not treat in-process callbacks as contained. |
| B-05 | P2 | Review optional integrations separately | Document excluded WordNet and CLI routes; require separate provenance, dependencies and qualification before expanding scope. |

## Completion checklist for a new candidate

- [ ] Record source version, dependency profile and explicit scope.
- [ ] Preserve historical expectations and show any proposed contract changes separately.
- [ ] Add negative and boundary tests with observed outcomes.
- [ ] Reproduce normal and optimized test modes from the exact distribution.
- [ ] Review notices, limitations and disclosure; update the new version's manifest.
- [ ] Obtain release clearance for the exact revised candidate.

No new qualification or implementation change is represented by this TODO.
