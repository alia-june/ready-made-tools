# Tool Factory — development TODO

[Tool Factory](README.md) · [Reproduction](REPRODUCE.md) · [Release ledger](RELEASES.md)

**Research publication complete; engineering remains open.** This is a proposed public development backlog, not a production promotion plan or an assignment of work to named contributors.

## Status

- [x] Publish PUB-A: five standalone primitives.
- [x] Publish PUB-B: four restricted lexical utilities.
- [x] Publish PUB-C: four mathematical utilities.
- [x] Publish PUB-D: three restricted assurance interfaces.
- [x] Preserve original manifests, tested layouts, notices and known limitations.
- [x] Provide central navigation, per-edition companion guides and TODOs.

## P0 — Trust and safety boundaries

- [ ] TF-01 — Define independently anchored witness and trust contracts; acceptance: protected anchor, explicit trust assumptions, verification scope, revocation, rollback/freshness policy, failure states and non-authorizing output.
- [ ] TF-02 — Specify independent execution containment; acceptance: demonstrate externally enforced CPU, memory, filesystem and process limits before admitting untrusted execution.
- [ ] TF-03 — Preserve release identity; acceptance: verify each manifest against a pinned revision, reject missing/extra/changed files, record the exact tool and result. Do not replace historical records.

## P1 — Interface correctness and contract reconciliation

| Workstream | Next work | Details |
| --- | --- | --- |
| PUB-A | Define explicit input budgets for canonicalization; Clarify collision ownership | [Acceptance criteria](guides/pub-a/TODO.md) |
| PUB-B | Separate output quota from work budget; Clarify grammar completeness; Keep resolution distinct from authorization; Constrain proposal and history contracts | [Acceptance criteria](guides/pub-b/TODO.md) |
| PUB-C | Reconcile exponent admission; Separate strict wire and raw conversion; Resolve residual contract migration; Separate estimates from containment | [Acceptance criteria](guides/pub-c/TODO.md) |
| PUB-D | Bind assessment to a stable subject; Reconcile proof and diagnostic claims; Specify replay identity and migration; Reconcile replay and contract admission | [Acceptance criteria](guides/pub-d/TODO.md) |

- [ ] TF-04 — Reconcile proposed and historical contract profiles. Acceptance: explicitly version and adopt or reject migrations; preserve original failing witnesses and corresponding proposed expectations.
- [ ] TF-05 — Define a detached result/admission contract spanning compatible math and replay inputs. Acceptance: no silent coercion or automatic dispatch; incompatible values are explicit outcomes.
- [ ] TF-06 — Review public duplication and compatibility with the other ready-made utilities. Acceptance: identify shared behavior without conflating distinct APIs or replacing existing licenses.

## P2 — Reproducibility and usability

- [ ] TF-07 — Add independent Linux, Windows and macOS reproduction evidence with pinned dependency versions; record unsupported configurations and failures.
- [ ] TF-08 — Develop small, reviewed examples and expected outputs for each interface; keep examples separate from authority or integration claims.
- [ ] TF-09 — Expand finite boundary and negative controls; distinguish reproduced defects, accepted contract changes, and newly enforced mitigations.
- [ ] TF-10 — Review dependency update policy and third-party notices before changing pinned versions.
- [ ] TF-11 — Record public-safe changelogs and durable release receipts for every new candidate.

## Definition of done

A task closes only when its named acceptance condition is demonstrated and the evidence is recorded. Use distinct dispositions for not run, reproduced limitation, candidate pass, adopted contract and independent qualification. Research publication alone does not close a defect or authorize production. The outstanding private qualification campaign is tracked separately; this public backlog does not disclose private receipts or histories.
