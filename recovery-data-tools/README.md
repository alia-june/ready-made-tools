# Recovery data tools

Seven small standalone utilities for examining, copying and describing data and normalizing exceptions. Python utilities use only the standard library; native utilities are C11 headers. They run locally and do not require AI or cloud services.

| Utility | Purpose |
|---|---|
| 001 | Describe a supported Python object's type without reading its content |
| 002 | Copy JSON-compatible Python values within traversal limits |
| 003 | Inspect graph topology, including aliasing and cycles |
| 004 | Copy supported object graphs while preserving shared and cyclic structure |
| 005 | Produce fixed diagnostic metadata without reading exception messages |
| 006 | Copy bytes between valid caller-owned memory spans |
| 007 | Format a caller-asserted size as a JSON descriptor |

These are independent tools derived from recovery-framework research, not a full recovery runtime. No tool provides execution isolation, retry authority, memory ownership verification, process cancellation or security certification. Each component README specifies its own contract. Resource accounting differs between components. Python tools require a trusted interpreter and stable inputs; C tools require valid caller-owned memory. Do not use descriptor or inspection success as authorization for other operations.

## Verification

The unchanged source and test files were tested on Linux with Python 3.13.5, GCC 14.2.0 and Clang 17.0.0: 34 Python methods passed; both C harnesses passed strict compilation and execution with address and undefined-behavior sanitizers. The bundled suites include 14,528 generated cases (3,500 Python and 11,028 native), excluding repeated sanitizer runs. An additional local test using separate native comparison algorithms covered 1,760 cases, for 16,288 generated cases in total; that additional harness is not bundled. No independent Windows or macOS testing has been performed.

Run each Python suite from its component directory using `python -m unittest -v`; compile the C harnesses as described in their component READMEs. No network access is needed. SHA256SUMS covers the package files other than itself.

## License and status

MIT, copyright (c) 2026 alia june. This is a limited Linux-tested MIT source preview (2026-12-01), not a production security release. The historical source label in the descriptor module is retained to preserve tested source bytes. No parent execution framework is included.

## Outstanding verification

Independent external disclosure auditing, independent target-platform verification, and full repository-wide access and automation review have not been completed. Local disclosure screening was limited in scope. The parent research archive has not been remotely ingested and hash-attested; it is outside this preview and remains restricted. The preview does not claim cross-platform compatibility, comprehensive security review, or production readiness. No parent security or execution-authority gate is cleared by this publication.
