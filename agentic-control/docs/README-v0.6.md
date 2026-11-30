# Agentic Control — Anchored Sentinel Kernel v0.6 (development candidate)

Cumulative Python reference implementation. Production locked, not published, mock effects only. v0.6 adds a separate SQLite checkpoint, signed administrative commands, administrator-key rotation, monotonic policy restriction, bounded worker IPC, full signed reports on successful commitment, and a non-authorizing health observation. It does **not** establish an independent OS security boundary or a production-grade external trust anchor.

## Reproduction

Use Python 3.13 and `python -m pip install -r requirements.txt` in a local virtual environment. Run `python -m unittest discover -s tests -v`. See `validation/` for actual runs. Earlier API documentation is preserved in `docs/README-v0.3.md` through v0.5.

## Trusted-host demonstration (mock only)

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from anchored import AnchoredKernel, sign_command
from isolated import provision
from kernel import Action, Policy, Contract, canonical
import time

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    a = Action('operator', 'write', 'sample', 3)
    p = Policy(1, 1, (a.key,), (), ('source','semantic','authority','integrity'), 10)
    c = Contract(1, ('sample',), ('write',), (), True)
    keys = root / 'keys'
    pin = provision(keys)
    # Development fixture. In real use, the administrator signs outside the controller.
    admin = Ed25519PrivateKey.generate()
    public = admin.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
    k = AnchoredKernel.create(root/'state.db', p, c, 10, principal='operator',
        anchor_path=root/'anchor.db', admin_public=public,
        manifest_path=keys/'manifest.json', manifest_pin=pin, key_directory=keys)
    def command(name, args):
        return k.admin(sign_command(admin, k.head(), name, args, time.time_ns()+30_000_000_000))
    command('recover', {})
    command('approve', {'action':asdict(a),'ttl':60_000_000_000})
    raw = canonical(asdict(a))
    t = k.begin(raw, ttl=60_000_000_000)
    d, commitment = k.commit(t, k.evaluate(t))
    if d.eligible:
        k.dispatch_mock(commitment.token, raw)
    print(k.reconcile(t))  # EXECUTED_UNVERIFIED, never COMPLETED
```

## Operational boundaries

- Explicit create only; no automatic migration, trust reset, or rebaseline. New v0.6 stores carry an anchor-required marker. Updated v0.4/v0.5 adapters reject mutations on them; old binaries, direct Python private methods and direct database writes are outside the trusted API model.
- Checkpoint compares an exact operational row fingerprint before work and again inside the operational transaction. The checkpoint records the expected row derived from the transaction, not an untrusted post-commit reread. Compliant writers serialize on the checkpoint transaction. A failure after state commit but before checkpoint commit can leave stores inconsistent; all anchored operations including reads then block. No automatic recovery; independent forensic reconciliation is required. Mock effects remain database records only. Loss of acknowledgement after both commits is reconciled by readback.
- Administrative commands bind exact current sequence, fingerprint, administrator public key, manifest, target session, operation, arguments and deadline. Rotation clears approvals and invalidates bindings; no possession challenge for new key (operator can lock themselves out). No evaluator-key rotation protocol, no authenticated end-user/principal identity, no generic contract update API in v0.6. Policy restrictions may only remove permits, add denies, add required predicates or lower max cost, with increasing revision and nondecreasing epoch. Health restore and approval remain explicitly signed administrative decisions, not sentinel grants.
- `supervise()` is read-only, checks current recovery session and health, then probes required evaluators. Its result is a point-in-time observation, never authorization. No independent daemon or continuous supervision. The v0.5 admission and dispatch probes remain active.
- The anchor database is a second local file, not a hardware counter, independent service, or tamper-proof ledger. Assumes checkpoint integrity and trusted host. Joint rollback, checkpoint forgery, same-UID key access, arbitrary host/agent code, interpreter/dependency substitution, filesystem race attacks and OS-level bypass remain outside the model. The retained signed reports are limited to successful commitments, not all evaluations or independent evidence bytes. The administrative ledger stores signed commands, not an independent transparency log.
- Bounded IPC retains at most 64 KiB combined stdout/stderr, rejects oversized input and uses a deadline for the direct subprocess. No process-tree containment or CPU/memory quotas. The state cap of 8 MiB blocks new writes rather than garbage collecting replay records; rows are loaded before size checking. Storage exhaustion is an availability risk. Neither the admin key nor evaluator keys nor databases are distributed.
- No canonical schema, licensing decision, external evidence validation, real tool interception, completion proof, external effect reconciliation or independent OS identity deployment. Frontend and prior public release unchanged.

See `docs/anchor-v0.6.md`, `docs/development-ledger.md`, `validation/coverage-v0.6.md`.
