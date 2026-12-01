# Opaque Python descriptor

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You need to record the type of a value without printing the value itself.

```text
value + short reason -> type descriptor
```

## Worked example

Run this from the component folder with the local module on the import path.

```python
from opaque_descriptor import describe

record = describe({"sample": [1, 2]}, reason="before copy")
assert record["python_type"] == "dict"
assert record["repr_preview"] == "<omitted>"

print(record)
```

Expected output:

```text
{'descriptor_type': 'copy_descriptor', 'python_type': 'dict', 'module': 'builtins', 'reason': 'before copy', 'repr_preview': '<omitted>'}
```

**Boundary:** This reports a type, not an identity. The caller-provided reason is returned unchanged; use a short, non-sensitive label.

To see how objects connect, use [Bounded graph inspection](../003-graph-inspection/README.md).

## Detailed contract and verification

`describe(value, reason="descriptor requested")` returns a fresh five-field record identifying exact supported built-in types and `collections.deque`; other types are opaque. It does not traverse the object, read custom metadata, call representation hooks or return pointer addresses.

The reason must be an exact string of at most 256 Unicode code points; it is echoed, not sanitized. Supply only non-sensitive diagnostic text. Type information itself is disclosed. Requires a trusted interpreter. This is not a sandbox, safe-copy engine or identity attestation.

Run `python -m unittest -v` in this directory (6 test methods).
