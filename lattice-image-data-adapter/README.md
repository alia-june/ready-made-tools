# Lattice Image Data Adapter

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

**Runnable Python prototype · Standard library only · Request preparation**

Use this command-line tool to see how an image operation is represented at the Lattice front interface. Give it one JSON request on standard input. It checks the request envelope and returns one JSON receipt on standard output, with the original image payload wrapped in the staged Lattice format.

```text
request.json --> validate envelope --> prepared Lattice request + receipt
                                         |
                                         +--> stops here: no runtime call or image operation
```

If you want to create an image derivative, use the [Image Data Transformation Tools](../image-data-transformation-tools/README.md) instead. Their converter opens source images and writes a derivative tree and manifest. This adapter does not.

## 1. Prepare a conversion request

From this directory, save the following as `request.json` in UTF-8 without a byte-order mark. The sample paths do not need to exist; the adapter treats them as strings. No image, Pillow install, account, or Lattice service is needed.

```json
{
  "protocol": "LATTICE_IMAGE_DATA_ADAPTER_V0_1",
  "request_id": "image-adapter-001",
  "operation": "CONVERT",
  "image_request": {
    "input_dir": "./sample-source",
    "output_dir": "./sample-png",
    "codec": "png",
    "quality": 90,
    "overwrite": false
  }
}
```

On a POSIX shell or Windows Command Prompt:

```sh
python -B lattice_image_data_adapter.py < request.json > adapter-receipt.json
python -m json.tool adapter-receipt.json
```

In PowerShell, use Command Prompt for the file redirection so Python reads the original input bytes:

```powershell
cmd /c "python -B lattice_image_data_adapter.py < request.json > adapter-receipt.json"
python -m json.tool adapter-receipt.json
```

The shell writes the receipt file. The adapter itself does not open either folder, make `sample-png`, or produce a conversion manifest.

## 2. Read the receipt before doing anything else

Selected fields from a captured run, formatted for readability:

```json
{
  "status": "PREPARED_CONTRACT_ONLY",
  "request_id": "image-adapter-001",
  "network_actions": 0,
  "image_tool_invocations": 0,
  "lattice_runtime": {
    "status": "UNAVAILABLE",
    "code": "LATTICE_RUNTIME_UNAVAILABLE"
  }
}
```

Exit **0** means the request was prepared. It does not mean the conversion succeeded. `UNAVAILABLE` is the adapter's stated runtime boundary, not the result of probing a service.

Inside `lattice_request.inputs`:

| Channel | What the example carries |
| --- | --- |
| `generic` | `image_operation: CONVERT` and the registered tool label `image_codec_converter.py` |
| `data` | `image_request`, the original object with all its values intact |
| `meta` | `mode: contract-only` and the source protocol and project |
| `other` | An explicit `SENTINEL_UNRECORDED` value |

The tool label comes from a fixed registry. It is not a caller-supplied command or executable path.

## 3. See what is refused and what is passed through

Change only the top-level operation from `CONVERT` to `RESIZE` and rerun the first command. It exits **2** and prints a refusal on standard output, not standard error. Selected fields from the captured refusal:

```json
{
  "status": "REFUSED",
  "code": "UNREGISTERED_IMAGE_OPERATION",
  "detail": "operation is not in the finite adapter registry"
}
```

There is no `lattice_request` in a refusal. Read the receipt before running another command if you also need the process exit status.

Now restore `CONVERT` and set the inner `quality` to the integer `101`. The adapter still returns `PREPARED_CONTRACT_ONLY` and passes 101 through unchanged. The [converter source](../image-data-transformation-tools/image_codec_converter.py) checks the 1–100 range. This is the difference between a valid envelope and a valid conversion request.

## Contract and limits

| Registered operation | Tool label in the prepared request |
| --- | --- |
| `CONVERT` | `image_codec_converter.py` |
| `BATCH_CONVERT` | `image_conversion_batch.py` |
| `STRIP_METADATA` | `image_metadata_strip.py` |
| `ADD_METADATA` | `image_metadata_add.py` |

Input is capped at 1 MiB. The adapter refuses malformed or non-UTF-8 input, duplicate object keys, native JSON nulls, floats, unknown protocols, unregistered operations, and missing or empty required fields. This validation does not establish authentication, authorization, provenance, or operation-specific correctness. The receipt preserves the inner request, so check it for personal paths or metadata before sharing.

The shape follows the staged [Lattice Python Front API v0.7.1 overview](https://github.com/alia-june/this-repository-machine-interface/blob/staging/lattice-python-v0.7.1-recursive-2026-11-08/staging/lattice-python-v0.7.1-recursive-2026-11-08/PROJECT_README_v0_7_1.md). This package supplies no transport, runtime implementation, or runtime operation registration. A separate trusted implementation and registry must be verified before any handoff.

## Test

```sh
python -B -m unittest discover -s tests -v
```

The five tests cover operation mapping, payload preservation, refusal receipt shape, duplicate keys, and the numeric/null restrictions. The CLI examples above were checked in an isolated Linux run; they do not claim Windows execution or image-processing coverage.

[Back to Ready-Made Tools](../README.md) · [MIT license](../LICENSE)
