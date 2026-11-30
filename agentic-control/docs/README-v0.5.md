# Agentic Control — Isolated Sentinel Kernel v0.5 (development candidate)

This cumulative reference model adds one-shot separate evaluator processes, Ed25519 report authentication, a pinned public-key/build manifest and a mandatory transactional recovery session to v0.4. No real external execution, sandbox, external evidence verification, or completion attestation is implemented. Production locked; not published. No license selected.

## Reproduce

Python 3.13 and cryptography 46.0.4 were used in the reference environment. Create a local virtual environment and install the candidate's dependency with `python -m pip install -r requirements.txt`, then run `python -m unittest discover -s tests -v` from this directory. Earlier v0.3/v0.4 models use the standard library; v0.5 adds cryptography. See validation for the actual run and limitations. Do not treat this version pin as a security audit of the dependency.

## Trusted-host demonstration

`provision` is a development fixture, not a production key provisioning service. It creates four distinct private keys and a public manifest; the returned SHA-256 pin must be retained through an independent trusted channel in a real deployment. No generated keys, database, private host details or tokens are distributed in this archive. Use a new directory and keep runtime state private. Example (mock effect only):

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from isolated import IsolatedKernel, provision
from kernel import Action, Policy, Contract, canonical
from dataclasses import asdict

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    a = Action('operator', 'write', 'sample', 3)
    p = Policy(1, 1, (a.key,), (), ('source','semantic','authority','integrity'), 10)
    c = Contract(1, ('sample',), ('write',), (), True)
    keys = root / 'keys'
    pin = provision(keys)
    k = IsolatedKernel.create(root/'state.db', p, c, 10, principal='operator',
                              manifest_path=keys/'manifest.json', manifest_pin=pin,
                              key_directory=keys)
    k.recover()  # mandatory for this adapter session; trusted host only
    k.approve(a, ttl=60_000_000_000)
    raw = canonical(asdict(a))
    attempt = k.begin(raw, ttl=60_000_000_000)
    reports = k.evaluate(attempt)
    decision, commitment = k.commit(attempt, reports)
    if decision.eligible and commitment:
        k.dispatch_mock(commitment.token, raw)
    print(k.reconcile(attempt))  # EXECUTED_UNVERIFIED on successful mock dispatch
```

## Boundary and limitations

- Worker subprocesses independently recompute four limited predicates from host-supplied structured snapshots, sign a session/manifest/challenge/action binding, and have no effect route. Controller verifies public keys and exact coverage, then rechecks original authorization, approval, evidence digest, state and deadline in the transactional kernel. The old HMAC report format remains an internal translation layer; it is not accepted as external evaluator evidence by the isolated adapter.
- Commit and mock dispatch probe all required evaluators and reject changed required coverage inside the transaction. Probe is a point-in-time observation, not a guarantee of continuous availability; worker code digest is checked before/after invocation and again before protected transitions. Mutable executable files, interpreter and dependency substitution, host compromise, race conditions and denial of service are not eliminated.
- Recovery is an explicit trusted administrative takeover. A new adapter cannot mutate state before recovery; transactionally cancels pending mock reservations, clears approvals and invalidates old sessions. Updated legacy adapter refuses mutations on isolation-marked stores, but older software or a malicious same-UID host can bypass this model. No authenticated administrative identity, external rollback anchor or OS sandbox.
- Keys reside in local files accessible to their worker. Same OS user can generally read all keys; Ed25519 separates signing from verification logically, not by enforced host privilege. Public manifest pin is supplied by trusted host. Recovery may proceed without live signing keys so cancellations remain possible; admission/dispatch cannot.
- Worker messages use strict bounded request size and post-capture response size, a timeout and no shell. Captured subprocess output is not streaming-bounded; malicious workers and excessive CPU/memory need OS quotas. Signed-report digests are retained, not full signed records; no independent audit log anchor or full attestation replay. SQLite and clock assumptions from v0.4 remain. Global state invalidation is conservative. No external evidence or semantic equivalence proof.
- Source titles and prior design artifacts preserved. The canonical schema package and licensing decision remain absent. Public frontend unchanged.

See `docs/development-ledger.md`, `docs/isolation-v0.5.md`, `validation/coverage-v0.5.md` and inherited design/coverage records.
