# 5. Preserve yesterday's output when today's decision is unfinished

A construction tool should expose missing selections rather than invent them. You can inspect that refusal and verify preservation of existing outputs using disposable text files.

From the repository root, enter `code-lexigraph/`. Save the following as `refusal_review.py` there, then run `python -B refusal_review.py`:

```python
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

package = Path.cwd()
bundle = json.loads((package / "examples/minimal.bundle.json").read_text())
bundle["bindings"]["survivor"]["status"] = "unresolved"
env = {k: v for k, v in os.environ.items()
       if k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
env["PYTHONPATH"] = str(package)

with tempfile.TemporaryDirectory() as folder:
    scratch = Path(folder)
    (scratch / "pending.json").write_text(json.dumps(bundle), encoding="utf-8")
    pending = subprocess.run(
        [sys.executable, "-B", "-S", "-m", "code_lexigraph",
         "pending.json", "--out", "new-output"],
        cwd=scratch, env=env, capture_output=True, text=True,
        encoding="utf-8", timeout=10,
    )
    print("pending exit:", pending.returncode)
    print("new output exists:", (scratch / "new-output").exists())

    existing = scratch / "existing"
    existing.mkdir()
    for name in ("example.py", "CONTRACT.md", "TRACE.json"):
        (existing / name).write_text("synthetic existing " + name, encoding="utf-8")
    def hashes():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in existing.iterdir()}
    before = hashes()
    repeated = subprocess.run(
        [sys.executable, "-B", "-S", "-m", "code_lexigraph",
         str(package / "examples/minimal.bundle.json"), "--out", "existing"],
        cwd=scratch, env=env, capture_output=True, text=True,
        encoding="utf-8", timeout=10,
    )
    print("existing exit:", repeated.returncode)
    print("existing bytes preserved:", before == hashes())
```

Expected printed observations:

```text
pending exit: 2
new output exists: False
existing exit: 2
existing bytes preserved: True
```

The unresolved request reports `unresolved binding: survivor` on the captured stderr. The existing-output invocation reports an overwrite refusal. Temporary files are cleaned up after the example, and the shipped bundle remains unchanged. Neither the sentinel `example.py` text nor generated Python is executed.

**Useful result:** retain the previous output while sending the missing selection back to a person for an explicit decision. Do not treat this specific refusal check as atomic multi-file publication, general rollback or permission to run a future generated artifact.

The [fixed verifier](verify_examples.py) repeats these cases with isolated package copies and checks all three preserved files. [Return to the recipe index](README.md).
