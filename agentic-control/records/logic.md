# Operational logic (candidate)

`GateEffect(tx) => DurablePrepare(tx) AND ExactApprovedAction(tx) AND ValidOneStepHistory(tx) AND LiveGateClockCheck(tx) AND AtomicGateCommit(tx)` within the defined mock model. Required evidence cannot be waived by a sentinel PASS. No valid retained prefix => no new gate effect. Pending => no second prepare. Receipt retrieval != execution. Mock record != completion. Joint rollback violates the assumption of a retained anchor. Causal order is not established solely by signed time claims. These are design invariants, not formal verified theorems.

## v0.12 update

Retire(tx) requires expired pending approval AND valid exact Operator recovery command AND no gate effect AND atomic tombstone. Retire preserves verified head and budget. Witness observation requires exact same revision or next linked revision; witness receipt is not authority.


## v0.13 update

WITNESSED_MOCK_EFFECT implies accepted witness transition and verified evidence; LOCAL_COMMIT does not imply WITNESSED_MOCK_EFFECT; CHECKPOINT_MISMATCH blocks normal operations; EXPIRED_FINALIZATION blocks witness acceptance. Scope is mock effects only.


## v0.14 update

STAGE != COMMIT; ABORT != REVERSAL; ARCHIVE != RESTORE; SIGNED_HISTORY != CURRENT_HISTORY; GATE_PROPOSAL != AUTHORIZATION; MISSING_PINNED_PREFIX -> REJECT.


## v0.15 update

LOCAL_HEAD != ANCHOR_HEAD -> BLOCK. VALID_SIGNATURE != VALID_TRANSITION. ANCHORED_EFFECT requires exact independently accepted journal history. Anchor PASS is not authorization. Joint rollback can satisfy equality and therefore remains open.


## v0.16 update

ALIGN := exact head and seq equality. LOCAL_ONE_AHEAD := seq local = seq anchor+1 and exact retained prefix. ADVANCE requires trusted operator role, signature binding exact next entry, current original transition validity and valid reconciliation window. All other mismatch modes block. Recovery != reset; candidate != anchored effect.

## v0.17 update

New capacity <= max(0, verified old budget - reserve). New permitted actions subset old; denied actions superset old; same mandatory predicates. Source head exact and source resolved; signed transition; exact one-step candidate; no observed tx/challenge reuse; valid signed commit and approval at acceptance; otherwise block. Registry records are mock only.


## v0.18 update

Within one intact authority, select at most one successor; accept only exact next signed record from that successor, with exact fence/head and verified policy, evidence and validity. Unknown/mismatch -> no protected record.


## v0.19 — tranche 55 cutoff

WITNESSED_EFFECT requires exact prefix + valid authority record + current approval + exact witness commit. MISMATCH -> BLOCK. Joint rollback can defeat freshness.


## Tranche 55 post-freeze assurance supplement

VALID_AT_INSPECTION != VALID_AT_COMMITMENT; DISTINCT_ROLES require DISTINCT_KEYS; FINDING_REPRODUCED != PREVENTION_PASS.
