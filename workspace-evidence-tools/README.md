# Workspace Evidence Tools

**Ten independent research tools and adapters · Python · MIT**

Verify supplied bytes, inspect data and evidence, decode detached representations, and maintain a small revision-checked model of obligations. This collection is derived from the public [Durable Workspace Kit predecessor](https://github.com/alia-june/xOSG-prototype/tree/main/amorphous-durable-ai-workspace). It is a source distribution, not an integrated recovery service.

[Repository home](../README.md) · [Documentation map](../guides/README.md) · [Recorded validation](#recorded-validation) · [MIT notice](LICENSE)

## Choose the smallest tool

| Tool | Interface | Input → output | Side-effect scope |
| --- | --- | --- | --- |
| [Verified byte assembly](verified-byte-assembly/README.md) | `verify_chunks` | Chunks + expected length/digest → immutable bytes or refusal | Data only |
| [Manifest and record admission](manifest-record-admission/README.md) | `admit_manifest`, `admit_record_keys` | Parsed metadata/records → descriptors or count | Data only |
| [Quorum claim assessment](quorum-claim-assessment/README.md) | `evaluate` | Supplied representation claims → agreement, dissent, review holds | Data only |
| [Contextual evidence assessment](contextual-evidence-assessment/README.md) | `admit_context`, `assess` | Supplied contexts and outputs → consistency assessment | Data only |
| [Canonical data codec](canonical-data-codec/README.md) | `normalize`, `dumps`, `bytes_`, `sha256`, `loads` | Supported data → normalized value, bytes or digest | Data only |
| [Detached representation decoder](detached-representation-decoder/README.md) | `dwsk009.detached.decode` | Verified JSONL/XML/SQLite bytes → normalized bundle | In-memory parsing; fixture writers test-only |
| [Linux object observation](linux-object-observation/README.md) | `observe` | Directory descriptor + name/size → metadata observation | Read-only filesystem metadata |
| [Offline evidence validation](offline-evidence-validation/README.md) | `units`, `strict_json`, report validators | Text or report → consistency check | Data only |
| [Persistent obligation ledger](persistent-obligation-ledger/README.md) | `initialize`, `begin`, `advance`, `pending` | Supplied state claims → revision-checked history | Dedicated scratch SQLite writes |
| [Ledger transaction glue](ledger-transaction-glue/README.md) | Same four ledger operations | Admitted SQLite connection + operation → guarded transaction | Dedicated scratch SQLite writes |

These are independent source components, not stages that can be wired together automatically. There is no installer or shared dispatcher. Python standard library only; the transaction adapter requires the Python 3.12+ SQLite autocommit API. The object probe requires Linux capabilities; the decoder requires SQLite deserialize support for its SQLite mode.

## A practical reading order

```mermaid
flowchart TD
  A["Already acquired bytes"] --> B["Verify length and digest"]
  B -. "separate reviewed contract" .-> C["Decode representation"]
  D["Supplied data or metadata"] --> E["Normalize or admit"]
  F["Supplied claims"] --> G["Assess agreement or context"]
  H["Supplied test transcript"] --> I["Check consistency"]
  J["Owned scratch database"] --> K["Record modeled obligations"]
```

The arrows describe conceptual relationships, not an executable pipeline. A match, pass, admitted record or stored state cannot authorize another operation.

### Start with one synthetic example

From `verified-byte-assembly/`, run Python with this sample:

```python
import hashlib
from verified_bytes import verify_chunks

data = b"abcd"
result = verify_chunks((b"ab", b"cd"), expected_size=len(data),
                       expected_sha256=hashlib.sha256(data).hexdigest())
print(result)
```

Illustrative expected output: `b'abcd'`. For real evidence, the expected digest must come from a separately accepted source; computing both sides from suspect data establishes no independent provenance.

## What success means

| Result | Interpretation | Still unresolved |
| --- | --- | --- |
| Byte verification returned bytes | Length and digest agree | Source identity and acquisition authorization |
| Descriptor admission returned tuples | Parsed shape meets proposed checks | Actual filesystem objects and parser-collapsed fields |
| MATCHING_QUORUM_CLAIM | Eligible caller claims agree | Independent observation, actual recovery eligibility |
| CLAIM_CONSISTENT | Supplied context and outputs agree | Worker identity, freshness and actual execution |
| METADATA_MATCH | Observed metadata meets checks | Same-size mutation, byte identity, future pathname safety |
| Successful transcript check | Supplied report satisfies selected checks | Unique test identities, actual execution and authenticity |
| RESOURCES_RELEASED in a ledger | Caller-supplied model reaches terminal state | Real process or resource release |

## Composition and safe use

- Use trusted ordinary built-ins and stable, nonconcurrent inputs. Resource ceilings vary; native parser work, acquisition, total memory and hostile-input containment are not comprehensively bounded.
- Admission descriptor order is (kind, filename, sha256, size); quorum expects (kind, filename, size, sha256). No adapter is supplied here. Do not connect them implicitly.
- The object probe reports local device/inode metadata, not byte identity. Do not publish live observations by default.
- Decoder fixture writers can overwrite explicitly supplied paths. Use only in owned temporary fixtures; never apply them to operational data.
- The raw ledger assumes exclusive ownership, legacy transaction control and no active transaction. Prefer the guarded adapter, which refuses unsupported modes and active transactions. Use only a new dedicated scratch database; neither proves ownership or schema integrity.
- No module provides acquisition authority, actual recovery, process termination, identity attestation, network dispatch or permission to execute. No parent runtime gate is lifted.

## Recorded validation

Run each suite from its own directory, using the command in that tool's README. Do not run all suites in one shared import namespace.

| Tranche | Published scope | Ordinary | Optimized | Source identity record |
| --- | --- | ---: | ---: | --- |
| 01 | Four evidence utilities | 22 | 22 | [Pinned source/test identities](SOURCE-IDENTITIES.json) |
| 02 | Codec and detached decoder | 13 | 13 | [Tranche 02](SOURCE-IDENTITIES-TRANCHE-02.json) |
| 03 | Linux object observation only | 8 | 8 | [Tranche 03](SOURCE-IDENTITIES-TRANCHE-03.json) |
| 04 | Offline evidence validation | 12 | 12 | [Tranche 04](SOURCE-IDENTITIES-TRANCHE-04.json) |
| 05 | Scratch obligation ledger and adapter | 12 | 12 | [Tranche 05](SOURCE-IDENTITIES-TRANCHE-05.json) |
| **Total** | **Ten public tools/adapters** | **67** | **67** | **134 historical successful method executions** |

Recorded qualification: Linux x86_64, Python 3.13.5, isolated ordinary and optimized interpreter modes; SQLite 3.46.1 for relevant suites. Zero skips in these recorded runs. Tranche 02 includes 192 round-trip comparisons per mode, and tranche 05 includes 49 transition-pair fixtures. These are prior source-bound observations, not a fresh test campaign, independent review, Windows qualification or production assurance. Passing negative controls deliberately reproduce some limitations. Repeated modes and generated cases are not unique independent experiments.

## License and provenance

The upstream [MIT notice](LICENSE) is retained verbatim. The source identities identify the original qualified source/test bytes; documentation may evolve independently. The parent workspace kit, private operational records, historical research archives and process-control components are outside this distribution.
