# Agentic Control — Independent Trust Services v0.8 (development candidate)

Production locked. Mock effects only. Not published. This candidate adds an independent UID-owned checkpoint and signed transition journal, integrated with the existing Linux domain controller through `RemoteKernel`. The prior local adapters are retained for regression and are not alternative production entry points.

## Reproduction

Use Python and the pinned dependency in `requirements.txt`. Portable tests: `python -m unittest discover -s tests -v`. Linux UID tests are opt-in. On a disposable trusted Linux test host only, with root as trusted fixture provisioner, free numeric UIDs 61000–61008, util-linux `setpriv` and the pinned dependencies available to unprivileged processes:

```sh
AC_RUN_UID_TESTS=1 python -m unittest discover -s tests -p test_trust.py -v
AC_RUN_UID_TESTS=1 python -m unittest discover -s tests -p test_domains.py -v
```

These tests create temporary directories and launch unprivileged children; they do not create user accounts. Do not run them on a production system. The fixture is not a deployment installer. The trust service and remote controller use `trust_service.py trust CONFIG` and `trust_service.py controller CONFIG` with independently provisioned root-owned configuration, private service directories, pinned identities and public keys. See test fixture for an example of explicit independent genesis provisioning. Never automatically initialize or rebaseline an existing deployment. No production migration is provided.

## Boundary

Trust service owns the checkpoint, journal and private signing key; controller cannot directly read or modify these files in tested UID fixture. Supervisor queries signed journal directly. Journal and checkpoint are one trust domain, not two independently protected services. Journal records controller claims, not independently validated transitions or full signed evaluator evidence. A malicious controller can request a new fingerprint and report its commitment without proving local state or semantic authorization; the service records it as `CONTROLLER_REPORTED_COMMIT`. Host and trust-service compromise and joint rollback remain unresolved. Earlier controller functions and local adapters are not a security boundary against malicious controller code.

Uncertain cross-store operations quarantine the deployment. No automatic reconciliation, cancellation, or reset is implemented. Do not retry after lost responses. Read `docs/trust-services-v0.8.md` and `validation/coverage-v0.8.md` for limitations and actual test results. Canonical contract schema and license remain missing.
