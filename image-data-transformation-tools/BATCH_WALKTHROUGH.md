# Batch conversion: read a partial result

Use [the batch converter](image_conversion_batch.py) when several separate source directories need their own derivative trees. The batch validates the request first, then runs each job in the order supplied. A conversion failure in one job does not roll back another.

## Make two synthetic inputs

From this directory, with [Pillow installed](README.md#install), save this as `create_batch_demo.py` and run `python -B create_batch_demo.py`. The demo refuses to reuse an existing `batch-demo` directory. The first input contains a valid BMP. The second contains plain text in a file named `broken.png` to demonstrate how the batch reports a failed conversion.

```python
from pathlib import Path
from PIL import Image

demo = Path("batch-demo")
demo.mkdir()
for name in ("good-input", "bad-input"):
    (demo / name).mkdir()
Image.new("RGB", (3, 2), (40, 120, 200)).save(demo / "good-input" / "sample.bmp")
(demo / "bad-input" / "broken.png").write_bytes(b"not an image")
```

Save this as `batch-request.json`:

```json
{
  "request_id": "batch-demo-001",
  "jobs": [
    {
      "job_id": "good",
      "input_dir": "batch-demo/good-input",
      "output_dir": "batch-demo/good-output"
    },
    {
      "job_id": "bad",
      "input_dir": "batch-demo/bad-input",
      "output_dir": "batch-demo/bad-output"
    }
  ]
}
```

```sh
python -B image_conversion_batch.py batch-request.json > batch-receipt.json
python -m json.tool batch-receipt.json
```

The converter command exits **2**. If you need that exit code, capture it before running the second command: `$?` in a POSIX shell, `$LASTEXITCODE` in PowerShell, or `%ERRORLEVEL%` in Windows Command Prompt.

## Read the receipt job by job

Selected fields from the captured Linux result:

```json
{
  "status": "PARTIAL",
  "summary": {
    "completed_jobs": 1,
    "refused_jobs": 1
  },
  "jobs": [
    {
      "job_id": "good",
      "status": "CONVERTED"
    },
    {
      "job_id": "bad",
      "status": "REFUSED",
      "code": "CONVERSION_REFUSED"
    }
  ]
}
```

The `good` job wrote `sample.png` and a `conversion-manifest.json` under `batch-demo/good-output/`. The `bad` job did not write a manifest. Inspect its output directory before retrying; a failed job can leave partial files. Read a successful job's `converted` and `skipped_existing` fields to tell new writes from existing derivatives.

| Batch result | Exit | How to read it |
| --- | ---: | --- |
| `COMPLETED` | 0 | All jobs completed, possibly by skipping existing images. |
| `PARTIAL` | 2 | At least one job completed and at least one was refused. Completed outputs remain. |
| `REFUSED` | 2 | The request failed validation before conversion, or no job completed. A request-level refusal has a top-level code instead of per-job results. |

Use unique job IDs and separate, nonoverlapping output trees outside the input trees. Use a new output tree for a corrected job when you need a fresh derivative. A receipt can include local paths and diagnostics, so inspect it before sharing.

[Single image and metadata walkthrough](README.md#worked-example-one-image-one-receipt) · [Batch tests](tests/test_image_conversion_batch.py)
