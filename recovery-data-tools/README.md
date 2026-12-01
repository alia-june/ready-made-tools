# Recovery data tools

Seven small standalone utilities for examining, copying and describing data and normalizing exceptions. Python utilities use only the standard library; native utilities are C11 headers. They run locally and do not require AI or cloud services.

## Choose a tool

| ID | Tool | Interface | What it does |
| --- | --- | --- | --- |
| 001 | [Opaque Python descriptor](001-opaque-descriptor/README.md) | Python · `describe` | Reports the type of an object without reading its contents. The optional reason is echoed verbatim, so keep it free of sensitive text. |
| 002 | [Bounded JSON-value copy](002-bounded-json-copy/README.md) | Python · `copy_json` | Makes a detached copy of supported JSON-compatible Python values within limits. Shared mutable values become separate copies; cycles are rejected. |
| 003 | [Bounded graph inspection](003-graph-inspection/README.md) | Python · `inspect_graph` | Counts and describes how supported objects connect, including shared references and cycles. Does not copy or return the contents. |
| 004 | [Checked structural copy](004-checked-structural-copy/README.md) | Python · `checked_copy` | Copies supported object graphs while preserving shared references and cycles. Checks that mutable objects in the copy are distinct from the originals. |
| 005 | [Exception normalization](005-exception-normalization/README.md) | Python · `normalize_exception` | Returns fixed diagnostic fields for recognized exceptions without exposing the original message or traceback. Does not tell you whether to retry. |
| 006 | [Native byte copy](006-native-byte-copy/README.md) | C11 · `bc_copy` | Copies bytes between caller-provided memory regions, including overlapping ones. The caller must ensure both regions are valid. |
| 007 | [Native size descriptor](007-native-descriptor/README.md) | C11 · `sd_describe` | Formats a caller-supplied size as JSON. It reads no source buffer and cannot verify the stated size. |

**Which copy do I need?** Use Bounded JSON-value copy for tree-shaped data where shared references do not matter. Use Checked structural copy when the copy must preserve sharing or cycles. Use Bounded graph inspection when you only need to understand the shape. Its counts do not predict copy cost or authorize copying.

**When do I use the C tools?** Native byte copy moves raw bytes between memory regions you already manage. Native size descriptor only formats a size you supply. Neither validates memory ownership.

These are independent tools derived from recovery-framework research, not a full recovery runtime. No tool provides execution isolation, retry authority, memory ownership verification, process cancellation or security certification. Each component README specifies its own contract. Resource accounting differs between components. Python tools require a trusted interpreter and stable inputs; C tools require valid caller-owned memory. Do not use descriptor or inspection success as authorization for other operations.

## Verification

The unchanged source and test files were tested on Linux with Python 3.13.5, GCC 14.2.0 and Clang 17.0.0: 34 Python methods passed; both C harnesses passed strict compilation and execution with address and undefined-behavior sanitizers. The bundled suites include 14,528 generated cases (3,500 Python and 11,028 native), excluding repeated sanitizer runs. An additional local test using separate native comparison algorithms covered 1,760 cases, for 16,288 generated cases in total; that additional harness is not bundled. No independent Windows or macOS testing has been performed.

Run each Python suite from its component directory using `python -m unittest -v`; compile the C harnesses as described in their component READMEs. No network access is needed. SHA256SUMS covers the package files other than itself.

## License and status

MIT, copyright (c) 2026 alia june. This is a limited Linux-tested MIT source preview (2026-12-01), not a production security release. The historical source label in the descriptor module is retained to preserve tested source bytes. No parent execution framework is included.

## Outstanding verification

Independent external disclosure auditing, independent target-platform verification, and full repository-wide access and automation review have not been completed. Local disclosure screening was limited in scope. The parent research archive has not been remotely ingested and hash-attested; it is outside this preview and remains restricted. The preview does not claim cross-platform compatibility, comprehensive security review, or production readiness. No parent security or execution-authority gate is cleared by this publication.
