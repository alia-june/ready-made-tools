# Workspace evidence tools

Four standalone standard-library Python research utilities from the Durable Workspace Kit development line. See the public [amorphous durable AI workspace](https://github.com/alia-june/xOSG-prototype/tree/main/amorphous-durable-ai-workspace) for the predecessor. This is a bounded source distribution, not an integrated recovery service.

| Directory | Interface | Purpose |
| --- | --- | --- |
| verified-byte-assembly | `verify_chunks` | Assemble supplied immutable byte chunks after length and SHA-256 verification. |
| manifest-record-admission | `admit_manifest`, `admit_record_keys` | Check already parsed snapshot descriptor shapes and reject exact or NFC-equivalent duplicate keys. |
| quorum-claim-assessment | `evaluate` | Assess agreement and dissent among caller-supplied representation claims. |
| contextual-evidence-assessment | `admit_context`, `assess` | Compare supplied contexts, output bytes and lifecycle/transport claims. |

## Boundaries

Use trusted ordinary Python built-ins and stable nonconcurrent inputs. Byte assembly accepts exact tuples of exact bytes, with a ceiling of 8 MiB assembled, 64 KiB per chunk and 1,024 chunks. The caller supplies a trusted expected digest and length. Admission handles already parsed data, not a parser or filesystem containment boundary; it cannot detect duplicate object members already collapsed by a parser. Record inputs are not comprehensively resource bounded. Quorum evaluates claims, not independently witnessed facts, and review holds do not confer authority. Context assessment has a combined output ceiling of 4,096 bytes and declared input maximum of 8 MiB; consistent fabricated or replayed claims can pass. No process observation or authentication is performed.

Admission descriptor order is (kind, filename, sha256, size); quorum expects (kind, filename, size, sha256). Do not connect them implicitly. No adapter is supplied. No filesystem acquisition, network access, automatic repair, actual recovery, journal replay, identity attestation or execution authorization is supplied. No parent runtime gate is lifted.

## Tests

Run from each individual tool directory, in separate invocations:

```sh
python -B -m unittest discover -v
python -OB -m unittest discover -v
```

Recorded qualification used Python 3.13.5 on Linux x86_64, isolated scratch directories in ordinary and optimized modes. Results per mode: byte assembly 6, admission 5, quorum 7, context 4. Total 22 per mode, 44 successful executions, zero skips. This is prior source-bound test evidence, not a fresh independent execution during publication. See SOURCE-IDENTITIES.json. Windows execution of these four extracted suites, independent trust assurance and production qualification are not claimed.

## License

The upstream MIT notice is preserved verbatim in LICENSE. Source and test bytes are unchanged from the qualified extraction. The parent kit and private operational records are not included.

## Additional research tools — tranche 02

- [Canonical data codec](canonical-data-codec/README.md): canonical JSON normalization, encoding and digest calculation.
- [Detached representation decoder](detached-representation-decoder/README.md): decode verified byte chunks in JSONL, XML or SQLite form; fixture writers are test-only.

Prior qualification: 13 tests per ordinary and optimized mode (26 successful executions), including 192 round-trip comparisons per mode. See [tranche 02 source identities](SOURCE-IDENTITIES-TRANCHE-02.json). These tools are additional to the original four above; the same no-authority boundary applies.

## Additional research tool — tranche 03

- [Linux object observation](linux-object-observation/README.md): fixed-name, directory-descriptor-relative metadata observation. No content reads or filesystem mutation by the runtime. Prior qualification: eight tests per ordinary and optimized mode (16 successful executions). See [tranche 03 source identities](SOURCE-IDENTITIES-TRANCHE-03.json). Linux only; metadata is not byte identity or authorization.

## Additional research tool — tranche 04

- [Offline evidence validation](offline-evidence-validation/README.md): caller-supplied report and test-transcript consistency checks. No I/O or execution. Prior qualification: 12 tests per ordinary and optimized mode (24 successful executions), including documented negative controls. See [tranche 04 source identities](SOURCE-IDENTITIES-TRANCHE-04.json). Not an independent attestation or a sole release gate.

## Additional research tools — tranche 05

- [Persistent obligation ledger](persistent-obligation-ledger/README.md): revision-checked synthetic obligation-state and history records in a dedicated caller-owned scratch SQLite database.
- [Ledger transaction glue](ledger-transaction-glue/README.md): optional guarded transaction adapter; prefer it over raw writes. Unlike preceding pure-data tools, these components intentionally mutate their own database tables. Never use shared or operational databases. No process actions or recovery authority.

Prior qualification: 12 tests per ordinary and optimized mode (24 successful executions). See [tranche 05 source identities](SOURCE-IDENTITIES-TRANCHE-05.json). No fresh publication rerun.
