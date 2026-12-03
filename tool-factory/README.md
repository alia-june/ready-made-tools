# Tool Factory

**Public research previews · PUB-A and PUB-B v0.1.0 · MIT for first-party material**

When a larger system disagrees with itself, it helps to have small parts you can inspect on their own. Tool Factory publishes nine Python interfaces for working with local data and structured language. You can turn a JSON value into repeatable bytes, find records that share a normalized spelling, or see what a phrase could mean to a command catalog before anything acts on it.

Start with **PUB-A** for data preparation. Start with **PUB-B** for grammar, graphs, or command proposals. These are separate source previews, not an installable factory or an end-to-end pipeline.

> [!WARNING]
> Use reviewed, finite local inputs in an isolated, unprivileged development environment. These previews do not provide a sandbox, authentication, or general CPU and memory limits. A checksum identifies bytes, a parse describes structure, and a proposal records a possible interpretation. None grants permission to execute.

## Choose a tool

### PUB-A: Standalone Data Primitives

| ID | Tool | Input → output |
| --- | --- | --- |
| 001-B | [Canonical JSON](pub-a/intake-001/canonical-json/canonical.py) | JSON text or supported Python values → a normalized value, canonical UTF-8 bytes, or a SHA-256 digest. |
| 005-A | [Lexical Normalization](pub-a/intake-005/lexical-primitives/lexicon_core/normalize.py) | Text → case-folded, whitespace-normalized text, an ASCII-oriented token set, or simple suffix reductions. |
| 005-B | [Spelling Collision Groups](pub-a/intake-005/lexical-primitives/lexicon_core/collisions.py) | Caller records → groups that share a normalized spelling, with references to the original records. |
| 005-C | [Morphology and Inflection Groups](pub-a/intake-005/lexical-primitives/lexicon_core/morphology.py) | Feature strings or caller records → parsed features or inflections grouped by lemma. |
| 005-E | [Definition Ranking](pub-a/intake-005/lexical-primitives/lexicon_core/synthesis.py) | Caller-supplied definitions → a heuristic ranking. No dictionary is supplied. |

[Read the PUB-A setup, qualification commands, and limitations.](pub-a/README.md)

### PUB-B: Restricted Lexical Research Utilities

| ID | Tool | Input → output |
| --- | --- | --- |
| 005-D | [Relation Traversal](pub-b/intake-005/lexical-primitives/lexicon_core/relations.py) | A start node and finite adjacency map → discovered nodes with depth, parent, and relation, plus a truncation flag. |
| 005-F | [Manual-Vocabulary Grammar Parser](pub-b/intake-005/grammar/grammar_parser.py) | Text and a manually supplied vocabulary → candidate parse trees. |
| 005-I | [Command Alias Resolver](pub-b/intake-005/file-cli/command_aliases.py) | A phrase and synthetic alias rules → candidate commands and arguments for review. |
| 005-J | [Session History and Proposal Helpers](pub-b/intake-005/file-cli/semantic_layers.py) | Prior choices or trusted fixture callbacks → local suggestions, reranked candidates, or validated proposals. |

[Read the PUB-B setup, qualification commands, and limitations.](pub-b/README.md)

## See the boundary in the output

These are expected results for small synthetic inputs, traced from the published source. In each example, the function is already imported from the linked module.

**PUB-A · Same data, same bytes.** The DWSK-CJ-1 profile sorts object keys and removes insignificant whitespace. The order of array items is preserved.

```pycon
>>> bytes_({"z": [2, 1], "a": "ink"})
b'{"a":"ink","z":[2,1]}'
>>> bytes_({"a": "ink", "z": [2, 1]})
b'{"a":"ink","z":[2,1]}'
```

DWSK-CJ-1 uses Unicode NFC and signed 64-bit integers, rejecting floats and keys that collide after normalization. It is not RFC 8785. Matching bytes or hashes say nothing about who supplied the data.

**PUB-B · Follow a relation and show where you stopped.** The preview returns the first node when the per-parent output quota is one.

```pycon
>>> graph = {"ink": [("pen", "used-with"), ("paper", "applied-to")]}
>>> result = traverse_relations("ink", graph, per_level_limit=1)
>>> [(n.node, n.depth, n.relation, n.parent) for n in result.nodes]
[('pen', 1, 'used-with', 'ink')]
>>> result.truncated
True
```

The output quota is not a cap on how many edges the traversal can inspect. Use finite, trusted graphs. Likewise, an alias match is a proposal only. PUB-B does not dispatch shell commands or file actions, and it does not qualify the optional WordNet or grammar CLI path.

## Verify before reusing

- **Keep the editions intact.** PUB-A's lexical modules share `normalize.py`. Keep the published directory layout if you want to reproduce the fixed qualification runs.
- **Check the exact files.** Each manifest lists byte counts and SHA-256 digests. Use it with a known revision; it checks identity, not authenticity. [PUB-A manifest](pub-a/MANIFEST.json) · [PUB-B manifest](pub-b/MANIFEST.json)
- **Read test results at their stated scope.** Both editions document Python 3.13.5 qualification. PUB-A lists 1,546, 8,232, and 4,108 checks across three runners. PUB-B lists 6,752 checks per mode, including nine observations of boundaries, not mitigations. These are finite fixture results, not production acceptance.
- **Review the security notes before running anything.** Qualification scripts load reviewed source; they do not isolate arbitrary code. No real command catalog, third-party lexical dataset, execution engine, or production trust authority is supplied. [PUB-A security](pub-a/SECURITY.md) · [PUB-B security](pub-b/SECURITY.md)

## Provenance and license

First-party source, tests, and documentation are offered under MIT. Development was AI-assisted. Preserve the edition's license and notices when reusing its files; PUB-A retains a historical notice without claiming it applies to the separate canonical JSON source.

| Edition | Records |
| --- | --- |
| PUB-A | [Provenance](pub-a/PROVENANCE.json) · [License](pub-a/LICENSE) · [Notice](pub-a/NOTICE) |
| PUB-B | [Provenance](pub-b/PROVENANCE.json) · [License](pub-b/LICENSE) · [Notice](pub-b/NOTICE) |
