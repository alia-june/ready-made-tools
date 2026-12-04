"""Deterministic stratified selection with caller-supplied strata and stable IDs."""
from collections import Counter, defaultdict
from hashlib import sha256
import json


def select(records, *, seed: str, maximum_per_stratum: int):
    """Select from (stratum, record_id) pairs and return ranks and population counts."""
    if type(maximum_per_stratum) is not int or maximum_per_stratum < 0:
        raise ValueError("maximum_per_stratum must be a nonnegative integer.")
    if not isinstance(seed, str):
        raise ValueError("seed must be a string.")
    strata = defaultdict(list)
    seen = set()
    for stratum, record_id in records:
        if not isinstance(stratum, str) or not isinstance(record_id, str) or not record_id:
            raise ValueError("Expected string strata and nonempty string record IDs.")
        identity = (stratum, record_id)
        if identity in seen:
            raise ValueError("Duplicate record within a stratum.")
        seen.add(identity)
        material = json.dumps([seed, record_id, stratum], separators=(",", ":")).encode("utf-8")
        strata[stratum].append((sha256(material).hexdigest(), record_id))
    populations = Counter({stratum: len(items) for stratum, items in strata.items()})
    selected = [
        {"stratum": stratum, "record_id": record_id, "selection_rank": rank}
        for stratum in sorted(strata)
        for rank, record_id in sorted(strata[stratum])[:maximum_per_stratum]
    ]
    return {"rank_scheme": "json-tuple-sha256/1", "selected": selected,
            "populations": dict(sorted(populations.items()))}
