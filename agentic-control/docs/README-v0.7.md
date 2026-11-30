# Agentic Control — Security Domains v0.7 (development candidate)

Cumulative Python reference implementation. Production locked; not published; mock effects only. v0.7 adds Linux UID-separated controller and evaluator services, operator/agent/supervisor peer authorization and length-framed Unix-domain socket IPC. Earlier adapters remain trusted-host reference models, not public agent APIs.

## Reproduce

Python 3.13, `python -m pip install -r requirements.txt` in a local virtual environment. Ordinary tests: `python -m unittest discover -s tests -v` (UID integration tests intentionally skip by default).

On a **disposable trusted Linux test host only**, provision Python and the pinned dependency first. The test harness requires root with setuid/setgid capability, util-linux `setpriv`, readable Python dependencies, and free numeric UIDs 61000–61007. It creates temporary directories, not OS accounts. Run from a trusted copy with `AC_RUN_UID_TESTS=1 python -m unittest discover -s tests -p test_domains.py -v` under the trusted test provisioner. Do not run as root on a production machine. The fixture launches unprivileged children, drops capabilities and clears supplementary groups. No root access is granted to agent or services. Tests clean up children and temporary files on ordinary exit; interruption may require trusted host cleanup.

The UID tests are an executable deployment fixture, not a production installer. Do not expose these services to real tool access. See `docs/security-domains-v0.7.md` for boundaries and `validation/coverage-v0.7.md` for actual results. All prior design documents and validation records are retained.

## Principal restrictions

* Agent can submit a typed proposal only. Operator must sign recovery and approval; controller independently checks admission. Supervisor observes only, and cannot authorize. Only controller UID can request evaluator signatures. Each evaluator owns its private key. Agent cannot read or modify protected controller state, key material or endpoint files in the tested setup.
* Local controller remains trusted and owns both state and checkpoint, as well as the evidence ledger. Arbitrary controller compromise, joint rollback, hostile privileged host, dependencies/interpreter integrity, external resource access, denial of service, and real external effects are not solved. The service supervisor is a distinct client identity, not an independent source of truth.
* No automatic retries or claim of completion. A successful submit returns `EXECUTED_UNVERIFIED`; a blocked or lost RPC response does not prove absence of prior effects. Existing approvals are reusable within their deadline and budget; single-use approval semantics are not implemented.
* No canonical contract schema or license has been supplied; publication and production deployment remain withheld. See earlier README versions for prior adapter interfaces.
