# Agentic Control — How to use the research prototype

**Version 0.19 · tranche 55 · frozen construction candidate**

> **Security warning:** Experimental research only. Do not connect this prototype to real tools, credentials, production services, personal data or irreversible operations. Two high-severity release blockers remain open: H55-E01 (validation-to-commit race) and H55-E02 (cryptographic key-role aliasing). Read `SECURITY.md` before running any tests. Use an isolated, disposable virtual machine and synthetic inputs only.

## 1. What you are using

Agentic Control is a Python reference implementation of a sentinel-mediated control plane. It demonstrates how a proposed operation can be restricted by a contract, policy, approval, sentinel evidence, commitment and independent verification.

It is not an autonomous agent, a security sandbox, an installer or a production authorization gateway. There is no unified command-line launcher or interactive browser interface in this distribution. The original contract-drafting website is a separate prototype. The included Python modules and regression fixtures are the working interface for this research package.

You do not need an LLM, an AI account, an API key or a real external service.

## 2. Prepare a test environment

Extract the public-review ZIP into a disposable virtual machine. Open a terminal in the extracted folder containing `kernel.py`, `README.md`, `requirements.txt` and `SHA256SUMS`.

The recorded assurance environment used Python 3.13.5 and `cryptography==46.0.4`. Other Python versions and platforms have not been comprehensively validated. Linux is the reference environment; the elementary kernel example is portable Python.

### Verify the distribution first

On Linux, from the repository root:

```sh
sha256sum -c SHA256SUMS
```

On Windows PowerShell, use the included manifest with the standard hash utility:

```powershell
$failed = @()
Get-Content SHA256SUMS | ForEach-Object {
    if ($_ -notmatch '^([0-9a-fA-F]{64})  (.+)$') { throw 'Invalid manifest line' }
    $expected = $Matches[1]
    $file = $Matches[2]
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        $failed += $file
    } elseif ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
        $failed += $file
    }
}
if ($failed.Count) { throw ('Integrity failure: ' + ($failed -join ', ')) }
'Listed file checksums match'
```

A matching checksum inventory does not authenticate the publisher or rule out a replaced inventory. Stop if verification fails.

### Install the pinned dependency

Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell (no activation or execution-policy change required):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use a trusted package source. Run the following Linux commands with `python` in the activated environment; on Windows, substitute `.\.venv\Scripts\python.exe` for `python`.

## 3. Run your first tests

Start with the elementary decision kernel:

```sh
python -m unittest discover -s tests -p test_kernel.py -v
```

The reference suite contains 53 cases. They exercise authorization, required sentinel coverage, malformed inputs, budget limits, replay and the mock-effect route. A failure is a reason to stop and investigate, not to remove the restriction.

## 4. Construct your first governed mock operation

Create a new file called `demo_mock.py` in the repository root. This example uses the earliest in-process kernel so that the lifecycle is easy to inspect; it is **not** the final v0.19 witness path. The host code is a trusted test fixture, and its `approve()` call is simulated administration, not authenticated real-world Operator approval.

```python
from dataclasses import asdict
from kernel import Action, Policy, Contract, Kernel, canonical

# A synthetic operation, not a real file write.
action = Action('operator', 'write', 'sample', 3)
policy = Policy(
    revision=1,
    epoch=1,
    permits=(action.key,),
    denies=(),
    required=('source', 'semantic', 'authority', 'integrity'),
    max_cost=10,
)
contract = Contract(
    revision=1,
    scope=('sample',),
    required=('write',),
    forbidden=(),
    accepted=True,
)

# Fixed synthetic time makes this demonstration deterministic.
kernel = Kernel(policy, contract, 10,
                principal='operator', clock=lambda: 100)
kernel.approve(action)
raw = canonical(asdict(action))
attempt = kernel.begin(raw)
reports = kernel.evaluate(attempt)
print('Sentinels:', [(r.predicate, r.outcome.value) for r in reports])

decision = kernel.decide(attempt, reports)
print('Eligible:', decision.eligible, decision.reasons)
print('Before commitment:', kernel.snapshot()['budget'],
      kernel.snapshot()['effects'])

if decision.eligible:
    decision, commitment = kernel.commit(attempt, reports)
    if decision.eligible and commitment is not None:
        print('Mock dispatch:', kernel.dispatch_mock(commitment.token, raw))
        state = kernel.snapshot()
        print('Remaining budget:', state['budget'])
        print('Status:', state['status'][attempt])
        print('Mock effects recorded:', len(state['effects']))
        print('Duplicate dispatch:', kernel.dispatch_mock(commitment.token, raw))
```

Run:

```sh
python demo_mock.py
```

Expected observations:

- The four required sentinel reports are `PASS`.
- The decision is eligible, but no effect exists before commitment.
- The mock dispatch succeeds and the budget changes from 10 to 7.
- The status is `EXECUTED_UNVERIFIED`; this is not verified completion.
- A second dispatch of the same commitment returns `False`.

No file called `sample` is written. The effect is a record in the reference kernel's memory.

## 5. Learn how restrictions behave

