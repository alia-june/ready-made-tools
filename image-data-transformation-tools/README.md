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
