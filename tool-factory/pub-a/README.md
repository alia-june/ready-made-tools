# Standalone data primitives — PUB-A v0.1.0 research preview

**Research preview. MIT for first-party material. Not a production system or security certification.**

Five Python standard-library interfaces for trusted local input. Python 3.13.5 was the qualification runtime in the parent checkpoint; the exact projected archive was also tested on Python 3.13.5. No installer, generic dispatcher, external data, network service, or trust authority is included.

| ID | Source | Function |
|---|---|---|
| 001-B | `intake-001/canonical-json/canonical.py` | DWSK-CJ-1 canonical JSON encoding, strict duplicate-key rejection and SHA-256 digest |
| 005-A | `intake-005/lexical-primitives/lexicon_core/normalize.py` | Casefold, whitespace normalization, ASCII token sets, heuristic roots |
| 005-B | `.../collisions.py` | Group normalized spelling while preserving record references |
| 005-C | `.../morphology.py` | Parse features and group inflections |
| 005-E | `.../synthesis.py` | Heuristically rank caller-supplied definitions |

## Local reproduction

Review code before execution. From this directory, use the fixed runner scripts directly with Python in an isolated development environment:

```sh
python -I -B qualification/tests/pilot_001b_only.py
python -I -B qualification/tests/pilot_005a.py
python -I -B qualification/tests/pilot_005bce.py
```

Repeat with `-O` before the script path. Expected totals: 1,546, 8,232 and 4,108. The scripts load reviewed, hash-pinned Python code; they are not sandboxes. Do not use on arbitrary code or untrusted inputs. No external packages or datasets are needed. The lexical modules share `normalize.py` and are intended to remain together.

## Scope and known limitations

- Canonical JSON is a specific NFC/int64 profile, not RFC 8785; hash identity is not authenticity. It does not impose comprehensive byte/depth/node/time limits; malformed or oversized input may raise other exceptions.
- Normalization is ASCII-token-oriented, not a multilingual linguistic parser; suffix reduction may return empty roots.
- Collision grouping omits blank terms and retains mutable aliases to caller records.
- Morphology grouping is case-sensitive and can coerce null values to text.
- Ranking is heuristic, duplicates influence agreement, weights may be coerced, and pairwise comparison can be expensive. No dictionary data is supplied and no meaning is adjudicated.

No production authorization or security certification is asserted. See LICENSE and NOTICE. The historical notice is preserved without asserting its applicability to the separate canonical source. The Operator approved MIT for first-party source, tests and documentation. Development was AI-assisted. No third-party datasets are supplied; source names in ranking weights are labels, not bundled data. The release uses synthetic test fixtures.
