# Agentic Control — Reductive R3

**Experimental synthetic research only. Production gate locked. No real external actions, secrets, or production security enforcement.** See SECURITY.md. R1, R2 and the v0.19 baseline are preserved; this is not a publication review.

## Purpose and boundary

R3 replaces the caller-supplied checkpoint of the R2 reference interface with a durable checkpoint custodian. It retains the exact pending request before candidate submission, reconstructs the accepted journal independently of candidate decision logic, and accepts only the next verified receipt. R2 is a candidate producer in this profile. Its `EFFECT_RECORDED` rows are not R3 accepted mock effects. The R3 accepted table counts historical verified candidate records, not a new action performed at acceptance. Nothing dispatches to an external service.

The custodian is a local trusted-host Python component with a separate SQLite database, not an authenticated or isolated service. It uses the existing R2 oracle and common dependencies. A trusted host must hold the database and configuration, control access to the candidate interface, and establish unique provisioning. This prototype has no new custodian signing key; returned receipts are R2 receipts and are not proof of custody acceptance outside the custodian. Joint rollback and duplicate provisioning remain reproducible. Do not mistake a second database for a separate administrative domain.

## State and operation semantics

- `stage(raw)`: validate exact signed approval; check retained history against candidate; durably retain one pending canonical request. No candidate submission. An identical pending request is idempotent. A historical exact request returns its existing receipt if candidate head is aligned.
- `commit(raw)`: explicitly submit the exact pending request only if candidate head still equals the accepted head; verify the receipt and reconstruct the full proposed history; atomically append and clear pending in the custody database.
- `recover(raw)`: never call candidate submission; require exact pending request and exactly one existing candidate extension. Reconstruct, append to custody and clear pending. Recovery is read-only **with respect to the candidate**, not the custody ledger. A historically authorized receipt can be accepted after its original approval expires; that does not authorize any new action. No automatic retry, reset, or skip.
- `receipt(raw)`: historical lookup only, without candidate access. `snapshot()`: read-only custody state, not proof of current candidate alignment.
- Missing candidate, divergence, oracle failure, conflicting identity or invalid receipt blocks further acceptance. A pending request can remain indefinitely blocked; there is no cancellation or bypass path.

The candidate and custody commits are not atomic together. Process termination before candidate submission leaves pending with no candidate extension; only an explicit commit of the same request can proceed. Termination after candidate commit but before custody commit leaves pending and an exact candidate extension; explicit recovery is required. Termination after custody commit leaves a historical receipt. A candidate advance after the final comparison may still occur: the previously verified receipt is historical evidence, and subsequent staging blocks on mismatch. No writer fencing or continuous current-head guarantee is established.

## Reproduce locally

Python 3.13 / cryptography 46.0.4 (pinned requirements). Use a disposable test environment with synthetic ephemeral keys. No elevated privileges are needed.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_custodian.py -v
python -m unittest discover -s tests -p test_anchored.py -v
python -m unittest discover -s tests -p test_reduced.py -v
cd comparison/v019
python -m unittest discover -s tests -v
```

41 R3 + 40 R2 + 45 R1 + 53 elementary v0.19 = 179 executed passing cases. Six deliberately reproduced rollback/duplicate-provisioning limitations across the three reductive suites are included, not successful prevention. R3 also tests a candidate advance after the final comparison to establish the narrow historical acceptance boundary. The inherited R1 suite emits SQLite unclosed-connection warnings; source is preserved unmodified. The full original 479-case v0.19 suite was not rerun.

`custodian.py` and `tests/test_custodian.py` are the new executable files. R2 kernel/oracle and R1/elementary baselines are unchanged. `records/` is current; `records-r2/` and `validation-r2/` preserve prior records. `baseline-r2/` preserves previous README, security warning and manifest (the manifest describes its original layout). `validation/r3-*.txt` are current test logs. No private keys or runtime databases are distributed. No GitHub writes or license selection. Further construction is authorized; production is not.
