# PUB-A — Standalone data primitives

**Make local data repeatable, comparable and easier to inspect.**

[All sixteen interfaces](../../README.md) · [Original release README](../../pub-a/README.md) · [Edition TODO](TODO.md)

> [!NOTE]
> v0.1.0 public research preview. Reviewed finite inputs only. No production certification, execution authority or general isolation.

## Pick an interface

| ID | Source | What it returns | What it cannot establish |
| --- | --- | --- | --- |
| 001-B | [Canonical JSON](../../pub-a/intake-001/canonical-json/canonical.py) | Supported JSON/Python value → NFC/int64 canonical bytes and SHA-256 digest | Rejects duplicate keys and floats; not RFC 8785; no comprehensive resource limit. |
| 005-A | [Lexical normalization](../../pub-a/intake-005/lexical-primitives/lexicon_core/normalize.py) | Text → case-folded normalized spelling, ASCII-oriented tokens and heuristic roots | Not a multilingual parser; a heuristic root may be empty. |
| 005-B | [Collision grouping](../../pub-a/intake-005/lexical-primitives/lexicon_core/collisions.py) | Records → groups sharing normalized spelling | Blank terms omitted; records remain mutable aliases. |
| 005-C | [Morphology grouping](../../pub-a/intake-005/lexical-primitives/lexicon_core/morphology.py) | Feature strings and records → features and lemma groups | Case-sensitive grouping; possible null-to-text coercion. |
| 005-E | [Definition ranking](../../pub-a/intake-005/lexical-primitives/lexicon_core/synthesis.py) | Supplied candidate definitions → heuristic ranks and cues | Repeated definitions influence ranking; no dictionary or truth determination. |

## Read one example

```pycon
>>> bytes_({"z": [2, 1], "a": "ink"})
b'{"a":"ink","z":[2,1]}'
>>> bytes_({"a": "ink", "z": [2, 1]})
b'{"a":"ink","z":[2,1]}'
```

Here `bytes_` is already imported from the canonical JSON module. Changing object key order does not change the output; changing array order does. A digest can identify the result but cannot identify its author. The example is traced from the source and the existing guide, not a newly executed test.

## Keep two meanings attached to one spelling

Start in `tool-factory/pub-a/` with `intake-005/lexical-primitives` on the Python module path. Save this example as `demo.py` and run `python -B demo.py`. Both definitions are invented for this example.

```python
from lexicon_core.collisions import group_records
from lexicon_core.morphology import describe_features
from lexicon_core.synthesis import synthesize

rows = [
    {"term": "Ink", "source": "fixture-a", "definition": "fluid used in a pen"},
    {"term": " ink ", "source": "fixture-b", "definition": "dark pigment"},
]
group, = group_records(rows)
print(group.term, group.collision, group.sources)
for context in ("pen", "pigment"):
    ranked = synthesize(group.term, group.records, context).ranked
    print(context, [(row.source, row.score) for row in ranked])
print(describe_features("N;PL"))
```

Captured output from the isolated example:

```text
ink True ('fixture-a', 'fixture-b')
pen [('fixture-a', 17), ('fixture-b', 10)]
pigment [('fixture-b', 17), ('fixture-a', 10)]
('noun', 'plural')
```

The collision group preserves both rows and their source labels. With equal fixture weights, one overlapping context token adds seven points and changes which entry leads. The result is a ranking, not a decision to discard the other entry. `N;PL` illustrates a separate morphology utility: it labels supplied features; it does not infer them from a word. The group retains references to the input records, so keep those records stable while inspecting the result.

The example was run against the published source on Linux (Python 3.12). The edition's qualification scope and counts below are historical and were not rerun for this guide.

## Reproduce the edition

Recorded runtime: Python 3.13.5. Dependency profile: Python standard library. Review [security](../../pub-a/SECURITY.md) and [provenance](../../pub-a/PROVENANCE.json), then use the original release directory and [reproduction instructions](../../REPRODUCE.md). Do not run arbitrary inputs or substitute unrelated source files.

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_001b_only.py](../../pub-a/qualification/tests/pilot_001b_only.py) | 1,546 |
| [qualification/tests/pilot_005a.py](../../pub-a/qualification/tests/pilot_005a.py) | 8,232 |
| [qualification/tests/pilot_005bce.py](../../pub-a/qualification/tests/pilot_005bce.py) | 4,108 |

Total per normal or optimized execution: **13,886**. These are recorded checks, not a new execution or independent certification.

## Extend responsibly

Open [edition TODO](TODO.md) for prioritized acceptance criteria. Keep the release unchanged when trying an alternative. Version changed implementations, preserve the failing cases and repeat scoped verification. Document whether a boundary test shows a limitation or an actual mitigation.

[Manifest](../../pub-a/MANIFEST.json) · [License](../../pub-a/LICENSE) · [Notice](../../pub-a/NOTICE) · [All releases](../../RELEASES.md)
