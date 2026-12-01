"""Private candidate: bounded, non-introspective Python type descriptor."""
from collections import deque

_MAX_REASON_CHARS = 256
_TYPES = (
    (type(None), "NoneType", "builtins"),
    (str, "str", "builtins"), (bytes, "bytes", "builtins"),
    (int, "int", "builtins"), (float, "float", "builtins"),
    (bool, "bool", "builtins"), (complex, "complex", "builtins"),
    (dict, "dict", "builtins"), (list, "list", "builtins"),
    (tuple, "tuple", "builtins"), (set, "set", "builtins"),
    (frozenset, "frozenset", "builtins"),
    (deque, "deque", "collections"), (bytearray, "bytearray", "builtins"),
)


def describe(value, reason="descriptor requested"):
    """Return fresh metadata without inspecting the object's content or hooks.

    Reason must be an exact string of at most 256 code points. It is echoed,
    not sanitized; supply only non-sensitive, trusted diagnostic text.
    This primitive assumes a trusted interpreter and is not a sandbox.
    """
    if type(reason) is not str:
        raise TypeError("reason must be an exact str")
    if len(reason) > _MAX_REASON_CHARS:
        raise ValueError("reason exceeds 256 code points")
    cls = type(value)
    name, module = "opaque", "<omitted>"
    for known, known_name, known_module in _TYPES:
        if cls is known:
            name, module = known_name, known_module
            break
    return {"descriptor_type": "copy_descriptor", "python_type": name,
            "module": module, "reason": reason, "repr_preview": "<omitted>"}
