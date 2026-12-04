# Tool Factory

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

**Small tools. Explicit contracts. Inspectable evidence.**

Four independently distributed Python research editions, sixteen selected interfaces, one practical principle: a useful component should say exactly what it does, how it was tested, and where its claims stop.

[Start here](README.md) · [Development TODO](TODO.md) · [Release ledger](RELEASES.md) · [Reproduction guide](REPRODUCE.md)

> [!IMPORTANT]
> **Public research previews — v0.1.0.** These are source collections, not an installable factory, sandbox, security certification, or production system. Use reviewed finite inputs and an externally isolated, unprivileged environment. No output grants authority.

## Start with the problem, not the architecture

| Edition | Use it when you want to… | Interfaces | Start |
| --- | --- | --- | --- |
| PUB-A — Standalone data primitives | Make local data repeatable, comparable and easier to inspect. | 5 | [Guide](guides/pub-a/README.md) · [Release](pub-a/README.md) |
| PUB-B — Restricted lexical research utilities | Explore structure and proposals without granting an action. | 4 | [Guide](guides/pub-b/README.md) · [Release](pub-b/README.md) |
| PUB-C — Mathematical utilities | Compute exact values and inspect numerical input contracts. | 4 | [Guide](guides/pub-c/README.md) · [Release](pub-c/README.md) |
| PUB-D — Restricted numerical assurance research | Evaluate what a local calculation or fingerprint actually establishes. | 3 | [Guide](guides/pub-d/README.md) · [Release](pub-d/README.md) |

## The sixteen interfaces

### PUB-A — Standalone data primitives

| ID | Interface | Input → output | Boundary |
| --- | --- | --- | --- |
| 001-B | [Canonical JSON](pub-a/intake-001/canonical-json/canonical.py) | Supported JSON/Python value → NFC/int64 canonical bytes and SHA-256 digest | Rejects duplicate keys and floats; not RFC 8785; no comprehensive resource limit. |
| 005-A | [Lexical normalization](pub-a/intake-005/lexical-primitives/lexicon_core/normalize.py) | Text → case-folded normalized spelling, ASCII-oriented tokens and heuristic roots | Not a multilingual parser; a heuristic root may be empty. |
| 005-B | [Collision grouping](pub-a/intake-005/lexical-primitives/lexicon_core/collisions.py) | Records → groups sharing normalized spelling | Blank terms omitted; records remain mutable aliases. |
| 005-C | [Morphology grouping](pub-a/intake-005/lexical-primitives/lexicon_core/morphology.py) | Feature strings and records → features and lemma groups | Case-sensitive grouping; possible null-to-text coercion. |
| 005-E | [Definition ranking](pub-a/intake-005/lexical-primitives/lexicon_core/synthesis.py) | Supplied candidate definitions → heuristic ranks and cues | Repeated definitions influence ranking; no dictionary or truth determination. |

### PUB-B — Restricted lexical research utilities

| ID | Interface | Input → output | Boundary |
| --- | --- | --- | --- |
| 005-D | [Relation traversal](pub-b/intake-005/lexical-primitives/lexicon_core/relations.py) | Start node and adjacency map → discovered nodes and truncation flag | Output quota is per parent; inspected edges are not bounded. |
| 005-F | [Manual-vocabulary grammar](pub-b/intake-005/grammar/grammar_parser.py) | Text → candidate parse trees within manual vocabulary profile | Optional WordNet and CLI paths not qualified. |
| 005-I | [Alias resolver](pub-b/intake-005/file-cli/command_aliases.py) | Phrase and catalog → candidate command and arguments | Synthetic catalogs only; resolution grants no execution permission. |
| 005-J | [Session history / proposal helpers](pub-b/intake-005/file-cli/semantic_layers.py) | History and trusted fixture callbacks → suggestions or validated proposals | Not a durable ledger; callback code is not sandboxed. |

### PUB-C — Mathematical utilities

