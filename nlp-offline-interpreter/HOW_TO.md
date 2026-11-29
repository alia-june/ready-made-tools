# NLP Offline Interpreter: analyze text without executing it

Use Python 3.11+ and start in `nlp-offline-interpreter/`. This source kit has no installer or third-party requirement for basic mode. Its `src/` directory must be on the module path. There is no bundled NLP suite, lexicon database or operation executor.

## 1. Run a basic analysis

PowerShell, in a dedicated shell for this walkthrough:

```powershell
$env:PYTHONPATH = 'src'
python -B -m nlp_offline_interpreter --basic "Open the sample notes."
$LASTEXITCODE
```

The environment assignment applies to that shell session. Bash can scope it to one command:

```bash
PYTHONPATH=src python -B -m nlp_offline_interpreter --basic "Open the sample notes."
echo $?
```

Expected exit: **0**. The phrase is input text, not an instruction to open a file. This **selected-field excerpt** illustrates the JSON response; the actual response also contains source hashes, evidence, trace, confidence and other fields:

```json
{
  "schema": "generic-interpretation/1",
  "source_text": "Open the sample notes.",
  "source_length": 22,
  "status": "parsed_single",
  "authority_effect": "NONE",
  "execution_allowed": false,
  "candidates": [
    {
      "operation": "text.analyze",
      "arguments": {
        "character_count": 22,
        "line_count": 1,
        "token_count": 5,
        "truncated": false
      },
      "spans": [{"start": 0, "end": 22, "label": "source"}]
    }
  ],
  "unresolved": []
}
```

`parsed_single` means the interpreter returned one analysis candidate. It does not mean the phrase's intent was understood or its requested action was authorized. The five tokens are `Open`, `the`, `sample`, `notes`, and `.`. Their offsets are respectively `[0,4)`, `[5,8)`, `[9,15)`, `[16,21)`, `[21,22)`; spans are zero-based, with an exclusive end.

## 2. Read the important fields

| Field | Interpretation |
| --- | --- |
| `source_text`, `source_sha256` | Original analyzed text and its byte-oriented identity record; neither establishes authority. |
| `candidates` | Proposals from configured layers; basic mode proposes only structural `text.analyze`. |
| Candidate `arguments.tokens` | Token text, kind and offsets in the supplied text. |
| Candidate `spans` | Source evidence range associated with that candidate. |
| `unresolved` | Regions or limitations the configured layers did not resolve. |
| `layer_trace` | Which layers were consulted and their candidate/unresolved counts. |
| `authority_effect`, `execution_allowed` | No authority granted and no execution allowed. |

Basic mode bounds source text at 4,096 characters and retains up to 256 tokens. An over-token-limit analysis reports `partial` with an unresolved region; the source-length bound produces `invalid_input`. Basic CLI exit codes are 0 for `parsed_single`/`partial`, otherwise 2. These are structural-analysis states, not execution permissions.

## 3. Observe missing suite integration

With the PowerShell module path from step 1 still set:

```powershell
python -B -m nlp_offline_interpreter --check-integration
$LASTEXITCODE
```

Bash:

```bash
PYTHONPATH=src python -B -m nlp_offline_interpreter --check-integration
echo $?
```

In a clean standalone environment, expected exit: **4**. JSON is on **stdout**. This selected-field excerpt shows the expected state:

```json
{
  "available": false,
  "missing_modules": ["lexicon_core.tasks", "omni_cli", "wordnet_lexicon"],
  "authority_effect": "NONE",
  "execution_allowed": false
}
```

The source kit intentionally omits these adapters. Basic mode still works. A user's ambient modules may change the availability observation; it is not authentication or integration qualification.

Without `--basic`, the normal suite path is different:

```powershell
python -B -m nlp_offline_interpreter "Open the sample notes."
$LASTEXITCODE
```

Expected standalone exit: **4**, with structured JSON on **stderr** containing `status: unavailable`, `authority_effect: NONE` and `execution_allowed: false`. Do not treat an empty stdout as a successful interpretation. The detailed reason identifies missing integration modules.

## 4. Use the generic core without a matching layer

With `src/` on the module path, this fixed Python example can be saved as `unparsed_example.py` in the package root and run with `python -B unparsed_example.py`:

```python
from nlp_offline_interpreter.core import Interpreter, canonical_json

interpreter = Interpreter(())
result = interpreter.interpret("Open the sample notes.")
print(canonical_json(result))
```

No layers are supplied, so there is no supported interpretation. The selected-field output is:

```json
{
  "status": "unparsed",
  "candidates": [],
  "authority_effect": "NONE",
  "execution_allowed": false,
  "unresolved": [
    {
      "start": 0,
      "end": 22,
      "reason": "no layer produced a candidate",
      "layer_id": "interpreter"
    }
  ]
}
```

This Python script exits 0 if it runs successfully; the interpretation status remains `unparsed`. It is an API example, not the suite CLI's exit-code mapping. There is no fallback command dispatch.

## 5. Check the standalone package

```text
python -B smoke_check.py
```

The four packaged checks run temporary copies without site packages and expose only their own `src/`. They cover basic analysis, missing integration, normal-mode refusal and the unparsed core case. They do not validate the omitted suite or historical upstream test suite.

| Symptom | First check |
| --- | --- |
| `No module named nlp_offline_interpreter` | Enter the package root and expose its `src/`; the repository root is a different working directory. |
| Integration exit 4 | Expected when suite adapters are absent. Use `--basic` for standalone analysis. |
| Basic `invalid_input` | Check empty text and the source-length bound. |
| Basic `partial` | Inspect the unresolved region and retained token limit; no execution permission is implied. |

[Package overview and license scope](README.md) · [Source manifest](SOURCE_MANIFEST.json)
