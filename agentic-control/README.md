# Agentic Control

> **External sandbox required for v0.19.** Run this experimental code only inside a separately enforced, disposable sandbox. Its internal checks do not provide isolation. Do not provide real credentials, personal data, production resources, or access to real external effects.

**Sentinel-mediated agent governance · v0.19 · construction frozen at tranche 55**

> [!CAUTION]
> ## SECURITY WARNING: RESEARCH ONLY. DO NOT DEPLOY.
>
> **This is not a ready-made tool, a sandbox, or a production authorization control. Two high-severity release blockers are unresolved (H55-E01 and H55-E02).**
>
> **Never connect this prototype to real tools, credentials, personal data, production services, or irreversible operations.** Use only synthetic inputs and mock effects in an isolated, disposable environment. A successful test run is not proof of security.
>
> **This draft contains only the elementary kernel and selected supporting files.** The complete v0.19 distribution, final witness, and full assurance suite are not included. References below to those components describe the broader research, not files available in this draft. No license has been selected for the imported prototype. See [SECURITY.md](SECURITY.md) and [PUBLICATION.md](PUBLICATION.md).

## What it is

Agentic Control explores a contract-mediated control plane for machine agency. An agent proposes an operation; independently governed policies, deterministic sentinels, signed human authorization, judgment, verification and continuity checks constrain whether that operation can acquire protected **mock-effect** status. The reference admission path does not require an LLM.

The design separates capability, permission and obligation; evaluation and authorization; commitment and completion; and authenticated evidence and verified correctness. Sentinels may restrict an operation but cannot grant authority. Unknown or missing mandatory evidence is intended to block admission.

```text
Agent proposal + governing contract/policy + signed Operator authorization
    -> deterministic evaluation / sentinels
    -> candidate judgment
    -> historical verification
    -> selected successor authority
    -> continuity witness
    -> protected mock-effect record OR block/quarantine
```

This diagram is a conceptual synthesis of the reference generations, not a claim that all components have been deployed together. Earlier implementations are retained for research and regression; their interfaces are not interchangeable with the final witness boundary. The original browser contract-drafting prototype and canonical contract schema are not included in this kernel distribution.

## Capabilities and limits

| Area | Reference status |
|---|---|
| Deterministic admission and authority containment | Implemented and tested on bounded representations |
| Signed sentinel evidence and Operator authorization | Implemented |
| Transactional state, resource accounting and replay prevention | Implemented |
| Recovery, historical reconstruction and signed receipts | Implemented within modeled workflows |
| Linux security-domain separation | Tested for selected earlier components |
| Epoch continuation and exclusive successor selection | Bounded, authority-scoped prototype |
| Final continuity witness | In-process reference; independently retained checkpoints are conditional |
| Real external-effect interception / universal confinement | Not implemented |
| Production security assurance | Incomplete |

## Security findings

| ID | Severity | Open finding |
|---|---|---|
| H55-E01 | High — release blocker | Predecessor state can change after verification and before witness commitment. A later checkpoint rejection does not undo the earlier signed record. |
| H55-E02 | High — release blocker | Provisioning permits certain witness keys to alias Operator or registry keys, undermining intended role separation. |

Other unresolved limitations include joint rollback, duplicate independently provisioned authorities, incomplete physical writer fencing, unverified independent time, bounded retention, repeated operational epochs, and incomplete end-to-end deployment assurance. These issues are not patched by this packaging pass. See the full [security findings](SECURITY.md) and [error register](records/error-log.md).

## Recorded validation

The original post-freeze assurance run reported:

| Measure | Recorded result |
|---|---:|
| Cumulative regression suite | 479 passed; no skips reported |
| Supplemental hammer suite | 14 passed: 10 behavior checks, 4 deliberate defect reproductions |
| Mutation trials | 1,642 |
| Concurrent request contenders | 16; exactly one accepted |
| Open high-severity release blockers | 2 |

These are historical execution results retained in [assurance/validation](assurance/validation/). Earlier coverage reports reflect earlier runs, not the latest result. Passing defect-reproduction tests confirm vulnerabilities exist. Passing tests do not prove security, arbitrary natural-language intent equivalence, real-effect completion or host-wide enforcement. The public packaging pass checks integrity and source preservation; it does not claim a new full regression run.

## Reproduce locally

Use a disposable, isolated test environment. Recorded environment: Python 3.13.5 and pinned `cryptography==46.0.4`. Create a virtual environment and install the dependency from a trusted package source. From the repository root (POSIX shell):

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_final_witness.py -v
PYTHONPATH="$PWD:$PWD/tests" python assurance/tests/test_hammer.py
```

For the portable cumulative suite: `python -m unittest discover -s tests -v`. Some privileged Linux integration tests are skipped by default. Full historical coverage used `AC_RUN_UID_TESTS=1` in an authorized disposable Linux host with root and `setpriv`; run suites sequentially to avoid UID fixture collisions. Do not enable privileged tests on a normal workstation or production host. Test keys are generated locally; no real keys or databases are supplied.

Verify distribution integrity **before** generating local caches or virtual environments:

```sh
sha256sum -c SHA256SUMS
```

The checksum inventory detects accidental changes to the listed files, not publisher authenticity or malicious replacement of the inventory itself.

## Repository guide

- `kernel.py`, `durable.py`, `isolated.py`, `domains.py` — core decision, persistence and separation references.
- `judgment.py`, `verification.py`, `continuity.py`, `recovery.py` — judgment, verification and recovery generations.
- `online.py`, `witnessed.py`, `external_anchor.py`, `reconcile.py` — witnessed history and reconciliation.
- `epoch.py`, `fencing.py`, `final_witness.py` — continuation, exclusive successor selection and final witness.
- `tests/` — original cumulative regression source.
- `assurance/` — post-freeze hammer source and recorded results.
- `docs/`, `records/`, `validation/` — architecture, technical history, decisions, error register and earlier test evidence.
- `SECURITY.md` — open release blockers, limitations and proposed remediation.
- `PUBLICATION.md` — sanitization scope, provenance and publication checklist.

## Project status and licensing

Construction is frozen at tranche 55. No new construction, deployment, production authorization or external execution is part of this publication package. Publication of research material is distinct from production release.

**License pending.** No project license or verified publication rights were supplied with the source archive. This package does not grant an open-source license. The project owner must confirm publication rights, attribution and licensing before making the repository public. Dependency licenses remain separate.
