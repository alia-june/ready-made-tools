# lattice-image-data-adapter

A runnable, offline Python command-line program. It checks the JSON envelope,
required fields, and registered operation name; then it wraps the image-tool
request in the staged Lattice Python Front API format and emits a JSON receipt.
It does not validate the operation-specific fields of the inner image request
or invoke the image tool.

## What it does

The adapter accepts one strict JSON object on standard input and returns one
strict JSON object on standard output. It has a finite registry of data-only
operation names:

| Adapter operation | Existing image-tool request it carries |
| --- | --- |
| `CONVERT` | `image_codec_converter.py` request |
| `BATCH_CONVERT` | `image_conversion_batch.py` request |
| `STRIP_METADATA` | `image_metadata_strip.py` request |
| `ADD_METADATA` | `image_metadata_add.py` request |

It preserves the image request under `lattice_request.inputs.data.image_request`
and emits the documented Lattice front-channel structure: `generic`, `data`,
`meta`, and `other`. `other` contains an explicit `SENTINEL_UNRECORDED` value,
not JSON `null`.

## Honest boundary

This package is not the Lattice runtime and is not an image-processing runner.
Its data shape follows the staged
[Lattice Python Front API v0.7.1 overview](https://github.com/alia-june/this-repository-machine-interface/blob/staging/lattice-python-v0.7.1-recursive-2026-11-08/staging/lattice-python-v0.7.1-recursive-2026-11-08/PROJECT_README_v0_7_1.md).
That material identifies its Python implementation as a local, staged reference
and does not provide the archive or a registered image operation. Accordingly,
each successful adapter result
is `PREPARED_CONTRACT_ONLY`, reports zero network actions and zero image-tool
invocations, and records `LATTICE_RUNTIME_UNAVAILABLE`. Nothing is sent to a
host, and no executable path or command can be supplied by the request.

The adapter refuses duplicate JSON keys, non-UTF-8 input, native JSON `null`,
floats, unknown protocols, and operations outside its fixed registry. It does
not claim authentication, authorization, provenance, or successful Lattice
execution.

## Request

```json
{
  "protocol": "LATTICE_IMAGE_DATA_ADAPTER_V0_1",
  "request_id": "image-adapter-001",
  "operation": "CONVERT",
  "image_request": {
    "input_dir": "D:\\Images Source",
    "output_dir": "D:\\Images PNG",
    "codec": "png",
    "quality": 90,
    "overwrite": false
  }
}
```

## Run

```powershell
Get-Content -Raw .\request.json |
  python .\lattice_image_data_adapter.py > .\adapter-receipt.json
```

The prepared `lattice_request` may only be given to a separately obtained,
trusted local Lattice front implementation after that implementation and its
operation registry have been independently checked. This adapter itself has no
transport or invocation mode.

## Expected receipt excerpt

A successful request produces the following fields (excerpt; not a captured run):

```json
{
  "status": "PREPARED_CONTRACT_ONLY",
  "network_actions": 0,
  "image_tool_invocations": 0,
  "lattice_runtime": {
    "status": "UNAVAILABLE",
    "code": "LATTICE_RUNTIME_UNAVAILABLE"
  }
}
```

Compare this with the [image converter's receipt](../image-data-transformation-tools/README.md#worked-example-one-image-one-receipt). The adapter prepares a request and does not create an image derivative or conversion manifest.

## Test

```powershell
python -m unittest discover -s .\tests -v
```

## License

This package is distributed under the repository-root [MIT License](../LICENSE).