| ID | Interface | Input → output | Boundary |
| --- | --- | --- | --- |
| 006-A | [Exact rational arithmetic](pub-c/intake-006/source/src/xosg_math_sc0/backends/exact.py) | Explicit supported request → rational result | Contract admission does not guarantee backend support. |
| 006-B | [Linear algebra and residuals](pub-c/intake-006/source/src/xosg_math_sc0/linalg.py) | Small exact systems and matrix inputs → arithmetic or residual diagnostics | Residual is maximum absolute entry, not induced infinity norm. |
| 006-C | [Rational and directed intervals](pub-c/intake-006/source/src/xosg_math_sc0/interval.py) | Supported interval inputs → rational/directed enclosures | Raw fraction coercion and strict interval-wire validation differ. |
| 006-J | [Operation contracts](pub-c/intake-006/source/src/xosg_math_sc0/contracts.py) | Computation request → validation or contract rejection | Estimates and input limits do not contain backend execution. |

### PUB-D — Restricted numerical assurance research

| ID | Interface | Input → output | Boundary |
| --- | --- | --- | --- |
| 006-D | [Numerical verification](pub-d/intake-006/source/src/xosg_math_sc0/verifier.py) | Request and result → bounded local check | Exact scalar operations and small solve/inverse; interval proof is scalar addition only. |
| 006-H | [Numerical evidence](pub-d/intake-006/source/src/xosg_math_sc0/numerical.py) | Request and mutable result → mathematical assessment metadata | Evidence can become stale; floating estimates are model-based. |
| 006-I | [Typed replay fingerprints](pub-d/intake-006/source/src/xosg_math_sc0/replay.py) | Typed request/result projection → SHA-256 digest | Unkeyed; excludes four result fields; no freshness or replay prevention. |

## A guided tour

The editions explore a sequence of questions. They are not an executable pipeline.

```mermaid
flowchart LR
  A["A · Data identity"] -. "research relationship" .-> B["B · Interpretation"]
  B -. "research relationship" .-> C["C · Computation"]
  C -. "research relationship" .-> D["D · Local evidence"]
```

- **Data:** two differently ordered objects may have the same canonical bytes; matching bytes are not authenticity.
- **Language:** an alias can describe a proposed command without authorizing execution.
- **Mathematics:** a request can satisfy a contract yet be unsupported by the selected backend.
- **Evidence:** an exact local check can establish a mathematical identity without establishing execution origin, freshness or permission.

## Reproduce the recorded scope

| Edition | Recorded checks per mode | Tested dependency profile |
| --- | --- | --- |
| [PUB-A](pub-a/README.md) | 13,886 | Python standard library |
| [PUB-B](pub-b/README.md) | 6,752 | Python standard library (selected profiles) |
| [PUB-C](pub-c/README.md) | 14,218 | Python + mpmath 1.3.0 |
| [PUB-D](pub-d/README.md) | 13,078 | Python + NumPy 2.3.5 + mpmath 1.3.0 |

Python 3.13.5 is the recorded qualification runtime. The counts are finite local fixture assertions, not independent proofs; PUB-D includes 4,302 shared interval checks. Some passing assertions deliberately reproduce a limitation. Do not sum the figures as a measure of safety. See [reproduction](REPRODUCE.md) and [release records](RELEASES.md).

## Read before reuse

- Preserve the original directory layouts: shared modules and fixed source pins matter.
- Review each release's security scope and notices. Source preview does not mean safe for untrusted inputs.
- A manifest is an inventory of expected bytes, not a trust anchor. Compare to a separately accepted revision.
- Choose a backend explicitly; do not turn lexical suggestions, numerical results or fingerprints into automatic action.
- See [TODO](TODO.md) for concrete open work. A publication milestone is not closure of a qualification obligation.

## License and provenance

First-party code, tests and documentation are MIT-licensed, with AI-assisted development disclosed. Existing notices remain intact. NumPy and mpmath are external dependencies, not bundled. PUB-A preserves a historical notice without asserting applicability to the separate canonical source. See each edition's [release ledger entry](RELEASES.md) for its license, provenance and security documents.
