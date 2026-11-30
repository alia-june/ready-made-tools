# Agentic Control — Independent Verification v0.10 (development candidate)

Production locked; mock effects only. This cumulative candidate adds `verification.py`, a read-only historical verifier and independently retainable signed checkpoint witness. It does not modify the v0.9 judgment service or gate execution on witness approval. All previous entry points remain; their limitations remain.

## Reproduce

Install the pinned dependency in `requirements.txt`, then run:

```sh
python -m unittest discover -s tests -p test_verification.py -v
```

Run the inherited judgment suite (including its opt-in Linux UID fixture) only on a disposable Linux host as described in `docs/README-v0.9.md`. The witness itself has no OS-separated service deployment fixture in this revision.

## Reference API

Provision the configuration, exact genesis head and judgment public key independently of an untrusted history source. Construct `Verifier(config, genesis, judgment_public_hex)`. Obtain canonical bytes containing `head` and ordered `events` (each `receipt` and `evidence`), or use `verifier.collect(ordered_transaction_ids, transport)` with a read-only transport returning signed judgment responses. `replay(raw)` reconstructs all heads. `Witness.create(path, independent_key, verifier)` explicitly initializes a new checkpoint store; `Witness(path, independent_key, verifier)` reopens an existing one. `advance(raw)` verifies the full history and atomically checks it extends the retained prefix before signing a non-authorizing observation. Never initialize a replacement for a missing store automatically. Example usage is in `tests/test_verification.py`.

## Limits

The witness must have independently protected storage, configuration, key and provisioning. Rollback detection depends on the witness retaining its last checkpoint. Joint rollback remains demonstrably possible. No independently deployed witness, live admission integration, external effect proof, semantic equivalence proof, real execution, or publication. Verification covers static v0.9 mock transitions, not earlier adapters or arbitrary workflows. A read-only collector needs a complete ordered transaction-ID list; v0.9 exposes no enumeration API. License and canonical schema remain unresolved.

See `docs/verification-v0.10.md` and `validation/coverage-v0.10.md`.
