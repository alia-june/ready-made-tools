# Ready-made Tools

**Public discovery:** [Research directory](https://alia-june.github.io/research.html#ready-made-tools) · [Machine index](https://alia-june.github.io/machine.html) · [Component map](https://alia-june.github.io/repositories/ready-made-tools/index.json). Reference-only navigation; no execution or production authority.

## Choose by task

| If you want to… | Start here | Status |
| --- | --- | --- |
| Convert a batch of images or make copies with less metadata | [Image Data Transformation Tools](image-data-transformation-tools/README.md) | Local tools; separate output files |
| Examine how a declared bundle becomes Python, or inspect how a short text is parsed | [Code-Lexigraph](code-lexigraph/README.md) · [NLP Offline Interpreter](nlp-offline-interpreter/README.md) | Source kits; neither runs generated code or commands |
| Inspect or copy a data structure with a standalone utility | [Recovery Data Tools](recovery-data-tools/README.md) · [Inspect vs. copy walkthrough](guides/recovery-copy-choices.md) | Seven MIT source previews, tested on Linux; not a recovery runtime |
| Inspect sixteen independently packaged research interfaces for data, language, mathematics and numerical evidence | [Tool Factory](tool-factory/README.md) | Four MIT first-party source previews; not a production runtime |
| Understand what the offline handshake experiment checks | [Offline Handshake Review](offline-handshake-review/README.md) | Experimental documentation; no live authentication or authority |
| Explore what synthetic evidence can and cannot establish | [SF API Application](sf-api-application/README.md) | Research preview; production locked |
| Validate and package an image request for Lattice | [Lattice Image Data Adapter](lattice-image-data-adapter/README.md) | Runnable offline Python program; does not process images |

Experimental agent-control research is described below. **Do not deploy it.**

## Test your metal — Barrier Agentic Control

Research toward a **closed, secure, idiosyncratic environment** for agentic control: explicit authority, mandatory sentinel evidence, constrained state transitions, and auditable local mock effects.

[v0.19 step-by-step how-to](agentic-control/HOWTO.md) · [R5 step-by-step how-to](agentic-control/reductive-r5/HOWTO.md)

> **Historical R5 registers:** Five archived indexes refer to four record types that are not included in this public checkout. Those index files are checksum-pinned and have been left unchanged; their missing links are not download locations.

**Experimental research only. Do not deploy.** R5 and v0.19 are no longer staged for review, but production release remains on hold. The local simulator retains open rollback, cloning, transport-authentication, and receipt-origin limitations. Review only in an externally isolated environment with synthetic inputs.

Small, locally runnable Python tools for creating image derivatives, processing conversion batches, and applying constrained metadata changes. JSON requests and receipts make the utilities usable from scripts and reviewed automation workflows. Generated manifests record file hashes and processing details so outputs remain traceable to their inputs.

The Lattice Image Data Adapter is a runnable Python program. It checks the request envelope and operation name, packages the image request for Lattice, and returns a JSON receipt. It does not run the image operation; that requires a separately supplied and verified runtime.

## Choose a tool

| Need | Shipped tool | Result |
| --- | --- | --- |
| Convert an image directory | [Image codec converter](image-data-transformation-tools/image_codec_converter.py) | A separate PNG or explicitly selected WebP derivative tree and `conversion-manifest.json` |
| Process multiple conversion jobs | [Conversion batch](image-data-transformation-tools/image_conversion_batch.py) | Independent jobs carried in one JSON request, with a batch receipt |
| Minimize derivative metadata | [Metadata strip](image-data-transformation-tools/image_metadata_strip.py) | A separate derivative tree and `metadata-strip-manifest.json` |
| Add a constrained metadata profile | [Metadata add](image-data-transformation-tools/image_metadata_add.py) | A separate derivative tree with selected metadata and `metadata-add-manifest.json` |
| Check the image package | [Image test harness](image-data-transformation-tools/image_derivative_test_harness.py) | One JSON receipt for the offline image test suite |
| Prepare an image request for the staged Lattice interface | [Lattice image-data adapter](lattice-image-data-adapter/README.md) | A data-only request envelope marked `PREPARED_CONTRACT_ONLY` |

Each package keeps its own documentation, tests and operating boundary. Start with the [image tools guide](image-data-transformation-tools/README.md) or the [adapter guide](lattice-image-data-adapter/README.md).

## Ready-made mocks

[Agentic-control AGENTS.md mocks](ready-made-mocks/agentic-control/README.md) — two paper specifications (prose and logic), preserved as separate alternatives for isolated review. Not active repository-wide policy, a reference monitor or a production gate implementation.

## Proposed source kits

| Kit | Purpose and boundary |
| --- | --- |
| [Code-Lexigraph](code-lexigraph/README.md) | Fixed L01 construction of Python, a contract and trace from a declared bundle; generated code is not executed or qualified. |
| [NLP Offline Interpreter](nlp-offline-interpreter/README.md) | Standalone generic interpretation core and basic structural text analysis; no command execution or bundled suite integration. |

These are source-only kits, with upstream development homes and file-level source manifests. See each package's license section before reuse. They add no installer, registry distribution or production admission.

### Start a source-kit walkthrough

| Your goal | Working directory | First command | Walkthrough |
| --- | --- | --- | --- |
| Inspect a declared construction | `code-lexigraph/` | `python -B -m code_lexigraph examples/minimal.bundle.json` | [Bundle, generated source, trace and refusal examples](code-lexigraph/HOW_TO.md) |
| Analyze text structure | `nlp-offline-interpreter/` | Expose `src/` on the module path, then run `python -B -m nlp_offline_interpreter --basic "Open the sample notes."` | [PowerShell/Bash setup, JSON fields and unparsed requests](nlp-offline-interpreter/HOW_TO.md) |

From the repository root, enter the chosen package folder first (`Set-Location .\code-lexigraph` or `Set-Location .\nlp-offline-interpreter` in PowerShell). Both source kits use the Python standard library; no Pillow dependency is needed for them. The interpreter requires Python 3.11+. Its standalone suite-integration check is expected to exit 4; its basic mode remains available. Consult the package guides for response excerpts and exit-code meanings.

## Text-only worked recipes

Use the [recipe collection](examples/README.md) to compare briefs without interpreting intent, preserve unsupported requests as unresolved, inspect missing integration, trace a declared construction, and exercise refusal without replacing existing outputs. Examples use synthetic text/JSON and temporary directories only. They do not execute generated Python or automatically turn analysis into an action.

## Start with image conversion

From the repository root, enter the image package and install its declared dependency:

```powershell
Set-Location .\image-data-transformation-tools
python -m pip install -r .\requirements.txt
```

The image tools use Python and Pillow; the declared Pillow range is `>=10,<14`. PNG is the default output codec. WebP is selected explicitly and depends on the codec support available in the Pillow installation.

Create `conversion-request.json` in that directory, replacing these example paths with your chosen source and separate output directories:

```json
{
  "request_id": "convert-001",
  "input_dir": "D:\\Images Source",
  "output_dir": "D:\\Images PNG",
  "codec": "png",
  "quality": 90,
  "overwrite": false
}
```

Run the converter and save its JSON receipt:

```powershell
Get-Content -Raw .\conversion-request.json |
  python .\image_codec_converter.py --json > .\conversion-receipt.json
```

For several independent jobs, use the batch utility. For metadata processing, pass a generated manifest to the stripping or addition stage and select another output directory. The [package guide](image-data-transformation-tools/README.md) contains metadata request examples and commands.

## Outputs and provenance

The tools create derivative outputs while preserving source images. Manifests record source/output paths, file hashes and processing details. The metadata stages preserve decoded pixels and dimensions and work with a constrained profile: `title`, `description`, `creator`, `rights` and `software`.

Hash records help identify the bytes processed. They do not establish authorship, permission, authenticity or complete anonymization. Review source/output directories and overwrite choices before processing files. The utilities operate locally and do not upload or publish their outputs.

## Lattice adapter status

The [Lattice image-data adapter](lattice-image-data-adapter/README.md) accepts these fixed operation names:

- `CONVERT`
- `BATCH_CONVERT`
- `STRIP_METADATA`
- `ADD_METADATA`

It carries an image-tool request inside `lattice_request.inputs.data.image_request` and prepares the documented front-channel structure. An unrecorded `other` value uses `SENTINEL_UNRECORDED`.

Successful preparation reports `PREPARED_CONTRACT_ONLY` and `LATTICE_RUNTIME_UNAVAILABLE`. The adapter does not import or invoke the image tools, send requests to a host, or provide the Lattice runtime. It does not establish authentication, authorization, provenance or successful execution. Its [package documentation](lattice-image-data-adapter/README.md) explains the request protocol, example and staged-interface reference.

## Validation commands

From `image-data-transformation-tools`:

```powershell
python .\image_derivative_test_harness.py > .\test-receipt.json
python -m unittest discover -s .\tests -v
```

From `lattice-image-data-adapter`:

```powershell
python -m unittest discover -s .\tests -v
```

The supplied suites use local fixtures; the image tests use temporary images. These commands describe how to run the shipped checks. This documentation update does not claim a new runtime test pass, independent review or production qualification.

## License

Existing image tools, the Lattice adapter and newly authored packaging materials use the root [MIT License](LICENSE). Imported Code-Lexigraph and NLP Offline Interpreter implementation files retain their upstream **MIT OR Apache-2.0** option and notices. See the [Code-Lexigraph license scope](code-lexigraph/README.md#source-and-licenses) and [NLP interpreter license scope](nlp-offline-interpreter/README.md#source-and-licenses).
