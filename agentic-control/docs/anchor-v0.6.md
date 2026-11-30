# v0.6 control-plane boundary

## Trust model

The trusted host provisions the evaluator manifest and its pin, initializes the checkpoint store and pins its administrative public key. Administrative signing is logically external to the controller. The anchor is assumed independently protected from the operational store attacker; this implementation does not enforce that assumption with OS identities. All compliant writers serialize via the anchor database transaction. No agent obtains admin authority from a sentinel result, a health result, a checkpoint match, or a successful commitment.

## Transition protocol

1. Acquire checkpoint write lock. Verify manifest and operational fingerprint against current head.
2. For administration, verify signature and exact head/session binding, strict expiry and operation-specific schema.
3. Enter operational write transaction. Verify actual row fingerprint again under operational lock. Perform independent policy, state and sentinel checks as required by operation. Record full signed evidence on successful commitment; record signed commands for administration. Enforce state cap.
4. Compute fingerprint of exact new row, commit operational state. Update checkpoint sequence and expected fingerprint, and new admin key if rotating. Commit checkpoint.
5. Return result only after both commits. A cross-store interruption with a changed row yields mismatch and quarantine. This protocol sacrifices availability rather than claiming cross-store atomicity. No automatic repair or retry of effects.

## Supervisory sentinel (reference function)

`supervise()` verifies checkpoint, session, health, predicate registry and current evaluator availability. Returns `OBSERVED_HEALTHY` or `UNAVAILABLE_OR_INVALID`, always `authorization: false`. It has no policy mutation, signing or effect route. A healthy observation is not a lease and does not replace commitment/dispatch rechecks. The function still runs in the controller process; independent supervision is deferred.

## Prospective hardening obligations

- Protected checkpoint service with authenticated monotonic sequence, deployment identity, signed responses and explicit recovery protocol; no shared rollback domain.
- OS-enforced service accounts and access-control matrix; separate evaluator signing keys from controller identity; evaluator-key rotation, revocation, epoch migration and proof of possession.
- Authenticate principal and administrative transport. Bound request parsing, process trees and resources. Test actual direct tool and storage bypass under untrusted OS identity.
- External effect ledger and reconciliation, independent completion evidence, scoped resource identity, retention/tombstone semantics, secure backup and fault tolerance.
- Review canonical contract schema and reconcile the public draft frontend before integration.
