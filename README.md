# Ready-made Tools

**Independent tools for data, computation, interpretation and evidence.**

Small, inspectable components with explicit inputs, reproducible examples, local tests and clear limits. Start with a task, choose the smallest applicable tool, read its contract, then decide what its result actually supports.

[Tool catalog](#tool-catalog) · [Start in five minutes](#start-in-five-minutes) · [Documentation map](guides/README.md) · [Worked examples](examples/README.md) · [Downloads](downloads/README.md) · [License](#licenses)

**Public discovery:** [Research directory](https://alia-june.github.io/research.html#ready-made-tools) · [Machine index](https://alia-june.github.io/machine.html) · [Component map](https://alia-june.github.io/repositories/ready-made-tools/index.json). Reference-only navigation; no execution or production authority.

> [!IMPORTANT]
> This repository distributes independently usable tools, source previews and experimental research. Publication is not production certification. Read each component's requirements, side effects, validation scope and license before reuse. Run experimental code in a disposable, unprivileged development environment with synthetic inputs.

## Tool catalog

| Collection | Use it when you need to… | Output and boundary |
| --- | --- | --- |
| [Discovery Verification Tools](discovery-verification-tools/README.md) | Check a captured discovery archive and evaluate offline policy predicates | Three read-only source modules; no extraction, live authentication or publication authority. |
| [Extracted Toolkit](#extracted-toolkit) | Compare file manifests and packed pixel regions or select a reproducible review sample | Three offline Python source previews with synthetic tests. |
| [Workspace Evidence Tools](workspace-evidence-tools/README.md) | Verify bytes, canonicalize data, decode snapshots, assess claims, inspect metadata or record modeled obligations | Ten Python tools and adapters; eight observation/data tools and two bounded scratch-database components. No actual recovery authority. |
| [Recovery Data Tools](recovery-data-tools/README.md) | Inspect or copy data and normalize diagnostics | Seven independent Python/C11 primitives. No full recovery runtime. |
| [Tool Factory](tool-factory/README.md) | Explore data identity, lexical structure, exact mathematics and numerical evidence | Sixteen selected interfaces across four research editions; not an installed factory. |
| [Image Data Transformation Tools](image-data-transformation-tools/README.md) | Convert images or create derivatives with constrained metadata | Local files, manifests and JSON receipts. Use separate output directories. |
| [Code-Lexigraph](code-lexigraph/README.md) | Trace a declared design into generated Python | Source, contract and trace; no generated-code execution. |
| [NLP Offline Interpreter](nlp-offline-interpreter/README.md) | Inspect text structure and unresolved interpretations | Local analysis proposals; no command dispatch. |
| [Lattice Image Data Adapter](lattice-image-data-adapter/README.md) | Prepare an image request for a separate interface | Request envelope and receipt; no image processing or transport. |
| [Offline Handshake Review](offline-handshake-review/README.md) | Review offline handshake, pin and signature consistency | Published v0.8.0 source kit; no live authentication or trusted identity. |
| [SF API Application](sf-api-application/README.md) | Examine synthetic evidence, checkpoint and allocation countermodels | Research previews P01–P05; no production authority. |
| [Ready-Made Mocks](ready-made-mocks/README.md) | Compare prose and guarded-rule policy specifications | Paper exercises, not active policies. |
| [Barrier Agentic Control](agentic-control/README.md) | Study historical agentic-control evidence | Frozen experimental records; do not deploy. |

## Start in five minutes

Choose one of these independent paths. None requires installing the entire repository.

### Verify supplied bytes (Python standard library)

From `workspace-evidence-tools/verified-byte-assembly/`:

```python
import hashlib
from verified_bytes import verify_chunks

expected = hashlib.sha256(b"abcd").hexdigest()
assert verify_chunks((b"ab", b"cd"), expected_size=4,
                     expected_sha256=expected) == b"abcd"
```

This synthetic example demonstrates length and digest agreement. In actual evidence work, obtain the expected digest independently; a matching hash is not source authentication. See [contract and tests](workspace-evidence-tools/verified-byte-assembly/README.md).

### Understand a shared reference

Two fields refer to the same list. Inspection reports the shared reference, JSON-value copy produces separate lists, and checked structural copy preserves sharing in a new graph.

```text
Inspection alias edges: 1
JSON copy shares branches: False
Structural copy shares branches: True
```

[Run the full copy-choice example](guides/recovery-copy-choices.md), including a cycle.

### Read a text or construction result

From `code-lexigraph/` run `python -B -m code_lexigraph examples/minimal.bundle.json`. It prints generated source and trace records without executing them. From `nlp-offline-interpreter/`, expose only `src/` on the module path and run the basic text example in its [how-to](nlp-offline-interpreter/HOW_TO.md). The standalone integration check is expected to exit 4; basic mode remains available.

[Five synthetic text recipes](examples/README.md) explain traces, refusals and unresolved interpretation.

### Create an image derivative

Start with the [one-image walkthrough](image-data-transformation-tools/README.md#worked-example-one-image-one-receipt) or [batch guide](image-data-transformation-tools/BATCH_WALKTHROUGH.md). Install the declared Pillow dependency only for the image package (`python -m pip install -r requirements.txt` from that package directory; declared Pillow range `>=10,<14`). Use fresh source and output fixtures, keep overwrite disabled for initial runs, and inspect the per-file manifest. Metadata minimization is not complete anonymization.

## Read results before acting

| Observation | What it establishes | What it does not establish |
| --- | --- | --- |
| Matching digest | Agreement with the supplied expected digest | Origin, authenticity or permission |
| Matching metadata | The observed object has the stated metadata | Byte identity, permanent path containment or authority |
| Matching quorum claim | Agreement among supplied claims | Independent witness or actual recovery eligibility |
| Passing transcript check | The supplied transcript satisfies the implemented checks | Actual execution or unique test identity |
| `CONVERTED` | A converter receipt; check new-write and skip counters | That every output was newly written |
| `PARTIAL` | Some batch work completed and some was refused | Automatic rollback |
| `PREPARED_CONTRACT_ONLY` | A request was wrapped | A processed image or live handoff |
| Successful modeled state transition | A permitted edge in the supplied model | Real-world resource ownership or release |

For more concrete examples, see each collection's own README. A tool's result must not silently authorize a different action.

## Extracted Toolkit

Use Python 3.13 or later. Each component accepts explicit caller inputs and works independently.

| Component | Task |
| --- | --- |
| [Artifact integrity](extracted-toolkit/artifact_integrity.py) | Build a manifest for selected files, detect drift, or preflight ZIP names and types with an optional digest. ZIP checks cover the directory metadata and leave member data unopened. |
| [Bitmap regions](extracted-toolkit/bitmap_regions.py) | Compare regions of already decoded, tightly packed pixel buffers. |
| [Review sampling](extracted-toolkit/review_sampling.py) | Select from caller-supplied strata and IDs. The rank scheme is versioned and applies to new samples. |

Run the synthetic fixtures from the repository root with `python -B -m unittest discover -s extracted-toolkit -v`. See the [component index](extracted-toolkit/collection.json) and the [upstream bitmap notice](extracted-toolkit/BITMAP-LICENSE).

## Evidence and reproduction

| Collection | Where to read the recorded scope |
| --- | --- |
| Discovery Verification Tools | [Historical integrated-suite evidence and limits](discovery-verification-tools/README.md#recorded-evidence) |
| Workspace Evidence Tools | [Five qualification tranches and source identities](workspace-evidence-tools/README.md#recorded-validation) |
| Recovery Data Tools | [Python and C11 verification](recovery-data-tools/README.md#verification) |
| Tool Factory | [Edition-specific reproduction](tool-factory/REPRODUCE.md) and [release ledger](tool-factory/RELEASES.md) |
| Image tools and adapter | [Image test commands](image-data-transformation-tools/README.md#test) and [adapter tests](lattice-image-data-adapter/README.md#test) |
| Handshake review | [Public v0.8.0 verification](offline-handshake-review/PUBLIC_VERIFICATION.md) |
| SF research | [Recorded synthetic checks](sf-api-application/README.md#what-the-recorded-checks-establish) |

Test counts are version-specific historical observations, not a repository-wide certification. Some passing assertions intentionally reproduce limitations. Do not sum overlapping counts as a measure of security. This documentation change does not claim a fresh runtime test campaign.

## Test your metal — Barrier Agentic Control

[Research overview](agentic-control/README.md) · [v0.19 how-to](agentic-control/HOWTO.md) · [R5 how-to](agentic-control/reductive-r5/HOWTO.md)

**Experimental research only. Do not deploy.** R5 and v0.19 are public research records, not production releases. Open rollback, cloning, transport-authentication and receipt-origin limitations remain. Historical R5 registers refer to four record types not included in the public checkout; missing links in those frozen indexes are not download locations.

## Browse and reuse

- [Complete documentation tree](guides/README.md): collection entry points, worked guides, every existing README and historical README variant.
- [Downloads](downloads/README.md): repository-hosted archive inventory and published source-distribution links.
- [Worked recipes](examples/README.md): use synthetic examples before real data.

Use the smallest applicable component. Preserve source and output separately, inspect receipts for personal paths or content before sharing, and document unresolved cases rather than fabricating positive evidence.

## Licenses

The root [MIT license](LICENSE) applies where indicated by the package. [Workspace Evidence Tools](workspace-evidence-tools/LICENSE) preserves its upstream MIT notice; [Recovery Data Tools](recovery-data-tools/LICENSE) retains its own notice. Imported [Code-Lexigraph](code-lexigraph/README.md#source-and-licenses) and [NLP Offline Interpreter](nlp-offline-interpreter/README.md#source-and-licenses) implementation files retain their MIT OR Apache-2.0 option. Tool Factory editions preserve their notices and external dependency terms. Do not infer broader rights for archives or research material from a repository-level license alone; consult each package's terms and notices.

Discovery Verification Tools is a source preview with no new license selection; see its [rights and reuse notice](discovery-verification-tools/NOTICE.md). Do not assume the root MIT notice grants reuse rights for these modules.
