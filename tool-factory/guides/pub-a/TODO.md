# PUB-A — TODO and acceptance criteria

[Guide](README.md) · [Original release](../../pub-a/README.md) · [Master TODO](../../TODO.md)

The 5 selected interfaces are published as research previews. The tasks below are proposed follow-on engineering work, not adopted contract changes or production commitments.

| ID | Priority | Open task | Acceptance evidence |
| --- | --- | --- | --- |
| A-01 | P1 | Define explicit input budgets for canonicalization | Specify byte, depth, node and string limits; test limit−1, limit and limit+1 including malformed inputs. |
| A-02 | P1 | Clarify collision ownership | Choose and document alias-retaining versus detached-record semantics; test mutation before and after grouping. |
| A-03 | P2 | Make lexical coercion explicit | Publish a null/blank/Unicode test matrix and document accepted cases without silently changing compatibility. |
| A-04 | P2 | Bound ranking work and clarify duplicates | Measure finite input growth; define repeated-record policy and reject or disclose work beyond the selected profile. |
| A-05 | P2 | Improve canonical profile interoperability | Publish independent fixture vectors and distinguish DWSK-CJ-1 from other canonicalization profiles. |

## Completion checklist for a new candidate

- [ ] Record source version, dependency profile and explicit scope.
- [ ] Preserve historical expectations and show any proposed contract changes separately.
- [ ] Add negative and boundary tests with observed outcomes.
- [ ] Reproduce normal and optimized test modes from the exact distribution.
- [ ] Review notices, limitations and disclosure; update the new version's manifest.
- [ ] Obtain release clearance for the exact revised candidate.

No new qualification or implementation change is represented by this TODO.