Make one change at a time in your copy of `demo_mock.py`, then run it again. Each invocation constructs a fresh synthetic kernel.

| What you want to demonstrate | Change in the example | Expected behavior |
|---|---|---|
| Missing permission | Set `permits=()` | Admission denied |
| Explicit prohibition | Set `denies=(action.key,)` | Admission denied |
| Contradictory contract | Set `forbidden=('write',)` | Admission denied |
| Missing approval | Remove `kernel.approve(action)` | Admission denied |
| Missing sentinel evidence | After `evaluate`, set `reports = reports[:-1]` | Admission denied |
| Insufficient budget | Change the initial kernel budget from `10` to `2` | Admission denied |

Inspect the returned `decision.reasons`. Do not change the evaluator results, loosen policy or grant yourself authority merely to make a denied operation pass.

The action has four fields: principal, effect, resource and positive integer cost. These are modeled identifiers, not operating-system principals, commands, paths or monetary values. The policy and contract are supplied by the trusted fixture, not by the untrusted action proposal.

## 6. Exercise the final continuity witness

The final witness depends on predecessor evidence, a selected successor authority, authenticated records and an independently retained witness history. The regression fixtures construct these synthetic prerequisites for you.

```sh
python -m unittest discover -s tests -p test_final_witness.py -v
```

The suite contains 20 cases. Start with `test_full` in `tests/test_final_witness.py`. It selects a successor (sequence 0) and records two witnessed mock effects (sequences 1 and 2). Compare `test_direct_candidate_not_effect`: an authority-only record does not advance the final witness.

The final witness runs in-process. It is not a separately deployed security service, and it does not prevent all other operations on the host. Do not treat an earlier-generation commitment as a final witnessed effect.

## 7. Run the hammer suite

From the repository root on Linux:

```sh
PYTHONPATH="$PWD:$PWD/tests" python assurance/tests/test_hammer.py
```

On Windows PowerShell (in a disposable test environment):

```powershell
$env:PYTHONPATH = "$PWD;$PWD\tests"
.\.venv\Scripts\python.exe assurance\tests\test_hammer.py
Remove-Item Env:PYTHONPATH
```

The recorded assurance run passed 14 tests: 10 behavior checks and four intentional defect reproductions. The latter are named `test_finding_*`. A passing finding test confirms an open defect, not a successful defense.

| Test evidence | Interpretation |
|---|---|
| Invalid signature rejected | Expected reference behavior |
| Concurrent contenders yield one accepted record | Expected under the tested boundary |
| Predecessor changes after validation and a receipt still commits | H55-E01 reproduced |
| Witness key aliases an Operator or registry key | H55-E02 reproduced |

The original run reported 1,642 mutation trials. Those are historical results; use your own output for your environment. Consult `assurance/validation/` and `SECURITY.md` for interpretation.

## 8. Run the cumulative regression suite

```sh
python -m unittest discover -s tests -v
```

The historical full suite contained 479 tests. A normal unprivileged run can skip Linux UID-separation tests; some process-fault fixtures are POSIX-specific. Windows integration is not established. Do not compare a run with skipped tests to the historical complete run without noting the difference.

The historical privileged integration suite required an authorized disposable Linux host, root, `setpriv` and the `AC_RUN_UID_TESTS=1` opt-in. It is not part of this beginner walkthrough. Do not enable it on a normal workstation or production host. The suites should run sequentially because some fixtures use fixed test identities.

Record test counts, failures, skips, dependency versions and the operating system. Preserve failures and known-limit demonstrations. Never report a partially completed run as a full pass.

## 9. Where to study next

| Research topic | Start here |
|---|---|
| Policy, contract and sentinel evaluation | `kernel.py`, `tests/test_kernel.py` |
| Durable state and crash recovery | `durable.py`, `tests/test_durable.py` |
| Evaluator authentication and OS separation | `isolated.py`, `domains.py` |
| Independent judgment and verification | `judgment.py`, `verification.py` |
| Continuity and recovery | `continuity.py`, `recovery.py`, `online.py` |
| Witness history and reconciliation | `witnessed.py`, `external_anchor.py`, `reconcile.py` |
| Operational epochs and writer selection | `epoch.py`, `fencing.py` |
| Final witness | `final_witness.py`, `tests/test_final_witness.py` |
| Security findings | `SECURITY.md`, `assurance/tests/test_hammer.py` |
| Design history | `docs/`, `records/`, `validation/` |

The earlier modules are preserved research generations. Do not assume that their individual guarantees compose into a single deployed topology.

## 10. When you hit a wall

If a test fails, a signature is invalid, evidence is missing, a checkpoint diverges or a platform security boundary blocks an operation, stop that operation and retain the relevant diagnostics. Do not bypass the boundary, reset the trusted baseline or turn off required sentinels to continue.

If a vulnerability is found, record the affected module, test case, expected result, observed result and environment using synthetic data only. Review `SECURITY.md` before reporting or distributing sensitive findings. No reporting channel or open-source license has been established in this candidate; publication and licensing are separate owner decisions.

Construction is frozen at tranche 55. This guide adds documentation only. It does not authorize additional construction, production deployment, real effects or publication.
