# Agentic Control v0.19 — extensive research how-to

**Frozen at tranche 55. Use a disposable, isolated environment.** Work with synthetic inputs and mock effects. Internal checks do not supply isolation. Keep real credentials, personal data, production resources, and real external effects outside this environment. The open findings are recorded in [SECURITY.md](SECURITY.md).

This guide follows the published v0.19 source and its fixtures. The original archives and [historical assurance evidence](assurance/validation/) remain the record of earlier executions. The examples below were checked against source and parsed for syntax during documentation preparation; they were **not executed in a qualified disposable environment during that pass**. Expected observations are identified as expectations, not new test results.

## Contents

- [Choose a research track](#choose-a-research-track)
- [Prepare and identify your working copy](#prepare-and-identify-your-working-copy)
- [Verify the distribution](#verify-the-distribution)
- [Prepare Python](#prepare-python)
- [Understand the elementary model](#understand-the-elementary-model)
- [Run the elementary tests](#run-the-elementary-tests)
- [Build one synthetic mock operation](#build-one-synthetic-mock-operation)
- [Read the output](#read-the-output)
- [Change one restriction at a time](#change-one-restriction-at-a-time)
- [Follow the final continuity witness](#follow-the-final-continuity-witness)
- [Read and run the assurance checks](#read-and-run-the-assurance-checks)
- [Choose a wider test scope](#choose-a-wider-test-scope)
- [Understand checkpoints and uncertain outcomes](#understand-checkpoints-and-uncertain-outcomes)
- [Troubleshoot a run](#troubleshoot-a-run)
- [Keep a useful experiment record](#keep-a-useful-experiment-record)
- [Close the environment](#close-the-environment)
- [Source map](#source-map)

## Choose a research track

The repository contains two distinct published tracks. Choose one package directory and one interpreter environment for the session.

| Track | Working directory, relative to the repository | Start here |
|---|---|---|
| v0.19 frozen kernel and post-freeze assurance | `agentic-control/` | This guide |
| Reductive R5 local root simulator | `agentic-control/reductive-r5/` | [R5 how-to](reductive-r5/HOWTO.md) |

v0.19 preserves several generations of the design. The short example in this guide uses the elementary, in-process `Kernel` to make the lifecycle visible. The final v0.19 acceptance path is the later continuity witness. Those interfaces and their evidence are different.

R5 is a separate reduction, retaining its own predecessors for regression. It does not complete or repair the v0.19 witness. Do not combine modules merely because they share a filename: both directories contain files such as `kernel.py` and use imports resolved from the current module path.

There is no unified launcher, live-agent connection, contract-authoring browser application, or installed service in this package. An LLM account and API key are unnecessary for the supplied reference workflows.

## Prepare and identify your working copy

Perform these steps inside the disposable, isolated environment you selected. A Python virtual environment separates dependencies; it does not isolate the operating system or enforce a security boundary.

With Git, obtain the published repository and enter the v0.19 package.

Linux or another POSIX shell:

```sh
git clone https://github.com/alia-june/ready-made-tools.git
cd ready-made-tools/agentic-control
git rev-parse HEAD
```

Windows PowerShell:

```powershell
git clone https://github.com/alia-june/ready-made-tools.git
Set-Location .\ready-made-tools\agentic-control
git rev-parse HEAD
```

If you downloaded a repository ZIP, extract it inside the same kind of environment and enter its `agentic-control` directory. The outer extracted folder name may contain the branch name; find the directory containing `final_witness.py`, `kernel.py`, `HOWTO.md`, and `SHA256SUMS`.

Record the commit or downloaded archive hash. Record later edits separately. The presence of a file called `README.md` does not identify the revision you tested.

All remaining v0.19 commands assume this package directory is the current directory. Start a fresh shell when changing tracks, or deliberately restore its environment and module path. Do not reuse an R5 `PYTHONPATH` here.

## Verify the distribution

Check the inventory before creating a virtual environment, demonstration file, or local caches. v0.19 and the nested R5 package have separate inventories. This inventory verifies the listed v0.19 files, not every file anywhere in the repository.

On Linux:

```sh
sha256sum -c SHA256SUMS
```

On Windows PowerShell:

```powershell
$checksumFailures = @()
foreach ($manifestLine in Get-Content -LiteralPath .\SHA256SUMS) {
    if ($manifestLine -notmatch '^([0-9a-fA-F]{64})  (.+)$') {
        throw 'Invalid checksum inventory line'
    }
    $expectedHash = $Matches[1]
    $relativeFile = $Matches[2]
    if ([System.IO.Path]::IsPathRooted($relativeFile) -or
        (($relativeFile -split '[\\/]') -contains '..')) {
        throw 'Unexpected checksum path'
    }
    if (-not (Test-Path -LiteralPath $relativeFile -PathType Leaf)) {
        $checksumFailures += $relativeFile
    } elseif ((Get-FileHash -LiteralPath $relativeFile -Algorithm SHA256).Hash -ne $expectedHash) {
        $checksumFailures += $relativeFile
    }
}
if ($checksumFailures.Count) {
    throw ('Checksum mismatch or missing file: ' + ($checksumFailures -join ', '))
}
'Listed v0.19 checksums match'
```

A successful inventory check identifies matching bytes. It does not authenticate the publisher or prove security. If it fails, retain the output and compare against a fresh copy of the same revision before continuing. Regenerating the inventory would erase the distinction between the published files and your modified copy.

The browser contract-drafting prototype and canonical authoring schema are outside this distribution. Their absence is not an extraction failure. The [publication record](PUBLICATION.md) explains intentional omissions and sanitization; historical indexes may still mention omitted private registers.

## Prepare Python

The recorded assurance environment used Python 3.13.5 and `cryptography==46.0.4`. The dependency pin is in [requirements.txt](requirements.txt). Linux is the recorded integration environment; a portable example does not establish that every OS-dependent test works on Windows.

Linux:

```sh
python3 --version
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python --version
python -m pip show cryptography
```

Windows PowerShell, without activation or an execution-policy change:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip show cryptography
```

Dependency installation needs the package source you choose. Complete it as part of environment preparation, then use your environment's isolation controls for the experiment. None of the example reference operations needs an external service.

In the POSIX commands below, `python` means the activated interpreter. For Windows, use the explicit `.venv\Scripts\python.exe` path where shown. The `-B` flag avoids writing Python bytecode caches; it is not an isolation mechanism.

## Understand the elementary model

The elementary [kernel](kernel.py) uses these objects:

| Object | Supplied by | Meaning in this example |
|---|---|---|
| `Action` | The synthetic proposer | Principal, effect, resource, and positive integer cost |
| `Policy` | Trusted fixture | Explicit permits/denials, required predicates, maximum cost, revision, and epoch |
| `Contract` | Trusted fixture | Resource scope, obligations, prohibitions, acceptance, and revision |
| Approval | Trusted fixture's `approve()` call | A temporary binding to the action and contract |
| Attempt | `begin()` | A captured action, state, time window, and policy/contract binding |
| Reports | `evaluate()` | Bound, authenticated outcomes for required predicates |
| Decision | `decide()` | Eligibility and reasons; it does not itself record an effect |
| Commitment | `commit()` | A single-use modeled route after a new eligibility check |
| Mock effect | `dispatch_mock()` | An in-memory record, not a real operation on the named resource |

The four predicates in the example are `source`, `semantic`, `authority`, and `integrity`. In this elementary implementation, their meaning is the fixed logic in `Kernel._checks`; they are not a general proof of source authenticity, semantic intent, or OS authorization. The source predicate is a fixed successful reference check. The host fixture supplies the policy, contract, principal, and administrative methods.

Required reports must be bound to the attempt and have outcome `PASS`. `UNKNOWN`, `ERROR`, `UNAVAILABLE`, `CONFLICT`, `FAIL`, and `NOT_APPLICABLE` do not satisfy a required predicate. Missing coverage also prevents admission. The spelling of an outcome is not permission to manufacture an authenticated report.

The example's strings `operator`, `write`, and `sample` are modeled identifiers. They do not identify an OS user, invoke a shell command, or write a file. The cost is a bounded integer, not money or a measured resource charge.

## Run the elementary tests

From the v0.19 directory on Linux:

```sh
python -B -m unittest discover -s tests -p test_kernel.py -v
```

On Windows:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -p test_kernel.py -v
```

The supplied [elementary suite](tests/test_kernel.py) defines 53 test methods. Record the count actually run, errors, failures, skips, and process exit code. An import failure or interrupted run is not a completed suite.

If this small suite cannot run, resolve the interpreter, package directory, and dependency issues before selecting larger suites. Keep a failing result rather than adjusting the admission logic to make a demonstration green.

## Build one synthetic mock operation

Create `demo_kernel.py` yourself in your disposable working copy's v0.19 directory. It is a tutorial file, not an additional shipped module. The example is self-contained and uses the elementary interface rather than the final witness.

```python
from dataclasses import asdict
from kernel import Action, Policy, Contract, Kernel, canonical

action = Action("operator", "write", "sample", 3)
policy = Policy(
    revision=1,
    epoch=1,
    permits=(action.key,),
    denies=(),
    required=("source", "semantic", "authority", "integrity"),
    max_cost=10,
)
contract = Contract(
    revision=1,
    scope=("sample",),
    required=("write",),
    forbidden=(),
    accepted=True,
)

# Fixed synthetic time: this is not a trusted-clock implementation.
kernel = Kernel(policy, contract, 10,
                principal="operator", clock=lambda: 100)

# Simulated host administration, not real-world authenticated approval.
kernel.approve(action)
raw = canonical(asdict(action))
attempt = kernel.begin(raw)
reports = kernel.evaluate(attempt)
print("Sentinels:", [(r.predicate, r.outcome.value) for r in reports])

decision = kernel.decide(attempt, reports)
print("Eligible:", decision.eligible)
print("Reasons:", decision.reasons)
before = kernel.snapshot()
print("Before commitment:", before["budget"], len(before["effects"]))

if decision.eligible:
    decision, commitment = kernel.commit(attempt, reports)
    if decision.eligible and commitment is not None:
        print("After commitment budget:", kernel.snapshot()["budget"])
        dispatched = kernel.dispatch_mock(commitment.token, raw)
        state = kernel.snapshot()
        print("Mock dispatch:", dispatched)
        print("Status:", state["status"][attempt])
        print("Remaining budget:", state["budget"])
        print("Mock effects:", len(state["effects"]))
        print("Duplicate dispatch:",
              kernel.dispatch_mock(commitment.token, raw))
```

Run it in the prepared environment:

```sh
python -B demo_kernel.py
```

Windows equivalent:

```powershell
.\.venv\Scripts\python.exe -B .\demo_kernel.py
```

No file named `sample` should be created by this example. The mock effect is a tuple recorded inside the kernel object. Random identifiers and MAC material are generated internally; they are not production credentials.

## Read the output

The source-derived expectations for the unchanged example are:

| Observation | Expected value | Interpretation |
|---|---|---|
| Required outcomes | Four `PASS` reports | The reference checks admitted this synthetic input |
| `Eligible` | `True` | The first decision found no reasons to refuse |
| Before commitment | Budget `10`, effects `0` | Eligibility did not create an effect |
| After commitment budget | `7` | Commitment deducted the modeled cost |
| Mock dispatch | `True` | The commitment passed the mock route's rechecks |
| Status | `EXECUTED_UNVERIFIED` | The model records execution without claiming independently verified completion |
| Remaining budget | `7` | Dispatch does not charge the same cost again |
| Mock effects | `1` | One in-memory effect record exists |
| Duplicate dispatch | `False` | The same commitment cannot use that route twice |

`commit()` re-evaluates the attempt. A successful earlier `decide()` is not a promise that a later commit will succeed after policy, time, evidence, or state changes. Similarly, a commitment can be stopped at mock dispatch after a relevant change.

The elementary snapshot is a Python dictionary containing in-memory state. It is not an authenticated, durable checkpoint or a backup procedure. Do not use this example's snapshot as a substitute for the later generation's continuity evidence.

## Change one restriction at a time

Keep an untouched copy of the example. Change one fixture setting and start a new process for each experiment so that state from a previous run does not contaminate the observation.

| Experiment | Change | Expected observation |
|---|---|---|
| No permission | `permits=()` | Admission refused |
| Denial wins | `denies=(action.key,)` | Admission refused despite the permit |
| Contract conflict | `forbidden=("write",)` | Admission refused |
| Unaccepted contract | `accepted=False` | Admission refused |
| No host approval | Remove `kernel.approve(action)` | Admission refused |
| Missing report | After evaluation, set `reports = reports[:-1]` | Coverage incomplete; admission refused |
| Insufficient budget | Initial kernel budget `2` instead of `10` | Admission refused |
| Duplicate report | Pass the first report twice | Admission refused |

Print `decision.reasons` and retain the full result. More than one reason can apply, so do not assume one exact message for every restriction. Examples include `COVERAGE`, `AUTHORITY`, `APPROVAL`, `BUDGET`, `STALE_BINDING`, `INVALID_MAC`, and `NONPASS:FAIL`, depending on the change.

For report tampering and stale-binding experiments, inspect the existing elementary tests instead of inventing a new administrative route. Useful methods include `test_T07_missing`, `test_T16_binding_mutations`, `test_T17_policy_update`, `test_T20_replay`, and `test_T21_malformed_or_forged`.

A direct call to a fixture's private signing or mutation methods does not demonstrate authority separation. Those methods are available because this is trusted in-process research code. Alter a supplied input to observe refusal; do not redefine the check and then call the new outcome evidence of the old behavior.

## Follow the final continuity witness

After the elementary example, move to the actual frozen generation in [final_witness.py](final_witness.py). Its principal public objects are `FinalWitness` and `WitnessedBoundary`; the supplied construction fixture is [CutoffTests](tests/test_final_witness.py).

Run the focused suite:

```sh
python -B -m unittest discover -s tests -p test_final_witness.py -v
```

Windows:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -p test_final_witness.py -v
```

This file defines 20 test methods. Its setup deliberately composes predecessor fixtures through `test_fencing`. Read `CutoffTests.setUp`, its inherited helper list, and `test_full` together. Importing one class and omitting those dependencies will not reproduce its provisioned state.

The reference sequence is:

1. The fixture constructs predecessor history and a selected successor-authority candidate.
2. `FinalWitness.provision` creates the test witness with its own signing key and verifier.
3. `WitnessedBoundary.checkpoint()` obtains and verifies a nonce-bound witness observation. The observed seal is not fresh authorization.
4. `aligned()` checks that the authority head matches the witnessed head before continuation.
5. `select()` selects a successor through the authority and publishes the exact witnessed extension.
6. `accept()` asks the authority to accept a candidate record and publishes that exact extension to the witness.
7. `publish_candidate(previous)` binds the export to the retained previous witnessed head. It does not automatically catch up arbitrary missing history.

In `test_full`, selection produces sequence `0`; two witnessed mock effects produce sequences `1` and `2`. Compare `test_direct_candidate_not_effect`: writing only to the candidate authority does not advance the witness's protected history.

`verify_response()` verifies the witness identity, nonce, signed seal, and the seal's declared non-authorization status. A signed historical observation is evidence about history; it does not grant permission to start a different operation.

Use the supplied focused fixture to learn this path before composing another arrangement. The source does not provide a turnkey deployment topology, authenticated public service, or universal host interceptor.

## Read and run the assurance checks

The supplemental [hammer suite](assurance/tests/test_hammer.py) imports helpers from `tests/`. It therefore needs both the package directory and its test directory on the import path.

POSIX shell, from the v0.19 directory:

```sh
PYTHONPATH="$PWD:$PWD/tests" python -B assurance/tests/test_hammer.py
```

PowerShell, preserving any previous `PYTHONPATH`:

```powershell
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = "$PWD;$PWD\tests"
    & .\.venv\Scripts\python.exe -B .\assurance\tests\test_hammer.py
    if ($LASTEXITCODE -ne 0) { throw 'Hammer suite failed or was interrupted' }
} finally {
    if ($null -eq $previousPythonPath) {
        Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
    } else {
        $env:PYTHONPATH = $previousPythonPath
    }
}
```

The source defines 14 test methods: ten behavior checks and four deliberate finding reproductions. The recorded 1,642 mutation trials are historical evidence from the supplied run, not a claim about a new invocation.

| Finding | What the tests establish | Where to read |
|---|---|---|
| H55-E01 | A controlled predecessor change can occur between validation and witness commit | `test_finding_predecessor_change_after_validation`, `test_finding_predecessor_change_before_effect_commit` |
| H55-E02 | Provisioning accepts particular cross-role signing-key aliases | `test_finding_witness_operator_key_reuse`, `test_finding_witness_registry_key_reuse` |

A finding test passing means that its expected defect was reproduced. Read [SECURITY.md](SECURITY.md) and the test body before interpreting a green result. The guide does not turn those cases into successful defenses or propose an executable repair to the frozen source.

## Choose a wider test scope

Run suites sequentially, keeping each command's output and exit status separate.

| Scope | Command from the v0.19 directory | Purpose |
|---|---|---|
| Elementary | `python -B -m unittest discover -s tests -p test_kernel.py -v` | Inspect basic admission and mock dispatch |
| Final witness | `python -B -m unittest discover -s tests -p test_final_witness.py -v` | Follow the final fixture and continuity checks |
| Supplemental assurance | The environment-specific hammer command above | Observe behavior checks and known finding reproductions |
| Cumulative reference suites | `python -B -m unittest discover -s tests -v` | Exercise the preserved generations under the actual platform |

On Windows, replace `python` with `.\.venv\Scripts\python.exe`. For a full portable attempt:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -v
```

The supplied historical assurance reports 479 cumulative tests and a separate 14-test hammer run. Do not add the two numbers and describe a new run unless you actually completed both commands and recorded what happened.

Linux UID-separation tests have explicit platform/privilege requirements and opt-in controls. Some process-fault checks are platform-dependent. The historical privileged run used an authorized disposable Linux host and additional setup; this guide does not enable that setup on an ordinary workstation. Default skips must remain visible in your result.

A shell timeout, closed terminal, failed import, or partial log is an incomplete execution. Preserve the last completed test and the exit status. Re-run only the intended scope after resolving the cause; do not relabel an interrupted cumulative run from the results of smaller successful suites.

## Understand checkpoints and uncertain outcomes

The generations use different state representations. In-memory elementary state, candidate-authority history, a witnessed head, and R5 root state are not interchangeable.

For the final boundary, retain the exact candidate input and the previous witnessed head while its outcome is uncertain. The supplied `test_exact_recovery` demonstrates a specific exact publication of a candidate extension. It does not authorize resetting a trusted baseline to whatever state a damaged store currently contains.

If an operation appears to fail after a write may have committed, inspect the appropriate retained history and recovery fixture. Do not assume that an exception means no state changed. Do not submit a different operation under the old identity simply to get a new success response.

Database backups and snapshots can help preserve experiment evidence, but restoring them may recreate a rollback scenario. Label a deliberate restore as part of the experiment. Do not call a restored database authoritative merely because its internal signatures still verify.

The elementary example's `EXECUTED_UNVERIFIED` and the final witness's signed historical observation each have their own meanings. Neither is a receipt from an external tool proving that a real-world task completed.

## Troubleshoot a run

| Symptom | First checks | Appropriate next step |
|---|---|---|
| `ModuleNotFoundError: kernel` or another local module | Current directory and which track's files Python resolves | Return to the correct package directory; use the intended interpreter |
| Cannot import `cryptography` | Interpreter path and `pip show cryptography` in that interpreter | Prepare the pinned dependency in the disposable environment |
| Hammer cannot import `test_final_witness` | Whether both package and `tests` are on `PYTHONPATH` | Use the scoped command above and restore the old environment afterward |
| Checksum mismatch | Commit, local edits, missing file, wrong package inventory | Preserve diagnostics and compare with an unchanged copy of that revision |
| `COVERAGE`, `NONPASS:*`, or `INVALID_MAC` | Missing/duplicate reports, wrong binding, altered evidence | Compare with the elementary test for that restriction; do not fabricate a passing report |
| `STALE_BINDING` or `EXPIRED_BINDING` | State, policy/contract revision, and test clock | Inspect the actual transition and supplied stale/expiry fixture |
| Witness head divergence or rejected export | Retained witnessed head and candidate history | Stop advancement and study the exact-recovery fixture |
| `sqlite3.Error` | Missing file, interrupted run, concurrent access, or fixture cleanup | Preserve the store and log; start a separate clean experiment if needed |
| A process-exit test is skipped | Platform features and decorator conditions | Record the skip; do not infer that crash recovery was exercised |
| Finding tests pass | Their names and assertions | Report the corresponding open limitation as reproduced |
| Warning output despite an `OK` summary | Full stderr and result counts | Retain the warning and state what actually completed |

Keep each failed experiment's output. A clean new environment is useful for reproduction, but it does not explain or invalidate the previous failure.

## Keep a useful experiment record

For each run, record the repository commit, package track, interpreter version, dependency version, operating system, starting checksum result, exact command, local changes, exit status, test counts, warnings, and whether the run completed.

For a result worth discussing, add:

1. The named fixture or demonstration step.
2. The expected behavior and its source reference.
3. The observed result, preserving failure and skip information.
4. Whether any state might have committed before an interruption.
5. The disposition: expected behavior, known finding reproduced, unexpected failure, or inconclusive.

Use synthetic identifiers in shared notes. Retain local paths and machine details privately if they are unnecessary for another person to reproduce the behavior. Record hashes to identify evidence bytes; hashes do not establish authorship or independent trust.

## Close the environment

Retain the bounded logs and exact code revision needed for the experiment, then use the disposable environment's own lifecycle controls to discard it. Do not treat deleting one SQLite file or calling an in-process method as disposal of the surrounding host environment.

Document what was discarded and which evidence was retained. A new clean experiment should have a distinct record. It should not silently replace the history of an uncertain or failed run.

For continued study, use the source map below. For the reduced root-owned model, move to the [R5 guide](reductive-r5/HOWTO.md) and start from its directory and environment rather than carrying this package's import path across.

## Source map

| Topic | Source and evidence |
|---|---|
| Elementary admission and mock dispatch | [kernel.py](kernel.py), [elementary tests](tests/test_kernel.py) |
| Durable state | [durable.py](durable.py), [durable tests](tests/test_durable.py) |
| Evaluator and domain separation references | [isolated.py](isolated.py), [domains.py](domains.py) |
| Judgment and verification | [judgment.py](judgment.py), [verification.py](verification.py) |
| Continuity and recovery generations | [continuity.py](continuity.py), [recovery.py](recovery.py), [online.py](online.py) |
| Witnessing and reconciliation | [witnessed.py](witnessed.py), [external_anchor.py](external_anchor.py), [reconcile.py](reconcile.py) |
| Epochs and successor selection | [epoch.py](epoch.py), [fencing.py](fencing.py) |
| Frozen final witness | [final_witness.py](final_witness.py), [focused tests](tests/test_final_witness.py) |
| Open findings and assurance | [security disposition](SECURITY.md), [hammer source](assurance/tests/test_hammer.py), [assurance records](assurance/validation/) |
| Publication provenance | [PUBLICATION.md](PUBLICATION.md), [checksum inventory](SHA256SUMS) |
| Reduced root-owned research model | [R5 README](reductive-r5/README.md), [R5 guide](reductive-r5/HOWTO.md) |

Construction remains frozen at tranche 55. This guide changes documentation, not the implementation or its guarantees. Research publication does not supply a production integration or an implementation license; consult the package's existing licensing statement and dependency notices.
