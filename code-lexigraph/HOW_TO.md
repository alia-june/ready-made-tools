# Code-Lexigraph: from a bundle to inspectable source

This walkthrough uses the shipped, synthetic [minimal bundle](examples/minimal.bundle.json). It requires Python and the standard library. All commands below start in `code-lexigraph/`, not the repository root. No package installation is needed.

## 1. Inspect a construction without creating output files

PowerShell or Bash:

```text
python -B -m code_lexigraph examples/minimal.bundle.json
```

Exit code 0 means construction succeeded. Standard output is a JSON object. Its fields are:

| Field | How to use it |
| --- | --- |
| `python` | Read the generated source string; do not treat construction success as execution qualification. |
| `human` | Read the contract assembled from the bundle's selected records. |
| `trace` | Follow construction records to code/meaning records and generated line ranges. |
| `inverse` | Start at a graph record and find associated construction records. |
| `spans` | Locate construction records in the generated source using one-based inclusive line ranges. |

The complete generated source for this example is shown below **for inspection only**:

```python
import json

def inspect_sample(source_text):
    working = json.loads(source_text)
    return source_text
```

The function is generated, not invoked. Its readable contract describes the caller text as the survivor and the parsed JSON tree as a separate working representation. The contract is declared input to the demonstrator; the construction result is not a proof of behavior on every input.

## 2. Understand what the bundle declares

Open `examples/minimal.bundle.json` in a text editor.

| Section | Role in this example |
| --- | --- |
| `format`, `profile` | Select `code-lexigraph-rehydration/0.1` and the fixed `L01` profile. |
| `graph` | Declares contract `K01`, method `M01`, commitment `R01` and code record `C01`. |
| `bindings` | Selects caller JSON text as `survivor`, the entry-to-return `boundary`, and a parsed-tree `working` representation. |
| `module` | Declares import `I01`, function `F01`, assignment `A01` and return `T01`. |
| `construction_links` | Connects function `F01` to `C01` and meaning records `K01`, `M01`, `R01`. |
| `supporting_declarations` | Accounts for import `I01` as supporting `C01`. |

The file is a construction description, not a natural-language task. Keep graph identities, bindings and construction links consistent. This kit supports the inspected L01 format; changing a profile label does not introduce a new compiler backend.

## 3. Request files in a fresh directory

Choose an output directory that is new for this run:

```text
python -B -m code_lexigraph examples/minimal.bundle.json --out example-output
```

Successful `--out` mode exits 0 and prints a human confirmation rather than the inspection-mode JSON. Inspect these files:

```text
example-output/
  example.py
  CONTRACT.md
  TRACE.json
```

`TRACE.json` contains `trace`, `inverse` and `spans`. This is the actual trace entry from the supplied example:

```json
{
  "blueprint": "F01",
  "code": "C01",
  "meanings": ["K01", "M01", "R01"],
  "generated": {"start": 3, "end": 5}
}
```

Read generated lines 3–5, find `F01` in the bundle's `module`, then find `C01`, `K01`, `M01` and `R01` in its graph. The assignment and return are covered by the enclosing function span. In the inverse map, `C01` points to `F01` and its supporting import `I01`.

## 4. See refusals before relying on them

Use a fresh scratch directory. The following PowerShell sequence creates only synthetic inputs:

```powershell
New-Item -ItemType Directory -Path .\howto-scratch
python -B -c "from pathlib import Path; Path('howto-scratch/malformed.json').write_text('{', encoding='utf-8')"
python -B -m code_lexigraph howto-scratch/malformed.json --out howto-scratch/malformed-output
$LASTEXITCODE
```

Expected exit: **2**, with a `code-lexigraph:` diagnostic on stderr and no `malformed-output` directory. Do not rely on the exact JSON parser error wording across Python versions.

Create a bundle with an unresolved selected binding:

```powershell
python -B -c "import json; from pathlib import Path; b=json.loads(Path('examples/minimal.bundle.json').read_text()); b['bindings']['survivor']['status']='unresolved'; Path('howto-scratch/unresolved.json').write_text(json.dumps(b), encoding='utf-8')"
python -B -m code_lexigraph howto-scratch/unresolved.json --out howto-scratch/unresolved-output
$LASTEXITCODE
```

Expected exit: **2**, with `unresolved binding: survivor` on stderr and no output directory. The tool refuses the missing decision rather than selecting it for you.

After step 3, run its `--out example-output` command again. Expected exit: **2**, with `refusing to overwrite existing outputs` on stderr. Existing `example.py`, `CONTRACT.md` and `TRACE.json` remain byte-for-byte unchanged. To check this in PowerShell, record and compare hashes around the second invocation:

```powershell
$before = Get-ChildItem .\example-output -File | Get-FileHash -Algorithm SHA256
python -B -m code_lexigraph examples/minimal.bundle.json --out example-output
$refusalExit = $LASTEXITCODE
$after = Get-ChildItem .\example-output -File | Get-FileHash -Algorithm SHA256
Compare-Object $before $after -Property Path, Hash
$refusalExit
```

An empty comparison and exit 2 are expected. This checks the existing-output refusal; it does not establish atomic multi-file writes or rollback after an unrelated failure.

## 5. Run the packaged checks

```text
python -B smoke_check.py
```

The five checks copy this package to temporary locations, inspect generated source using AST parsing, check trace/span relationships, and exercise the refusal cases. They never execute `example.py`.

| Symptom | First check |
| --- | --- |
| `No module named code_lexigraph` | Run from the folder containing `code_lexigraph/`. |
| Bundle file not found | Use the package-root working directory and the shipped example path. |
| Unresolved binding or unsupported profile | Inspect the selected binding and fixed L01 declarations; do not invent missing semantics. |
| Existing outputs refused | Inspect the existing files and select a new output directory. |

[Package overview and license scope](README.md) · [Source manifest](SOURCE_MANIFEST.json)
