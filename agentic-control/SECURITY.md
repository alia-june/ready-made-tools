# Security status — v0.19 (tranche 55)

> **External sandbox required for v0.19.** Run this experimental code only inside a separately enforced, disposable sandbox. Its internal checks do not provide isolation. Do not provide real credentials, personal data, production resources, or access to real external effects.

**HIGH-RISK RESEARCH PROTOTYPE — PRODUCTION RELEASE HOLD.**

This repository is a source-review candidate, not a production security control or a deployed service. Use only synthetic inputs and mock effects in an isolated disposable environment. Do not place real credentials, personal data, production workloads or irreversible external operations behind these controls. A signed receipt is not proof of correctness; a passing test may deliberately reproduce a vulnerability.

## Open release blockers

**H55-E01 (high, release blocker): predecessor validation/commit race.** In final_witness.py:65, verify_export uses source_summary in fencing.py. Its locks are released when the function returns. Before final_witness.py:77 commits, the injected deterministic hook at line 75 advances the predecessor through the valid source workflow. Witness returns a signed receipt for selection (seq 0) and, separately, a protected mock effect (seq 1); the next checkpoint read rejects the diverged predecessor. Tests: test_finding_predecessor_change_after_validation and test_finding_predecessor_change_before_effect_commit. This is controlled interleaving, not a measured production exploit. It requires the predecessor writer to remain available, already a documented limitation. Repair proposal: authoritative predecessor writer fencing, or one transaction protocol retaining a valid source guard through witness commit, with globally specified lock order and crash reconciliation. A second pre-commit check alone does not remove the race. Acceptance: both interleavings reject before a signed receipt can be committed; no double effects, deadlocks or authority expansion.

**H55-E02 (high, release blocker): key-role aliasing.** final_witness.py:20 rejects authority-key reuse only. Provisioning accepts both Operator and registry keys. Tests: test_finding_witness_operator_key_reuse and test_finding_witness_registry_key_reuse. This is a provisioning/configuration integrity defect; no claim that an unauthenticated remote actor can change a provisioned key. Repair proposal: pinned cross-role key inventory including all source, successor, sentinel, Operator and witness keys; validate at provisioning, reopening and selection, and require proof of possession/rotation policy. Acceptance: reject aliases before state change, maintain role integrity across transitions and configuration changes.

Known limitations remain: joint rollback, globally unique provisioning, physical writer revocation, independent host/process deployment, repeated epochs, time trust and resource/retention limits. The complete regression run closes the prior 168-test revalidation gap only; it does not prove production security. No repairs were made to the frozen kernel; further source modification requires explicit scope authorization. Construction remains frozen at tranche 55.

## Testing and reporting

The supplemental harness deliberately reproduces both findings. It uses synthetic local fixtures. Do not run privileged tests on a production or shared host. No dedicated vulnerability reporting channel has been supplied; the project owner should establish one before public release. Do not post secrets or sensitive exploit evidence in a public issue.
