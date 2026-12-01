# Exception normalization

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You already have an exception object and need a predictable diagnostic record without copying the original error message.

```text
exception object -> exact-type classification -> fixed record
```

## Worked example

Run this from the component folder with the local module on the import path.

```python
from exception_record import normalize_exception

record = normalize_exception(ValueError("sample input was invalid"))
assert record["class"] == "validation_error"
assert record["safe_message"] == "validation_error: ValueError"
assert record["recoverable"] is False

print(record)
```

Expected output:

```text
{'class': 'validation_error', 'safe_message': 'validation_error: ValueError', 'source': 'ValueError', 'recoverable': False}
```

**Boundary:** The function does not catch exceptions for you. The output is not a retry decision.

For general type labels rather than error classification, use [Opaque Python descriptor](../001-opaque-descriptor/README.md).

## Detailed contract and verification

`normalize_exception(error)` returns fresh fixed class, safe_message, source and recoverable fields. Exact recognized built-in exception types only; all other inputs opaque/unknown. No traceback, message, attribute, custom type metadata or error identifier. `recoverable` is always false; classification does not grant authority. This tool does not determine retry safety, catch exceptions or implement a complete recovery envelope.

Run `python -m unittest -v` (3 methods).
