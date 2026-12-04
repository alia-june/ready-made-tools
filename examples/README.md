# Text-only recipes: inspect, distinguish, trace, refuse

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

These examples use synthetic text and JSON with the two shipped source kits. They show useful evidence you can obtain before deciding what to do next. None turns a sentence into an authorized action or runs generated Python.

| Recipe | Practical question | What you inspect |
| --- | --- | --- |
| [1. Compare project briefs](01-inspect-a-brief.md) | Did the text change, and what spans were analyzed? | Tokens, offsets and distinct source hashes |
| [2. Preserve an unsupported request](02-preserve-uncertainty.md) | What happens when no interpretation supports a request, even with claimed approval? | Empty candidates, unresolved region and no authority |
| [3. Distinguish analysis from integration](03-analysis-versus-integration.md) | Does basic analysis mean the full suite is available? | Three invocations, exit codes and response channels |
| [4. Trace a declared design](04-trace-a-design.md) | Which declared records account for these generated lines? | Bundle identities, contract, forward and inverse trace |
| [5. Make missing decisions stop construction](05-refuse-missing-decisions.md) | Can I observe refusal without losing an existing result? | Binding refusal and before/after file hashes |

## Go deeper into the results

- [Code-Lexigraph trace clinic](../code-lexigraph/TRACE_CLINIC.md): Read forward and inverse traces and see a construction refused when an import loses its support declaration.
- [NLP interpreter partial results](../nlp-offline-interpreter/READING_PARTIAL_RESULTS.md): Compare 256 and 257 tokens and read the unresolved region.

## Requirements and working directories

Start at the repository root. Both source kits use the Python standard library; the NLP interpreter declares Python 3.11+. No installation or extra dependency is required for these recipes. Each walkthrough states when to enter a package folder and how to expose the interpreter's `src/` directory. PowerShell examples assume a dedicated walkthrough shell; its PYTHONPATH assignment lasts for that shell session.

The Python code blocks in recipes 2 and 5 are standalone example scripts: save them in the stated package directory and run them with Python. They are not generated Code-Lexigraph output. The verifier uses fixed child commands and disposable package copies, with optional site packages excluded.

## Check all five recipes

From the repository root:

```powershell
python -B .\examples\verify_examples.py
```

Expected exit: 0, with one JSON receipt containing `status: PASS` and `recipes_passed: 5`. Failures produce `status: FAILED` and exit 1. The check creates temporary text/JSON/output files and removes its owned temporary directory afterward. It does not use personal records, edit the checkout, install dependencies or execute generated source. Its successful scope is the five named recipes, not universal containment or semantic correctness.

Local qualification used Windows with CPython 3.14.3. Other operating systems/interpreters are not claimed tested by this record. The package guides retain the detailed interface and licensing boundaries:

- [Code-Lexigraph overview](../code-lexigraph/README.md) and [how-to](../code-lexigraph/HOW_TO.md)
- [NLP interpreter overview](../nlp-offline-interpreter/README.md) and [how-to](../nlp-offline-interpreter/HOW_TO.md)

These newly authored recipes and their verifier use the repository's [MIT license](../LICENSE). The imported implementations retain their package-specific license choices and notices.
