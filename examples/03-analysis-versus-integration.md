# 3. Diagnose capability without promoting a successful analysis

A standalone text analyzer can work while the surrounding NLP suite is absent. Check those capabilities independently before wiring a larger workflow.

From the repository root in a fresh PowerShell walkthrough shell:

```powershell
Set-Location .\nlp-offline-interpreter
$env:PYTHONPATH = 'src'
python -B -m nlp_offline_interpreter --basic "Draft a release note; do not publish it."
$LASTEXITCODE
python -B -m nlp_offline_interpreter --check-integration
$LASTEXITCODE
python -B -m nlp_offline_interpreter "Draft a release note; do not publish it."
$LASTEXITCODE
```

In the clean standalone package, expect:

| Invocation | Exit | Response | What it establishes |
| --- | --- | --- | --- |
| `--basic` | 0 | JSON on stdout, `text.analyze` candidate | Bounded structural text analysis works for this input |
| `--check-integration` | 4 | JSON on stdout, `available: false` | Optional suite modules are absent |
| Normal suite mode | 4 | Structured JSON error on stderr, `status: unavailable` | Suite interpretation cannot run in this environment |

The missing module names are `lexicon_core.tasks`, `omni_cli` and `wordnet_lexicon`. All three responses preserve `authority_effect: NONE` and `execution_allowed: false`. Basic success does not establish an available suite or a permission to act. The third invocation's empty stdout must not be read as a successful empty interpretation.

**Useful result:** report basic analysis as available and suite interpretation as unavailable, retaining the observed reason. Do not hide an unavailable suite behind a success label or silently replace its result with basic analysis. An environment containing optional modules can produce a different availability observation; that still would not qualify their integration or confer authority.

The [verifier](verify_examples.py) excludes ambient site packages, checks all three invocations and asserts the stdout/stderr distinction. [Next: inspect a declared construction](04-trace-a-design.md).
