# Agentic Control — Independent Judgment v0.9 (development candidate)

Production locked. Mock effects only. Not published. The cumulative package preserves v0.8 and adds `judgment.py`, an alternative independent judgment service. Unlike v0.8, this service derives the authoritative mock transition itself from pinned policy, contract, exact signed operator approval and directly obtained signed sentinel results. It records the mock effect, budget and evidence in one SQLite transaction. It does not modify or migrate the legacy controller, and the v0.8 controller-claim weakness remains on that legacy path. No external tools are mediated.

## Reproduction

Use the pinned Python dependency in `requirements.txt`. From the extracted directory on a disposable Linux test host:

```sh
python -m unittest discover -s tests -p test_judgment.py -v
```

For the opt-in UID integration test (trusted root fixture only, Linux, util-linux setpriv, free UIDs 61000–61007 and 61009, dependencies accessible to unprivileged children):

```sh
AC_RUN_UID_TESTS=1 python -m unittest discover -s tests -p test_judgment.py -v
```

No accounts are created; the test launches temporary unprivileged processes. Never run these fixtures on a production system. The explicit provisioning example is in `tests/test_judgment.py`. The service entry point is `python judgment.py CONFIG`, with root-owned configuration and separately provisioned key/store. Do not automatically initialize an existing deployment. No production installation or migration is supplied. For legacy tests and constraints see `docs/README-v0.8.md`.

## Limits

Independent judgment is demonstrated for narrow exact-match mock actions only. The judgment service, its host, provisioner and evaluator identities remain trusted; full store rollback remains undetectable without an external checkpoint. The mock ledger is not real execution or verified completion. No dynamic policy/contract administration, key rotation, external-effect reconciliation, independent completion or general OS tool interception is implemented in the new path. Signed evidence does not establish natural-language semantic equivalence. License and canonical schema remain missing.

See `docs/judgment-v0.9.md`, `docs/development-ledger.md`, and `validation/coverage-v0.9.md` for proof obligations and validation scope.
