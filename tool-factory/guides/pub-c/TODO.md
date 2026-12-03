# PUB-C — TODO and acceptance criteria

[Guide](README.md) · [Original release](../../pub-c/README.md) · [Master TODO](../../TODO.md)

The 4 selected interfaces are published as research previews. The tasks below are proposed follow-on engineering work, not adopted contract changes or production commitments.

| ID | Priority | Open task | Acceptance evidence |
| --- | --- | --- | --- |
| C-01 | P1 | Reconcile exponent admission | Choose one explicit representation contract and test integer, integral Fraction, rational string, nonintegral and oversized exponents across both admission and backend. |
| C-02 | P1 | Separate strict wire and raw conversion | Specify exact accepted types and field sets, rejecting ambiguous coercions at the declared strict boundary. |
| C-03 | P1 | Resolve residual contract migration | Retain historical expectations and proposed rejection semantics; obtain explicit adoption before claiming formal closure. |
| C-04 | P1 | Separate estimates from containment | Define the external CPU, allocation, time and process containment requirements before handling untrusted workloads. |
| C-05 | P2 | Extend directed enclosure tests | Add documented reference cases and dependency/version matrix; distinguish finite sampled checks from general proof. |

## Completion checklist for a new candidate

- [ ] Record source version, dependency profile and explicit scope.
- [ ] Preserve historical expectations and show any proposed contract changes separately.
- [ ] Add negative and boundary tests with observed outcomes.
- [ ] Reproduce normal and optimized test modes from the exact distribution.
- [ ] Review notices, limitations and disclosure; update the new version's manifest.
- [ ] Obtain release clearance for the exact revised candidate.

No new qualification or implementation change is represented by this TODO.
