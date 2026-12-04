"""Research model: evaluate caller-supplied evidence claims, not attestations.
No filesystem access, decoding, journal validation, or recovery authorization.
"""
from collections import Counter

INVENTORY = (("sqlite", "snapshot.sqlite3"), ("jsonl", "snapshot.jsonl"), ("xml", "snapshot.xml"))
UNAVAILABLE = "UNAVAILABLE"
EARLY = ("MISSING", "POLICY_DENIED", "OBJECT_UNVERIFIED")
LATE = ("DECODE_REFUSED", "REPLAY_REFUSED", "ELIGIBLE_CLAIM")
MAX_SIZE = 2**63 - 1


class EvidenceRejected(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise EvidenceRejected(reason)


def sha(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def size(value):
    return type(value) is int and 0 <= value <= MAX_SIZE


def unavailable(value):
    return type(value) is str and value == UNAVAILABLE


def evaluate(generation, manifest_sha, expected_logical_sha, inventory, claims):
    """Return a detached claim assessment; never an authorization decision.

    Inventory: exact tuple of (kind, fixed_filename, expected_size, expected_sha).
    Claims: exact tuple of (kind, generation, manifest_sha, descriptor_size,
    descriptor_sha, terminal_state, observed_size, observed_sha, logical_sha).
    All metadata is caller-asserted. A claim cannot prove the named stage occurred.
    No policy choice here supersedes the original DWSK contract.
    """
    require(type(generation) is str and 0 < len(generation) <= 256, "GENERATION")
    require(sha(manifest_sha) and sha(expected_logical_sha), "DIGEST")
    require(type(inventory) is tuple and len(inventory) == 3, "INVENTORY")
    descriptors = {}
    fixed = dict(INVENTORY)
    for row in inventory:
        require(type(row) is tuple and len(row) == 4, "DESCRIPTOR")
        kind, filename, expected_size, expected_sha = row
        require(type(kind) is str and kind in fixed and kind not in descriptors, "DESCRIPTOR_KIND")
        require(type(filename) is str and filename == fixed[kind] and size(expected_size) and sha(expected_sha), "DESCRIPTOR_FIELDS")
        descriptors[kind] = (expected_size, expected_sha)
    require(type(claims) is tuple and len(claims) <= 3, "CLAIMS")
    observed = {}
    for row in claims:
        require(type(row) is tuple and len(row) == 9, "CLAIM_SHAPE")
        kind, gen, manifest, declared_size, declared_sha, state, actual_size, actual_sha, logical = row
        require(type(kind) is str and kind in descriptors and kind not in observed, "CLAIM_KIND")
        require(type(gen) is str and gen == generation and sha(manifest) and manifest == manifest_sha, "CLAIM_SCOPE")
        require(size(declared_size) and sha(declared_sha) and (declared_size, declared_sha) == descriptors[kind], "CLAIM_DESCRIPTOR")
        require(type(state) is str and state in EARLY + ("BYTE_MISMATCH",) + LATE, "CLAIM_STATE")
        if state in EARLY:
            require(all(unavailable(v) for v in (actual_size, actual_sha, logical)), "CLAIM_STAGE")
        else:
            require(size(actual_size) and sha(actual_sha), "OBSERVED_BYTES")
            matches = (actual_size, actual_sha) == descriptors[kind]
            require(matches == (state != "BYTE_MISMATCH"), "BYTE_CONTRADICTION")
            if state == "ELIGIBLE_CLAIM":
                require(sha(logical), "LOGICAL_DIGEST")
            else:
                require(unavailable(logical), "CLAIM_STAGE")
        observed[kind] = (state, logical)
    rows = tuple((kind,) + observed.get(kind, ("UNOBSERVED", UNAVAILABLE)) for kind, _ in INVENTORY)
    counts = Counter(logical for _, state, logical in rows if state == "ELIGIBLE_CLAIM")
    matching = tuple(kind for kind, state, logical in rows if state == "ELIGIBLE_CLAIM" and logical == expected_logical_sha)
    dissent = tuple(kind for kind, state, logical in rows if state == "ELIGIBLE_CLAIM" and logical != expected_logical_sha)
    if len(matching) >= 2:
        agreement = "MATCHING_QUORUM_CLAIM"
    elif any(n >= 2 for n in counts.values()):
        agreement = "NONMATCHING_QUORUM_CLAIM"
    else:
        agreement = "NO_QUORUM_CLAIM"
    states = tuple(state for _, state, _ in rows)
    holds = tuple(reason for condition, reason in (
        ("POLICY_DENIED" in states, "POLICY_DENIAL_REVIEW"),
        ("UNOBSERVED" in states or "OBJECT_UNVERIFIED" in states, "INCOMPLETE_EVIDENCE_REVIEW"),
        (bool(dissent), "DISSENT_REVIEW"),
    ) if condition)
    return {"classification": "SYNTHETIC_CLAIM_ASSESSMENT", "agreement": agreement,
            "representations": rows, "matching_kinds": matching, "dissenting_kinds": dissent,
            "review_holds": holds, "recovery_authority": "NOT_EVALUATED",
            "provenance": "NOT_ESTABLISHED"}
