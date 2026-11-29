# Code-Lexigraph 0.1.0 — source kit

A fixed-profile construction demonstrator: a declared JSON bundle becomes Python source, a readable contract and trace records. The supported profile is **L01**, with bundle format `code-lexigraph-rehydration/0.1` and graph format `code-lexigraph-example/0.1`. This is not a general compiler or an inference engine for missing business rules.

## Inspect before writing

New to the kit? Follow the [worked how-to](HOW_TO.md) for the bundle structure, actual generated source, trace lookup, output files and reproducible refusal examples.

From this folder, using Python and its standard library:

```powershell
python -B -m code_lexigraph examples/minimal.bundle.json
```

This prints JSON with `python`, `human`, `trace`, `inverse` and `spans`. It does not execute generated Python. The new synthetic example describes parsing caller JSON into a separate working value and returning the original text. Its declared contract is input to the demonstrator, not a proved program property.

To request files, choose a fresh output directory:

```powershell
python -B -m code_lexigraph examples/minimal.bundle.json --out example-output
```

The outputs are `example.py`, `CONTRACT.md` and `TRACE.json`. Existing named outputs are refused; do not infer atomic multi-file writes or general rollback. Review and qualify generated code separately before execution. Neither command installs a package.

| Task | Where to start |
| --- | --- |
| Understand the JSON bundle | [Bundle walkthrough](HOW_TO.md#2-understand-what-the-bundle-declares) |
| Follow a trace into generated lines | [File and trace example](HOW_TO.md#3-request-files-in-a-fresh-directory) |
| Verify refusal before reusing an output path | [Refusal examples](HOW_TO.md#4-see-refusals-before-relying-on-them) |

Inspection mode prints JSON; `--out` mode prints a human confirmation. Exit 0 indicates construction success; handled input/output failures exit 2 with diagnostics on stderr. See the how-to for expected outputs and their limits.

## Local smoke checks

```powershell
python -B smoke_check.py
```

The checks use isolated temporary package copies, parse generated Python without executing it, verify trace links/spans, and exercise malformed input, unresolved bindings and refusal of existing outputs. They are packaging smoke checks, not the upstream test suite or semantic verification.

## Source and licenses

Canonical development remains in [upstream Code-Lexigraph](https://github.com/alia-june/xOSG-prototype/tree/e1ea86c0f05359bacccbea19c8e1e140b80c0ea8/code-lexigraph). The three implementation files are copied unchanged at that commit. See [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) for paths and hashes and [NOTICE.md](NOTICE.md) for scope.

The imported implementation is copyright 2026 Alia June, available under [MIT](LICENSES/MIT.txt) **OR** [Apache-2.0](LICENSES/Apache-2.0.txt), at the recipient's option. Fresh packaging documentation, synthetic example and smoke checks use the destination repository's [MIT license](../LICENSE). Upstream documentation, fixtures, tests and archives are not included.
