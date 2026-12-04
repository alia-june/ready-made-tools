# PUB-B — Restricted lexical research utilities

**Explore structure and proposals without granting an action.**

[All sixteen interfaces](../../README.md) · [Original release README](../../pub-b/README.md) · [Edition TODO](TODO.md)

> [!NOTE]
> v0.1.0 public research preview. Reviewed finite inputs only. No production certification, execution authority or general isolation.

## Pick an interface

| ID | Source | What it returns | What it cannot establish |
| --- | --- | --- | --- |
| 005-D | [Relation traversal](../../pub-b/intake-005/lexical-primitives/lexicon_core/relations.py) | Start node and adjacency map → discovered nodes and truncation flag | Output quota is per parent; inspected edges are not bounded. |
| 005-F | [Manual-vocabulary grammar](../../pub-b/intake-005/grammar/grammar_parser.py) | Text → candidate parse trees within manual vocabulary profile | Optional WordNet and CLI paths not qualified. |
| 005-I | [Alias resolver](../../pub-b/intake-005/file-cli/command_aliases.py) | Phrase and catalog → candidate command and arguments | Synthetic catalogs only; resolution grants no execution permission. |
| 005-J | [Session history / proposal helpers](../../pub-b/intake-005/file-cli/semantic_layers.py) | History and trusted fixture callbacks → suggestions or validated proposals | Not a durable ledger; callback code is not sandboxed. |

## Read one example

```pycon
>>> graph = {"ink": [("pen", "used-with"), ("paper", "applied-to")]}
>>> result = traverse_relations("ink", graph, per_level_limit=1)
>>> [(n.node, n.depth, n.relation, n.parent) for n in result.nodes]
[('pen', 1, 'used-with', 'ink')]
>>> result.truncated
True
```

Here `traverse_relations` is already imported from the relation module. The returned quota constrains discovered output, not total inspected work. This expected result is traced from the existing guide, not a newly executed test.

## Distinguish a short traversal from a complete one

Start in `tool-factory/pub-b/` with `intake-005/lexical-primitives` on the Python module path. Save and run this as `demo.py` with `python -B demo.py`. The fixture has two outgoing edges from `ink` and one edge back to it from `pen`.

```python
from lexicon_core.relations import traverse_relations

graph = {
    "ink": [("pen", "used-with"), ("paper", "applied-to")],
    "pen": [("ink", "contains")],
}
for limit in (1, 2):
    result = traverse_relations("ink", graph, per_level_limit=limit)
    print(limit, [(n.node, n.depth, n.parent) for n in result.nodes],
          result.truncated)
```

Captured output from the isolated example:

```text
1 [('pen', 1, 'ink')] True
2 [('pen', 1, 'ink'), ('paper', 1, 'ink')] False
```

With a per-parent allowance of one, only `pen` is emitted and `truncated` is true. With two, both neighbors are emitted; the edge back to the already visited root adds no new row. `truncated: False` here describes this search under this configuration, not completeness of the lexicon. A limit on emitted neighbors is not a time or input-size bound. For the other edition interfaces, keep candidate parses, alias proposals, and session suggestions separate from authorization.

The example was run against the published source on Linux (Python 3.12). The edition's qualification scope and counts below are historical and were not rerun for this guide.

## Reproduce the edition

Recorded runtime: Python 3.13.5. Dependency profile: Python standard library (selected profiles). Review [security](../../pub-b/SECURITY.md) and [provenance](../../pub-b/PROVENANCE.json), then use the original release directory and [reproduction instructions](../../REPRODUCE.md). Do not run arbitrary inputs or substitute unrelated source files.

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_005d_only.py](../../pub-b/qualification/tests/pilot_005d_only.py) | 1,033 |
| [qualification/tests/pilot_005f_manual.py](../../pub-b/qualification/tests/pilot_005f_manual.py) | 3,109 |
| [qualification/tests/pilot_005ij.py](../../pub-b/qualification/tests/pilot_005ij.py) | 2,601 |
| [qualification/tests/test_preview_boundary.py](../../pub-b/qualification/tests/test_preview_boundary.py) | 9 (boundary observations) |

Total per normal or optimized execution: **6,752**. These are recorded checks, not a new execution or independent certification.

## Extend responsibly

Open [edition TODO](TODO.md) for prioritized acceptance criteria. Keep the release unchanged when trying an alternative. Version changed implementations, preserve the failing cases and repeat scoped verification. Document whether a boundary test shows a limitation or an actual mitigation.

[Manifest](../../pub-b/MANIFEST.json) · [License](../../pub-b/LICENSE) · [Notice](../../pub-b/NOTICE) · [All releases](../../RELEASES.md)
