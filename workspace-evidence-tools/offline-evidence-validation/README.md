# Offline evidence validation

**Data-only consistency checks · Python standard library**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-04.json)


Standalone standard-library Python research utility extracted from a Durable Workspace Kit validation harness. Operates exclusively on supplied values and transcript text; no file or network I/O, process creation, execution, or publication. Eleven original definitions retained.

## API and scope

- strict_json(text, code): parse JSON and refuse duplicate members and literal nonfinite constants.
- integer(value, expected, code), run_id(value): validate counters and run identifier spelling.
- units(text, expected, success), self_checks(text): check transcript row counts and summary consistency.
- runtime_report(value), snapshot_report(value, valid), probe(value): check the original harness report profiles.
- status_for(error): classify HarnessError codes.

Example: integer(3, expected=3) returns 3; integer(True) raises HarnessError. units("test_a ... ok\nRan 1 test\nOK\n", 1) returns a successful count report.

## Known limits and negative controls

Use trusted ordinary built-ins and locally supplied synthetic or otherwise authorized evidence. This is not a general schema validator, resource-bounded parser, authenticity check, canonical codec, or execution attestation. Unit and self-check transcript validation does not establish unique or expected test names. Self-checks are fixed at seven rows. The snapshot complete-fixture profile requires all three representation kinds, not general two-of-three recovery; the damaged profile uses None for absent quorum. The probe profile expects four processes, twelve generations and zero temporary files. Report validators return the caller's original mutable dictionary.

The preserved negative controls demonstrate that exponent overflow (1e400) yields infinity, repeated test names can pass, a Boolean expected count can pass units(), and unhashable quorum members may raise TypeError. These are known limitations, not corrected behaviors. Do not use this tool as the sole release gate or treat transcript agreement as proof of execution. Do not substitute the separate canonical codec silently.

## Tests and provenance

From this directory run `python -B -m unittest -v test_evidence_validation` and repeat with `-OB`. Prior source-bound qualification on Linux 6.18.64 x86_64, Python 3.13.5: 12/12 methods passed in each mode, zero skips, including explicit limitation demonstrations. No fresh execution during publication, independent attestation, or Windows qualification of this extraction is claimed.

See ../SOURCE-IDENTITIES-TRANCHE-04.json and ../LICENSE. No operational authority is conveyed.
