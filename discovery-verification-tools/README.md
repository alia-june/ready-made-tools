# Discovery Verification Tools

**Read-only source preview · Python standard library · Discovery Validator v0.8.0 lineage**

[Repository home](../README.md) · [Documentation map](../guides/README.md) · [Source identities](SOURCE-IDENTITIES.json) · [Rights and reuse](NOTICE.md)

Three unchanged verifier modules examine captured discovery evidence without acquiring it, extracting archives, executing payloads or mutating repositories. Use them with reviewed, authorized local inputs.

| Module | Interface | What it checks |
| --- | --- | --- |
| [Archive verifier](archive_verifier.py) | verify(filename, *, owner, destination, history_pin, tip, record_pin, archive_pin=None) | Restricted stored ZIP structure, exact member coverage, commitment record, journal, baseline and inventory consistency |
| [Policy verifier](policy_verifier.py) | evaluate(files, owner) | Discovery predicates over a supplied in-memory mapping of relative paths to bytes |
| [Policy archive adapter](policy_archive_adapter.py) | verify(filename, **pins) | Composition: archive verification, digest-bound second read and policy assessment against the recorded status/source count |

These are source components, not an installed package, live crawler, publication service or independent trust witness.

## Start with the archive profile

The verifier deliberately accepts a narrow stored, single-disk ZIP commitment profile. Compression, encryption, extra fields, comments, data descriptors, ZIP64, duplicate and case-colliding paths, symlink-mode entries, hidden gaps and extra bytes are outside that profile. It checks CRC32 and SHA-256, canonical manifest order and exact coverage. It does not extract any member.

From this directory inspect the CLI:

```sh
python -B archive_verifier.py --help
python -B policy_archive_adapter.py --help
```

To inspect an authorized evidence archive, supply the expected original absolute commitment destination and independently retained pins (substitute real values for the placeholders):

```sh
python -B archive_verifier.py inspected-copy.zip \
  --owner example --destination /original/committed.zip \
  --history-sha256 HISTORY_DIGEST --expected-tip JOURNAL_TIP \
  --record-sha256 RECORD_DIGEST --archive-sha256 ARCHIVE_DIGEST
```

The final archive pin is optional; the receipt explicitly records whether it was checked. The other three pins are mandatory. The destination is an expected record field, not a location to write. A successful receipt does not rerun the discovery predicates. Run the adapter with the same arguments if policy re-evaluation is required. The adapter checks the second read against the first archive digest, not independent administrative custody.

## Evaluate supplied policy evidence

```python
from policy_verifier import evaluate

result = evaluate({}, "example")
print(result["status"])
print(result["authority"])
```

Illustrative expected output: UNRESOLVED, then NONE_CONFERRED. This empty mapping intentionally lacks required evidence. A complete mapping includes inventory.json, history.json, http.json, captured site navigation and pages under site/, source bytes under sources/, and captured response bodies under http/. The evaluator checks reference-only authority constraints, page sequence, pointer integrity, catalog and inventory coverage, source bytes and revision pins, lexical README return routes, baseline preservation and HTTP status/body agreement. It neither retrieves nor authenticates those captures.

## Understand the result

| Result | Meaning | Not established |
| --- | --- | --- |
| ARCHIVE_CONSISTENT (exit 0) | Restricted archive and recorded evidence structure agree | Fresh discovery policy PASS or authentic witness |
| POLICY_CONSISTENT (adapter exit 0) | Independently implemented policy predicates pass and status/source count match original claim | Complete finding equivalence, external truth, publication permission |
| FAIL (exit 1) | Refused or contradictory evidence | Authority to repair or retry |
| UNRESOLVED (exit 2 for CLI) | Missing evidence or read failure in the relevant interface | Permission to proceed |

The standalone policy evaluator returns PASS, FAIL or UNRESOLVED in a dictionary. Missing evidence can be classified differently by the older baseline; both FAIL and UNRESOLVED are non-success. Fully rehashed false evidence can pass structural verification with new synthetic pins. The policy adapter rejects selected contradictory HTTP captures, but it cannot establish the truth of mutually consistent fabricated evidence.

## Resource and privacy boundaries

Archive CLI: POSIX no-follow/nonblocking regular-file read; trusted parent directory required. Maximum archive 400 MiB, corpus 384 MiB, 10,002 members, 10,003 path nodes, 8 MiB ordinary member, 64 MiB journal and 50,000 journal records. Path limits: 4,096 UTF-8 bytes, 255 bytes per component and 128 components. The archive is read into memory; additional parsing and adapter reread allocations are not bounded by a proven RAM or time ceiling.

Policy: 8 MiB per captured file, 8,192-byte compact pointer ceiling, proposed 50,000 navigation work units and depth 128. Use stable, trusted mapping inputs and immutable bytes or read-only views. These limits are not a hostile-input sandbox. No Windows, concurrent-hostile-filesystem or power-loss qualification is claimed.

Receipts can echo supplied owner, original absolute destination, source/subject paths and OS error text. Review and redact real operational receipts before sharing. No actual personal records, live captures, historical journals, source archive or collection credentials are distributed here.

## Recorded evidence

The original v0.8.0 Linux/Python 3.13.5 regression record shows 283/283 methods passing per ordinary and optimized mode. Within those logs, 39 archive methods and 40 policy/composition methods passed in each mode (158 method executions across the two modes). These are historical integrated-suite results, not new standalone test execution or independent certification. The original tests depend on the larger commitment/collection framework and are not included here. No tests or fixtures are claimed shipped, and no new runtime run is claimed. See [source identities](SOURCE-IDENTITIES.json).

## Rights and scope

This source preview is published for inspection. The source staging record explicitly made no license grant; this publication does not select a new license for these modules. See [NOTICE](NOTICE.md). No parent runtime or production gate is lifted.
