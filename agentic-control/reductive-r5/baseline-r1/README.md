# Agentic Control — Reductive Hardening R1

**Experimental, synthetic-only research profile. NOT a security product. Production hold remains.** No real tools, secrets, personal data, or external actions. This is a separate assurance experiment after the tranche-55 freeze, not a patch of v0.19, not a migration, and not tranche 56.

## Design

Start from a fresh, pinned synthetic genesis with six distinct public keys (Operator, four sentinel roles, witness). The only modeled effect is `mock_write` on `sample`. The host must provision and protect the keys, database, trusted clock and configuration. The sentinel reports are signed inputs; the test harness uses locally generated fixture keys and does not establish separate privilege domains or general semantic correctness. Scope, budget and authorization are independently checked by the ledger implementation even if all reports say PASS.

No live predecessor import, historical branch resumption, successor provisioning interface, policy updates, key rotation, external dispatcher or automated recovery. The effect is the terminal signed `EFFECT_RECORDED` row itself, not a real action. All history validation and ledger insertion share a single SQLite write transaction. The caller supplies the same exact canonical envelope to retrieve the original receipt; whitespace and key order do not matter. A different packet under an existing transaction identifier is rejected. A validly signed approval with invalid sentinel evidence, expiry, scope or budget can produce a permanent `BLOCKED` row. Invalid approval or operational error can reject before a terminal row is written. A crash without a committed row permits explicit resubmission; there is no automatic redispatch. Existing receipts after expiry are historical, not fresh authorization.

## Run

From this directory in an isolated disposable environment (Python 3.13.5 / cryptography 46.0.4 tested):

```sh
python -m venv .venv
# activate the venv for your platform
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

On Windows use `.venv\Scripts\python.exe` in place of `python` after creating the environment; no privileged Linux integration tests are required. See `tests/test_reduced.py` for the executable fixtures. Verify SHA256SUMS before creating a local environment.

## Results

45 new cases passed, including 2 known-limitation demonstrations (not prevention). 53 baseline elementary tests passed and 4 baseline finding tests reproduced the original defects. No complete baseline regression was rerun. 15 distinct key-role pairs rejected; 16 sentinel PASS/FAIL vectors checked; 28 non-PASS combinations, 4 missing-report and 4 forged-report cases; 512 malformed inputs; 200 modeled operations; 16 same-request concurrent callers; 12 competing budget requests; actual child-process termination before and after commit. See raw validation logs.

## Limitations

- H55-E01's particular live-predecessor race is absent by construction in this fresh-genesis profile, not fixed for the original architecture. No predecessor continuity guarantee is provided. Source mutation test covers only mutation of the caller's input configuration object, not a compromised host.
- H55-E02's six-role aliases are rejected in this profile, not fixed in frozen v0.19. No real key custody, proof of possession for all roles, rotation or OS isolation is established.
- Tail deletion/rollback and independent duplicate provisioning remain demonstrated weaknesses. Signatures do not establish freshness. This is one trusted database, not a distributed authority.
- A valid approval combined with invalid/missing reports can permanently consume that transaction ID; this is a deliberate integrity-over-availability choice and can enable denial of service if an adversary can submit such an envelope. Invalid approvals do not consume identities. No automatic reset or pruning. 256 total records (including blocks) before fail-closed exhaustion; historical reconstruction is linear per request and aggregate runtime may be quadratic.
- Clock checks occur within the transaction, including immediately before commit; strict expiry at the physical commit instant is not proven. Wall-clock trust, power-loss behavior, filesystem tampering and malicious host access are outside assurance. A transient exception may return an uncertain outcome; query by replaying the identical envelope, not by generating a new action.
- No production readiness, universal non-bypassability, distributed exactly-once effects, LLM intent equivalence, or independent deployed sentinels claimed. Publication/licensing pending. The original research package is unchanged.
