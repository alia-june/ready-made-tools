# image-data-transformation-tools

Small local, JSON-in/JSON-out tools for making image derivatives and applying
bounded metadata changes. The package is intentionally offline: it does not
upload, publish, inspect remote repositories, or store credentials.

PNG is the default output codec because it is lossless, broadly supported, and
retains alpha. WebP is an explicit optional output codec. Source images are
never overwritten.

## Included tools

| File | Purpose |
| --- | --- |
| `image_codecs.py` | Codec capability layer for PNG and WebP. |
| `image_codec_converter.py` | Creates a selected-codec derivative tree and `conversion-manifest.json`. |
| `image_conversion_batch.py` | Runs a set of independent conversion jobs from one JSON request. |
| `image_metadata_strip.py` | Produces a separate metadata-minimized derivative tree from a manifest. |
| `image_metadata_add.py` | Adds a constrained metadata profile to a separate derivative tree. |
| `image_derivative_test_harness.py` | Emits one JSON receipt for the offline test suite. |

The metadata stages accept only `title`, `description`, `creator`, `rights`,
and `software`. They preserve decoded pixels and dimensions, and each stage
writes a new manifest recording file hashes and the selected codec.

## Install

```powershell
python -m pip install -r requirements.txt
```

## Convert an image tree

Create `conversion-request.json`:

```json
{
  "request_id": "convert-001",
  "input_dir": "D:\\Images Source",
  "output_dir": "D:\\Images PNG",
  "codec": "png",
  "quality": 90,
  "overwrite": false
}
```

Then run:

```powershell
Get-Content -Raw .\conversion-request.json |
  python .\image_codec_converter.py --json > .\conversion-receipt.json
```

Omit `codec` to use PNG. Set `"codec": "webp"` only when a WebP derivative
tree is intended. `quality` is recorded for both codecs and affects WebP.

## Worked example: one image, one receipt

Put one synthetic image named `sample.bmp` in the input folder. Use the conversion request above with PNG as the codec and a new, separate output folder. After a successful first run, expect this layout:

```text
Images Source/
  sample.bmp
Images PNG/
  sample.png
  conversion-manifest.json
```

Expected receipt excerpt for this example (illustrative, not a captured run):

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

The receipt summarizes the job. The manifest's `records` entry pairs the `source` and `output` paths and carries their `source_sha256` and `output_sha256` digests. Compare those fields to identify the exact files involved. Review paths before sharing a receipt or manifest, since they can expose local folder names.

## Strip metadata

```json
{
  "request_id": "strip-001",
  "input_manifest": "D:\\Images PNG\\conversion-manifest.json",
  "output_dir": "D:\\Images PNG - Stripped",
  "overwrite": false
}
```

```powershell
Get-Content -Raw .\strip-request.json |
  python .\image_metadata_strip.py > .\strip-receipt.json
```

## Add a constrained metadata profile

```json
{
  "request_id": "label-001",
  "input_manifest": "D:\\Images PNG - Stripped\\metadata-strip-manifest.json",
  "output_dir": "D:\\Images PNG - Labeled",
  "overwrite": false,
  "metadata": {
    "creator": "Example creator",
    "software": "image-data-transformation-tools"
  }
}
```

```powershell
Get-Content -Raw .\label-request.json |
  python .\image_metadata_add.py > .\label-receipt.json
```

## Test

```powershell
python .\image_derivative_test_harness.py > .\test-receipt.json
python -m unittest discover -s .\tests -v
```

The tests use temporary images and no network service.

## License

This tool is distributed under the repository-root [MIT License](../LICENSE).
