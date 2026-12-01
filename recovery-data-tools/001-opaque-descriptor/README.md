# Opaque Python descriptor

`describe(value, reason="descriptor requested")` returns a fresh five-field record identifying exact supported built-in types and `collections.deque`; other types are opaque. It does not traverse the object, read custom metadata, call representation hooks or return pointer addresses.

The reason must be an exact string of at most 256 Unicode code points; it is echoed, not sanitized. Supply only non-sensitive diagnostic text. Type information itself is disclosed. Requires a trusted interpreter. This is not a sandbox, safe-copy engine or identity attestation.

Run `python -m unittest -v` in this directory (6 test methods).
