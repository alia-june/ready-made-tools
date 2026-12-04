"""Research-only admission proposal. No I/O or recovery authority."""
import unicodedata

FILES = {"sqlite": "snapshot.sqlite3", "jsonl": "snapshot.jsonl", "xml": "snapshot.xml"}

class AdmissionRejected(ValueError):
    pass


def digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def admit_manifest(manifest):
    """Admit descriptors only, never filesystem objects. Input already parsed."""
    if type(manifest) is not dict or set(manifest) != {"format", "generation", "created_at", "logical_digest", "representations"}:
        raise AdmissionRejected("manifest shape")
    if manifest["format"] != "DWSK-SNAPSHOT-1" or not digest(manifest["logical_digest"]):
        raise AdmissionRejected("format or digest")
    for field in ("generation", "created_at"):
        if type(manifest[field]) is not str or not manifest[field]:
            raise AdmissionRejected("required text field")
    generation = manifest["generation"]
    if generation.startswith(".") or any(c in generation for c in "/\\:\x00"):
        raise AdmissionRejected("generation name")
    reps = manifest["representations"]
    if type(reps) is not dict or set(reps) != set(FILES):
        raise AdmissionRejected("representation inventory")
    admitted = []
    for kind, name in FILES.items():
        spec = reps[kind]
        if type(spec) is not dict or set(spec) != {"file", "sha256", "size"}:
            raise AdmissionRejected("descriptor shape")
        if type(spec["file"]) is not str or spec["file"] != name:
            raise AdmissionRejected("representation filename")
        if not digest(spec["sha256"]) or type(spec["size"]) is not int or not 0 <= spec["size"] <= 2**63-1:
            raise AdmissionRejected("descriptor digest or size")
        admitted.append((kind, name, spec["sha256"], spec["size"]))
    return tuple(admitted)


def admit_record_keys(rows):
    """Reject duplicate keys before conversion to a replay comparison map."""
    if type(rows) is not list:
        raise AdmissionRejected("record inventory")
    seen = set()
    for row in rows:
        if type(row) is not dict or set(row) != {"key", "value"}:
            raise AdmissionRejected("record shape")
        key = row["key"]
        if type(key) is not str or not key:
            raise AdmissionRejected("record key")
        normalized = unicodedata.normalize("NFC", key)
        if normalized in seen:
            raise AdmissionRejected("duplicate record key")
        seen.add(normalized)
    return len(seen)
