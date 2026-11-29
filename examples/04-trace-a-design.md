# 4. Ask “where did these generated lines come from?”

Use a declared construction to connect generated source to its records. This is useful when reviewing an artifact's explanation alongside the artifact itself.

From the repository root in PowerShell:

```powershell
Set-Location .\code-lexigraph
$construction = python -B -m code_lexigraph examples/minimal.bundle.json | ConvertFrom-Json
$construction.human
$construction.trace | ConvertTo-Json -Depth 10
$construction.inverse | ConvertTo-Json -Depth 10
$lines = $construction.python -split '\r?\n'
$lines[2..4]
```

Inspection mode creates no output files. The shipped synthetic bundle supports only the declared **L01** profile. Its trace entry is:

```json
{
  "blueprint": "F01",
  "code": "C01",
  "meanings": ["K01", "M01", "R01"],
  "generated": {"start": 3, "end": 5}
}
```

Read source lines **3–5** (one-based and inclusive). Find `F01` in the bundle's construction records, then `C01`, `K01`, `M01` and `R01` in its graph. The function contains assignment `A01` and return `T01`. Its supporting import is `I01`; the inverse map for `C01` points to `F01` and `I01`.

The readable contract describes a caller JSON-text parameter and a separate working representation. Generated syntax is parsed by the construction implementation. Neither the contract nor an intact trace proves that the generated program satisfies the intended semantics.

**Useful result:** a reviewer can navigate in both directions between a declared requirement/method, construction records and generated lines. This is traceability, not independent corroboration or general compilation from natural-language intent. The NLP recipes do not feed decisions into this bundle automatically.

The [verifier](verify_examples.py) checks trace equality against the bundle, inverse links, record references and line ranges; it AST-parses generated source without running it. [Next: make missing decisions stop construction](05-refuse-missing-decisions.md).
