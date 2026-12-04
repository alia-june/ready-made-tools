"""Research-only evidence consistency; no authentication or recovery authority."""
import hashlib

UNOBSERVED = 'UNOBSERVED'
CAP = 4096
MAX_INPUT = 8 * 1024 * 1024


class EvidenceRejected(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise EvidenceRejected(reason)


def hex_text(value, length):
    return type(value) is str and len(value) == length and all(c in '0123456789abcdef' for c in value)


def admit_context(ctx):
    # transaction, generation, manifest digest, input size, input digest,
    # worker identity digest, limit-profile digest
    require(type(ctx) is tuple and len(ctx) == 7, 'CONTEXT_SHAPE')
    tx, generation, manifest, size, input_sha, worker, limits = ctx
    require(hex_text(tx, 32), 'TRANSACTION')
    require(type(generation) is str and 0 < len(generation) <= 256 and generation.isascii() and generation.isprintable(), 'GENERATION')
    require(type(size) is int and 0 <= size <= MAX_INPUT, 'INPUT_SIZE')
    require(all(hex_text(v, 64) for v in (manifest, input_sha, worker, limits)), 'CONTEXT_DIGEST')
    return ctx


def assess(expected, observed, worker_claim, stdout, stderr, lifecycle, transport):
    """All observations are supplied by caller; no actual stage is authenticated.

    Worker claim: (context, stdout size, stdout sha256).
    Lifecycle: (DIRECT_CHILD_REAPED, exit code) or (UNREAPED, UNOBSERVED).
    Transport: COMPLETE or INCOMPLETE. Neither label is independently proven.
    Result is immutable contextual evidence, not a token or permission.
    """
    admit_context(expected)
    admit_context(observed)
    require(expected == observed, 'OBSERVATION_CONTEXT')
    require(type(worker_claim) is tuple and len(worker_claim) == 3, 'WORKER_CLAIM_SHAPE')
    claim_context, claim_size, claim_sha = worker_claim
    admit_context(claim_context)
    require(expected == claim_context, 'WORKER_CONTEXT')
    require(type(claim_size) is int and 0 <= claim_size <= CAP and hex_text(claim_sha, 64), 'CLAIM_OUTPUT')
    require(type(stdout) is bytes and type(stderr) is bytes and len(stdout)+len(stderr) <= CAP, 'OUTPUT_BUDGET')
    require(type(lifecycle) is tuple and len(lifecycle) == 2, 'LIFECYCLE_SHAPE')
    state, code = lifecycle
    require(type(state) is str and state in ('DIRECT_CHILD_REAPED', 'UNREAPED'), 'LIFECYCLE_STATE')
    if state == 'DIRECT_CHILD_REAPED':
        require(type(code) is int and -255 <= code <= 255, 'EXIT_CODE')
    else:
        require(type(code) is str and code == UNOBSERVED, 'EXIT_UNOBSERVED')
    require(type(transport) is str and transport in ('COMPLETE', 'INCOMPLETE'), 'TRANSPORT')
    actual = (len(stdout), hashlib.sha256(stdout).hexdigest())
    errors = tuple(reason for condition, reason in (
        (state != 'DIRECT_CHILD_REAPED', 'CLEANUP_UNCONFIRMED'),
        (state == 'DIRECT_CHILD_REAPED' and code != 0, 'NONZERO_EXIT'),
        (transport != 'COMPLETE', 'TRANSPORT_INCOMPLETE'),
        (bool(stderr), 'STDERR_PRESENT'),
        (actual != (claim_size, claim_sha), 'WORKER_OUTPUT_DISAGREES'),
    ) if condition)
    return ('SYNTHETIC_EVIDENCE_ASSESSMENT', expected, observed, worker_claim,
            lifecycle, transport, actual, (len(stderr), hashlib.sha256(stderr).hexdigest()),
            'HELD' if errors else 'CLAIM_CONSISTENT', errors,
            'PROVENANCE_NOT_ESTABLISHED', 'RECOVERY_AUTHORITY_NOT_EVALUATED')
