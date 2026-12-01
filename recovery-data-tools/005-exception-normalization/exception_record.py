"""Normalize exact exception types without reading exception attributes."""


def normalize_exception(error):
    cls = type(error)
    for known, kind, name in (
        (TimeoutError, "timeout_error", "TimeoutError"),
        (PermissionError, "security_error", "PermissionError"),
        (ValueError, "validation_error", "ValueError"),
        (TypeError, "validation_error", "TypeError"),
        (KeyError, "validation_error", "KeyError"),
        (OSError, "resource_error", "OSError"),
        (MemoryError, "resource_error", "MemoryError"),
        (RuntimeError, "execution_error", "RuntimeError"),
        (Exception, "execution_error", "Exception"),
    ):
        if cls is known:
            break
    else:
        kind, name = "unknown_error", "opaque"
    return {"class": kind, "safe_message": kind + ": " + name,
            "source": name, "recoverable": False}
