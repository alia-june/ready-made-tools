# Exception normalization

`normalize_exception(error)` returns fresh fixed class, safe_message, source and recoverable fields. Exact recognized built-in exception types only; all other inputs opaque/unknown. No traceback, message, attribute, custom type metadata or error identifier. `recoverable` is always false; classification does not grant authority. This tool does not determine retry safety, catch exceptions or implement a complete recovery envelope.

Run `python -m unittest -v` (3 methods).
