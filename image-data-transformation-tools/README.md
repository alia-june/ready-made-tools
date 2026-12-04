# Image Data Transformation Tools

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

Make a separate set of image files, then optionally strip supported metadata or add a small, explicit metadata profile. The tools run locally, read JSON requests, and return JSON receipts. The image files and manifests are written to disk; the receipt tells you what happened and where to find the manifest.

```text
source images --> convert --> derivative tree + conversion-manifest.json
                                  |
                                  +--> strip --> separate tree + metadata-strip-manifest.json
                                                      |
                                                      +--> label --> separate tree + metadata-add-manifest.json
```

PNG is the default for lossless encoding and alpha support. WebP is opt-in. Use a fresh, separate output directory for each stage. The tools do not upload or publish anything.

| Tool | Use it to |
| --- | --- |
| [Image codec converter](image_codec_converter.py) | Create a PNG or WebP derivative tree and its file manifest. |
| [Batch conversion](BATCH_WALKTHROUGH.md) | Run independent jobs through one JSON input. The worked example shows why a partial batch retains earlier outputs. |
| [Metadata strip](image_metadata_strip.py) | Write a metadata-minimized derivative from a prior manifest. |
| [Metadata add](image_metadata_add.py) | Add a profile restricted to `title`, `description`, `creator`, `rights`, and `software`. |
| [Offline test harness](image_derivative_test_harness.py) | Get a JSON receipt for the package tests. |

## Install

From this directory, preferably in a virtual environment:

```sh
python -m pip install -r requirements.txt
```

Installation may fetch Pillow. The example and tests need no network service after installation.

## Worked example: one image, one receipt

Run from this directory with fresh `example-*` paths. Save this as `create_sample.py` and run `python -B create_sample.py`. It creates a synthetic 3 × 2 source image; the directory creation refuses to reuse an existing source folder.

```python
from pathlib import Path
from PIL import Image

source = Path("example-source")
source.mkdir()
Image.new("RGB", (3, 2), (40, 120, 200)).save(source / "sample.bmp")
```

Save this UTF-8 JSON as `conversion-request.json`:

```json
{
  "request_id": "convert-001",
  "input_dir": "example-source",
  "output_dir": "example-png",
  "codec": "png",
  "quality": 90,
  "overwrite": false
}
```

Run in a POSIX shell or Windows Command Prompt:

```sh
python -B image_codec_converter.py --json < conversion-request.json > conversion-receipt.json
python -m json.tool conversion-receipt.json
```

In PowerShell, put the redirection inside `cmd /c`, as in `cmd /c "python -B image_codec_converter.py --json < conversion-request.json > conversion-receipt.json"`.

The first run writes:

```text
example-source/
  sample.bmp
example-png/
  sample.png
  conversion-manifest.json
```

Selected fields from the captured first-run receipt:

```json
{
  "request_id": "convert-001",
  "status": "CONVERTED",
  "codec": "png",
  "image_count": 1,
  "converted": 1,
  "skipped_existing": 0
}
```

The receipt gives totals and a `manifest_path`. Open `example-png/conversion-manifest.json` for the per-file evidence: absolute `source` and `output` paths, dimensions, byte counts, and separate SHA-256 hashes. Those hashes identify the encoded files; they are not expected to match across BMP and PNG. In the captured run, the source hash stayed unchanged and the decoded PNG pixels matched the BMP.

Run the same conversion a second time with `overwrite` still false and compare the counters:

```json
{
  "status": "CONVERTED",
  "image_count": 1,
  "converted": 0,
  "skipped_existing": 1
}
```

`CONVERTED` alone does not mean a new image was written. A skip checks the existing image's dimensions, not pixel equality or provenance. Use a fresh output directory when you need a new derivative you can trace from the source. The converter also copies non-image files and rewrites applicable local links in copied Markdown, so inspect the output tree before sharing it.

## Strip metadata, then add a profile

Save this as `strip-request.json`:

```json
{
  "request_id": "strip-001",
  "input_manifest": "example-png/conversion-manifest.json",
  "output_dir": "example-stripped",
  "overwrite": false
}
```

```sh
python -B image_metadata_strip.py < strip-request.json > strip-receipt.json
```

Then save this as `label-request.json` and feed it the manifest from the strip stage:

```json
{
  "request_id": "label-001",
  "input_manifest": "example-stripped/metadata-strip-manifest.json",
  "output_dir": "example-labeled",
  "overwrite": false,
  "metadata": {
    "creator": "Example creator",
    "software": "image-data-transformation-tools"
  }
}
```

```sh
python -B image_metadata_add.py < label-request.json > label-receipt.json
```

The captured strip receipt included `"status": "STRIPPED", "stripped": 1`; the add receipt included `"status": "ADDED", "added": 1`. Both metadata manifests recorded `pixel_verified: true` and matching source and output decoded pixel hashes. The final PNG contained the example creator field. Metadata minimization does not anonymize an image: its pixels can still identify people or places, and receipts and manifests can contain local paths.

## Which receipt did you get?

- **`CONVERTED`** comes from this converter. Read `converted`, `skipped_existing`, and the manifest before deciding what happened.
- **`PREPARED_CONTRACT_ONLY`** comes from the [Lattice Image Data Adapter](../lattice-image-data-adapter/README.md). It packages the request and writes no derivative.
- **`REFUSED`** in converter JSON mode exits with code 2. A failure is not a rollback guarantee; inspect the output before retrying. A batch can report `PARTIAL` if an earlier job completed.

## Test

```sh
python -B -m unittest discover -s tests -v
python -B image_derivative_test_harness.py
```

The worked chain and all 14 tests passed on Linux with Python 3.12.16 and Pillow 13.0.0. This is a local prototype result, not cross-platform validation.

[Back to Ready-Made Tools](../README.md) · [MIT license](../LICENSE)
