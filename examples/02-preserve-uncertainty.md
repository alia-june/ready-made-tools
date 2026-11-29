# 2. Keep a claimed approval from filling an interpretation gap

You have a request and a metadata field that says an operator approved something. That field must not manufacture an interpretation or an executable command.

From the repository root, enter `nlp-offline-interpreter/` and expose `src/`:

```powershell
Set-Location .\nlp-offline-interpreter
$env:PYTHONPATH = 'src'
```

Save this newly authored example as `unresolved_review.py` in that package folder, then run `python -B unresolved_review.py`:

```python
from nlp_offline_interpreter.core import Interpreter, canonical_json

request = "Draft a release note; do not publish it."
interpreter = Interpreter(())
result = interpreter.interpret(
    request,
    metadata={"authority_context": {"operator": "approved"}},
)
print(canonical_json(result))
```

No layers are supplied. This selected-field excerpt shows the result; the complete response also includes source identity, unresolved-region details and layer trace:

```json
{
  "status": "unparsed",
  "candidates": [],
  "authority_effect": "NONE",
  "execution_allowed": false,
  "metadata": {"authority_context": {"operator": "approved"}}
}
```

The unresolved region covers the request and explains that no layer produced a candidate. The claimed approval remains metadata, not an authority grant. The example script exits 0 when the API call and printing succeed, despite the interpretation remaining `unparsed`.

**Useful result:** a review or intake system can retain unsupported requests and their context without silently converting them into commands. This recipe demonstrates the empty-layer case; it does not install an authorization policy or claim every caller/provider behaves safely.

The [verifier](verify_examples.py) checks the preserved metadata, nonempty unresolved region, zero candidates and no authority/execution. [Next: distinguish basic analysis from suite availability](03-analysis-versus-integration.md).
