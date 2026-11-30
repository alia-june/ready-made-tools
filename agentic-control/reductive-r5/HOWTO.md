# Reductive R5 — extensive local-root simulator how-to

**Use a disposable, isolated environment with synthetic inputs and mock effects.** R5 is a local trust-root simulator in a trusted Python process. Its checks do not isolate the host. Do not supply real credentials, personal data, production resources, or access to real external effects. Read [SECURITY.md](SECURITY.md).

This guide describes the published R5 source. Its demonstration is source-derived and syntax-checked, **not freshly executed in a qualified disposable environment during this documentation pass**. Expected output is labeled accordingly. Existing [validation records](validation/) describe earlier runs and include a cumulative run that did not finish.

## Contents

- [Choose R5 deliberately](#choose-r5-deliberately)
- [Get to the correct directory](#get-to-the-correct-directory)
- [Verify the R5 inventory](#verify-the-r5-inventory)
- [Prepare the interpreter](#prepare-the-interpreter)
- [Understand the objects and trust assumptions](#understand-the-objects-and-trust-assumptions)
- [Run the focused R5 suite](#run-the-focused-r5-suite)
- [Build a complete synthetic session](#build-a-complete-synthetic-session)
- [Interpret the demonstration](#interpret-the-demonstration)
- [Follow the acceptance path](#follow-the-acceptance-path)
- [Distinguish denial from rejection](#distinguish-denial-from-rejection)
- [Explore controlled variations](#explore-controlled-variations)
- [Handle replay and uncertain outcomes](#handle-replay-and-uncertain-outcomes)
- [Study reopening and state custody](#study-reopening-and-state-custody)
- [Run the bounded abstract model](#run-the-bounded-abstract-model)
- [Select regression coverage](#select-regression-coverage)
- [Read limitation tests correctly](#read-limitation-tests-correctly)
- [Troubleshoot](#troubleshoot)
- [Record and close the experiment](#record-and-close-the-experiment)
- [Source map](#source-map)

## Choose R5 deliberately

R5 moves current-state ownership into one local root simulator. The client reads a view, computes an unsigned proposal, and submits it to the root. The root reconstructs its own history, independently checks the proposal, signs a receipt, verifies the inserted row, and commits its SQLite transaction.

The effect modeled by R5 is a committed root ledger row with state `EFFECT_RECORDED`. There is no real file writer, remote tool dispatcher, network service, or offline effect path.

R5 is separate from [v0.19](../README.md). It preserves R1–R4 modules and tests, but their stores, checkpoints, and wire formats do not become interchangeable. Use the [v0.19 guide](../HOWTO.md) for the frozen final witness. R5 does not repair that witness's findings.

In R4, a trusted caller must retain a current checkpoint. R5 places current history in the root's database. That change shifts a trust dependency; it does not make a copyable SQLite database non-rollbackable or globally unique.

## Get to the correct directory

Obtain the repository inside the disposable environment. On Linux:

```sh
git clone https://github.com/alia-june/ready-made-tools.git
cd ready-made-tools/agentic-control/reductive-r5
git rev-parse HEAD
```

On Windows PowerShell:

```powershell
git clone https://github.com/alia-june/ready-made-tools.git
Set-Location .\ready-made-tools\agentic-control\reductive-r5
git rev-parse HEAD
```

If you already cloned the repository, enter its existing `agentic-control/reductive-r5` directory instead of cloning a second copy. An extracted repository ZIP has an additional outer directory; find the directory containing `trustroot.py`, `trustclient.py`, `pure.py`, and this guide.

Every remaining command assumes the R5 directory. R5 imports `pure`, `single`, and other modules by local name. A module path left over from the parent v0.19 directory can load the wrong generation. Start a fresh shell or explicitly restore the earlier environment before switching tracks.

## Verify the R5 inventory

Do this before creating a virtual environment or demonstration files. The parent v0.19 checksum inventory does not replace this one.

Linux:

```sh
sha256sum -c SHA256SUMS
```

PowerShell:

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
'Listed R5 checksums match'
```

The inventory checks listed bytes, not publisher authenticity. Additional files you create later are not automatically included. Preserve the supplied inventory as the reference for your experiment rather than overwriting it to hide local edits.

## Prepare the interpreter

The retained run used Python 3.13.5 and `cryptography==46.0.4`; see [requirements.txt](requirements.txt). R5 uses the standard-library SQLite interface and Ed25519 support from the pinned dependency.

Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python --version
python -m pip show cryptography
```

PowerShell, without activation:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip show cryptography
```

A virtual environment supplies dependency separation, not OS isolation. Prepare dependencies from your chosen trusted package source, and use the disposable environment's own controls for the experiment. The root simulator communicates through direct Python calls, not a configured remote endpoint.

## Understand the objects and trust assumptions

| Object | Source | Role |
|---|---|---|
| Public configuration | `single.config()` | Fixed profile, namespace, instance, public role keys, budget, effect, and resource |
| Registrar key | Synthetic host fixture | Signs registration for one root and configuration |
| Role keys | Synthetic host fixture | Separate operator, four predicate, and witness roles |
| Registration | `single.seal()` with `r5-registration` domain | Binds the root ID and configuration |
| Request | `single.approval()` and `single.packet()` | Signed approval and four bound reports |
| View | `TrustRoot.view()` | Current public configuration, reconstructed state, and root observation time |
| Proposal | `trustclient.propose_from_view()` | Unsigned deterministic candidate transition |
| Root acceptance | `TrustRoot.accept()` | Transactional validation and append in the root-owned history |
| Receipt | Signed `r4-receipt` packet | Historical evidence checked against root history and custody assumptions |

The six role names are `operator`, `source`, `semantic`, `authority`, `integrity`, and `witness`. The registrar is separate from all six. The registration checks distinct keys and prevents aliases across authorities within that intact root database.

The proposal and receipt format still uses the `AC-REDUCTIVE-R4` profile and R4 signing domains. This is intentional R5 compatibility, not an instruction to change the profile string to R5. The root-specific registration uses `r5-registration`.

Private keys in the walkthrough are generated for a synthetic session, held in process memory, and never printed. Provisioning and signing helpers are trusted fixture utilities. Their availability in Python is not proof that independently administered roles or protected key custody exist.

A namespace and instance are identifiers in the model. Registering them in this database does not reserve a global identity. The root ID, pinned configuration, correct object binding, host, storage, clock, and custody of keys remain trust assumptions.

## Run the focused R5 suite

Linux, from the R5 directory:

```sh
python -B -m unittest discover -s tests -p test_trustroot.py -v
```

PowerShell:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -p test_trustroot.py -v
```

The supplied [R5 suite](tests/test_trustroot.py) defines 42 test methods. Process-exit cases use platform features and can skip where unavailable. Preserve the actual count, failures, skips, warnings, and exit status from your environment.

Read `R5Tests.setUp`, `request`, `send`, and `test_success` first. They are the source of the following fixture-shaped example. The test suite's direct state inspection and fault hooks are research instrumentation, not a public administrative API.

## Build a complete synthetic session

Create `demo_r5.py` yourself in the R5 directory of the disposable working copy. The code creates a temporary database, accepts one synthetic mock effect, records one denial, observes state, retrieves the first receipt, and demonstrates a conflicting transaction identity.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pure as p
import single as s
import trustclient as client
from trustroot import TrustRoot

now = 100  # Synthetic logical time; not the machine's wall clock.
root_id = "1" * 64
keys = {role: Ed25519PrivateKey.generate() for role in p.ROLES}
registrar = Ed25519PrivateKey.generate()
config = s.config(keys, 10, "a" * 64)
namespace = config["namespace"]

def make_request(tx, cost=3, fail_source=False):
    approved = s.approval(keys, config, tx, cost, 100, 200)
    request = p.parse(s.packet(keys, approved))
    if fail_source:
        request["reports"]["source"] = s.report(
            keys["source"], "source", approved, "FAIL"
        )
    return p.encode(request)

with TemporaryDirectory() as temporary:
    root = TrustRoot.create(
        Path(temporary) / "root.db",
        root_id,
        p.public(registrar.public_key()),
        {namespace: keys["witness"]},
        clock=lambda: now,
    )
    registration = p.encode(s.seal(
        registrar,
        "r5-registration",
        {"root": root_id, "config": config},
    ))
    pin = root.register(registration)
    print("Registered:", pin == p.digest(config))
    print("Same registration:", root.register(registration) == pin)

    accepted_request = make_request("accepted-demo", cost=3)
    print("Before submit:", root.lookup(namespace, accepted_request))
    receipt = client.submit(root, namespace, accepted_request)
    body = receipt["body"]
    print("Accepted:", body["state"], body["remaining"])

    denied_request = make_request("denied-demo", cost=2, fail_source=True)
    denied = client.submit(root, namespace, denied_request)["body"]
    print("Denied:", denied["state"], denied["reason"], denied["cost"])

    state = p.parse(root.view(namespace))["state"]
    print("State:", state["records"], state["effects"], state["remaining"])

    now = 9999  # New effects no longer have the old approval window.
    same_receipt = client.submit(root, namespace, accepted_request)
    print("Historical receipt:", same_receipt == receipt)

    try:
        client.submit(root, namespace, make_request("accepted-demo", cost=4))
    except p.Block as error:
        print("Conflicting identity:", str(error))
```

Run it with the prepared interpreter:

```sh
python -B demo_r5.py
```

PowerShell:

```powershell
.\.venv\Scripts\python.exe -B .\demo_r5.py
```

The temporary directory and database belong only to this demonstration. The script does not print private keys, dispatch external effects, or supply persistent key custody. Keep your experiment notes outside that temporary directory if you want to retain the observations.

## Interpret the demonstration

These are source-derived expected observations for the unchanged example:

| Printed observation | Expected value | Meaning |
|---|---|---|
| Registered | `True` | The returned configuration pin matches the synthetic public configuration |
| Same registration | `True` | An identical registration returns the same pin |
| Before submit | `None` | No historical row yet exists for that approved transaction |
| Accepted | `EFFECT_RECORDED 7` | A cost-three mock effect was recorded against budget ten |
| Denied | `BLOCKED sentinel:source 0` | A signed non-PASS source report produced a terminal denial with zero charged cost |
| State | `2 1 7` | Two terminal records, one mock effect, seven budget units remaining |
| Historical receipt | `True` | Repeating the exact already-recorded request retrieves its historical receipt after expiry |
| Conflicting identity | `transaction conflict` | Changed content cannot replace the existing transaction |

The keys and resulting hashes vary per execution; the demonstration intentionally prints stable observations rather than exact signatures. The fixed times are test values satisfying integer/window constraints. Do not treat `100` and `200` as a usable live approval policy or mix real seconds with the nanosecond-scale root clock fields.

`BLOCKED` is a recorded terminal state here. It uses a ledger record and transaction identity even though its effect count and charged cost are zero. Reusing that identity does not turn the denial into a later success.

The final lookup is not a new approval. It retrieves history for identical canonical request content. A different request requires a distinct, properly authorized experiment; retry does not silently revise an old transaction.

## Follow the acceptance path

The client [adapter](trustclient.py) has a short, explicit path:

1. `submit(root, namespace, raw)` calls `root.lookup()` first. An identical recorded request returns its existing receipt.
2. If no row exists, `root.view()` supplies public configuration, reconstructed history state, root ID, and observed time.
3. `propose_from_view()` passes those public inputs to `pure.propose()`. This produces canonical unsigned bytes, not a signed acceptance or reservation.
4. `root.accept()` starts its write transaction and reconstructs current root state again.
5. It checks identity conflicts, capacity, observation age, and the proposed exact extension. It replaces the proposal's observation time with root time for independent evaluation.
6. `oracle4.audit()` checks the unsigned transition before the witness key signs it.
7. The root inserts the signed receipt, reconstructs the inserted state, and checks time before committing.
8. The transaction context commits before the caller receives its result.

The client does not retry automatically, persist a pending operation, hold signing keys, or authenticate an endpoint. Its `root` argument is a direct object supplied by the fixture. A fabricated view can produce a plausible proposal; authentic root binding and actual committed history still matter.

The root checks configuration and registration history plus the selected authority's ledger. It does not audit every process, host, database clone, or possible signer outside that object.

## Distinguish denial from rejection

There are two different outcomes to inspect:

| Outcome | Representation | Consequence |
|---|---|---|
| Accepted transition | Signed receipt with `state == "EFFECT_RECORDED"` | A modeled effect row and corresponding budget consumption |
| Definitive modeled denial | Signed receipt with `state == "BLOCKED"` | A terminal row and transaction identity, normally zero charged cost |
| Rejected or unavailable operation | Exception such as `pure.Block`, `sqlite3.Error`, or an injected runtime error | No usable new receipt was returned; inspect the actual history if the commit outcome is uncertain |

Malformed signatures, an unknown authority, a conflicting transaction ID, or an invalid/stale proposal can reject before a new receipt. A properly signed request whose current decision is a sentinel or budget denial can instead become a recorded `BLOCKED` transition.

Time introduces another distinction: a fresh view of an already-expired approval can yield a proposed denial; an earlier proposed success that changes meaning by root acceptance is rejected by revalidation. Do not infer one behavior for every occurrence of the word “expired.” Use the specific fixture and exception/receipt you observed.

Missing reports, unexpected states, signature errors, and nullable fields must be interpreted according to their actual schema. JSON `null` in a successful receipt's `reason`, or Python `None` from an absent lookup, is not a sentinel granting permission or an instruction to continue.

## Explore controlled variations

Start a clean synthetic session for each independent change. Use the complete demonstration's `make_request()` and the named supplied tests as references.

| Question | Controlled change or fixture | Expected class of observation |
|---|---|---|
| Does a non-PASS report admit a mock effect? | Demo's `fail_source=True`; `test_nonpass_vectors` | Recorded denial or rejection according to the exact request; no admitted effect from that report |
| What happens without enough budget? | A fresh request costs more than remaining budget | A valid proposed budget denial can be recorded |
| Can changed content reuse an ID? | Demo's changed cost under `accepted-demo` | Transaction conflict |
| Can a caller use a stale proposal? | `test_stale_proposal` | The root rejects the stale extension |
| Can caller time override root time? | `test_root_time_rebinds_proposal`, `test_caller_cannot_backdate_denial` | Root-time semantics are independently checked |
| Does a valid view reserve an operation? | `test_concurrent_distinct` and stale proposal tests | A view does not reserve state; competitors are evaluated against current history |
| Can role keys be reused? | `test_registration_role_aliases`, `test_registrar_alias`, `test_cross_authority_key_alias` | Registration rejected for the tested aliases |
| Can registration be replayed? | `test_registration_retry` | An identical registered packet returns the existing pin |
| Does a missing root produce an offline effect? | `test_root_unavailable` | The operation cannot record a new effect through this client |

Do not edit receipt signatures, internal ledgers, or trust pins to make a rejected operation appear accepted. Such changes can be useful as explicitly labeled fault experiments, but they change the question being tested.

## Handle replay and uncertain outcomes

Retain the exact canonical request bytes and transaction ID until the outcome is known. If a call is interrupted, ask the actual root's `lookup(namespace, raw)` for that same request. Do not invent a new request body under the old identity.

The protocol recognizes identical historical requests even when the original approval window has expired. Changed content under the same ID conflicts. This is local history lookup, not renewed permission for another effect.

There is no R5 `recover()` method. The R4 `Single.recover()` API belongs to a different checkpoint contract. Follow the R5 `lookup()`/`submit()` path and [reopen fixture](tests/test_trustroot.py) instead of importing R4 recovery semantics into it.

An exception after a possible commit is not proof that no row exists. The supplied before/after-commit process-exit tests exercise bounded cases where available. A returned witness signature alone is also insufficient: R5 receipts do not carry a root-specific origin proof, and another writer with the same witness key can produce an indistinguishable receipt.

If the root itself is unavailable or its authenticity is uncertain, the client supplies no offline acceptance or alternate signer. Preserve the request and observation rather than dispatching an external operation on the strength of an unsigned proposal.

## Study reopening and state custody

`TrustRoot.create()` exclusively creates a new database. Reopening an existing experiment uses `TrustRoot(...)` with the expected root ID, registrar public key, witness-key mapping, and clock. Read `test_reopen_and_lookup` before attempting this in a separate experiment; the short demonstration deliberately discards its temporary state.

Retain the experiment's public configuration and pins together with the distinct synthetic private keys if testing reopening. Do not publish private keys in result logs. Creating a new root after losing state is a new authority experiment, not recovery of the previous one.

The root-owned history must remain trusted for R5's conditional guarantees. The tests deliberately demonstrate that restoring a valid old root database can permit reacceptance and that cloned root state plus keys can support independent acceptance. Internally valid signatures do not distinguish an intact current root from a coordinated clone or rollback by themselves.

The implementation has fixed bounds:

| Bound | Current source value | Where |
|---|---:|---|
| Registered authorities per root | 16 | `trustroot.MAX_AUTHORITIES` |
| Terminal records per authority | 256 | `pure.MAX_RECORDS` |
| Packet size | 16,384 bytes | `pure.MAX_PACKET` |
| Maximum approval window | 60,000,000,000 clock units | `pure.MAX_WINDOW` |
| Maximum proposal observation age | 1,000,000,000 clock units | `trustroot.MAX_AGE_NS` |

The default root clock is nanoseconds from `time.time_ns`. The bounds do not establish a trusted-time guarantee, global quota system, denial-of-service defense, rotation procedure, or operational epoch extension. Registration has no removal/reset route in this simulator. Do not reset storage to evade a capacity or history restriction.

## Run the bounded abstract model

From the R5 directory:

```sh
python -B trustmodel.py
```

PowerShell:

```powershell
.\.venv\Scripts\python.exe -B .\trustmodel.py
```

The source and retained evidence describe an exploration of **27 reachable states**, **783 transitions**, and **29 operations**. It uses two transaction IDs, two possible registrations, one namespace, and initial budget two.

The model checks properties such as append-only rows, transaction uniqueness, budget consistency, registration monotonicity, and idempotence of repeating an operation. It is an abstract model, not an execution of `TrustRoot`, SQLite, Ed25519 verification, OS failures, or a production transport. Its state space excludes root rollback and cloning by design; those limitations are exercised separately in the implementation fixtures.

## Select regression coverage

Run commands sequentially and retain separate outputs.

| Scope | POSIX command from R5 directory | What it covers |
|---|---|---|
| R5 root | `python -B -m unittest discover -s tests -p test_trustroot.py -v` | 42 supplied R5 test methods |
| R4 single-ledger predecessor | `python -B -m unittest discover -s tests -p test_single.py -v` | Retained R4 behavior and limits |
| R1–R5 reductive suites | `python -B -m unittest discover -s tests -v` | Retained reduced generations plus R5 |
| Abstract model | `python -B trustmodel.py` | Bounded model exploration |

For the embedded elementary v0.19 comparison, use a subshell so your working directory is restored:

```sh
(cd comparison/v019 && python -B -m unittest discover -s tests -v)
```

PowerShell equivalents for cumulative and comparison runs:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -v
$r5Python = (Resolve-Path .\.venv\Scripts\python.exe).Path
Push-Location .\comparison\v019
try {
    & $r5Python -B -m unittest discover -s .\tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Comparison suite failed or was interrupted' }
} finally {
    Pop-Location
}
```

The historical evidence observed 45 R1, 40 R2, 41 R3, 41 R4, 42 R5, and 53 elementary comparison cases passing across runs: 262 distinct observed passes. The combined cumulative process was interrupted by a 200-second tool timeout after inherited cases had completed and before R5 finished. Separate final R5 and elementary runs completed. This is not a completed single 262-case cumulative execution.

The parent package's full 479-case v0.19 suite is separate and was not rerun as part of that R5 record. Earlier R1 resource warnings and platform-specific skips remain relevant. Do not discard them or compare platform counts without stating what actually ran.

## Read limitation tests correctly

| Test | Limitation deliberately demonstrated |
|---|---|
| `test_limit_root_rollback` | Root database freshness is not protected against restoring its own old snapshot |
| `test_limit_root_clone` | Copyable root state and keys do not establish unique global authority |
| `test_limit_fabricated_root_view` | The stateless client's view/endpoint authenticity is not implemented |
| `test_limit_receipt_origin_not_root_bound` | A witness receipt lacks root-specific origin binding |

These names are in the focused R5 test file. A passing limitation test confirms the expected limitation. It is not evidence that rollback, cloning, endpoint substitution, or receipt-origin confusion was prevented.

Compare the observations with [the security disposition](SECURITY.md). The tests and model establish bounded facts under their stated assumptions; they do not independently administer the evaluator, oracle, root, host, clock, or key custody.

## Troubleshoot

| Symptom or message | Check | Next step |
|---|---|---|
| Import of `pure` or `single` fails | Correct R5 directory and interpreter | Start with this directory and its environment |
| Wrong module generation appears | Existing `PYTHONPATH` and parent-package imports | Use a fresh shell and avoid mixing v0.19/R5 paths |
| `canonical registration` or `canonical proposal` | Exact bytes supplied and encoding helper | Compare with the fixture's `pure.encode`; do not submit hand-edited signed data |
| `signature` | Signing domain, role, packet body, and configured public key | Use the correct synthetic fixture key; preserve the rejection |
| `unregistered authority` | Namespace and completed registration | Compare the signed registration with the root/configuration you intended |
| `witness custody` | Namespace-to-witness mapping and configured witness key | Resolve the synthetic provisioning mismatch |
| `namespace conflict` or key alias | Exact prior registration and distinct role keys | Treat the conflict as a restriction; do not overwrite registry rows |
| `transaction conflict` | Whether an existing ID was reused with different content | Recover the original request/receipt rather than replacing it |
| Stale/future observation or clock rollback | View age, actual test clock, and current history | Inspect the time/stale fixture; an old proposal is not a reservation |
| Signed `BLOCKED` receipt | Its `reason`, cost, transaction ID, and resulting state | Record a terminal denial, not an absent operation |
| `sqlite3.Error` | Existing file, interrupted root, lock contention, or fixture cleanup | Preserve evidence and determine whether the prior transaction committed |
| Process-exit tests skip | OS support for the fixture mechanism | Record the unexercised coverage |
| Model passes but a limitation remains | Model assumptions versus implementation test | Keep both observations; the model does not cover every fault |

## Record and close the experiment

Record the commit, chosen track, dependency/interpreter versions, platform, inventory result, exact commands, full result counts, warnings, and exit status. For custom experiments, record the synthetic namespace, instance/root identifiers, public configuration pin, exact request identity, expected transition, observed receipt or exception, and whether the outcome is known.

Keep private keys out of shared notes. If testing persistence, retain the necessary synthetic custody material separately inside the disposable environment until the experiment is closed. Label intentionally restored or cloned stores so they cannot be mistaken for an intact original root.

The example's temporary directory is removed when its context exits. That cleans up the demo database; disposal of the surrounding environment is a separate lifecycle operation. Retain only the bounded, non-sensitive evidence needed to explain the run, then discard the environment using its own controls.

## Source map

| Topic | Source |
|---|---|
| Root registration, views, lookup, acceptance | [trustroot.py](trustroot.py) |
| Stateless client path | [trustclient.py](trustclient.py) |
| Public config, approval, report, packet helpers | [single.py](single.py) |
| Pure evaluator and wire constraints | [pure.py](pure.py) |
| Independent history reconstruction | [oracle4.py](oracle4.py) |
| Bounded abstract model | [trustmodel.py](trustmodel.py) |
| R5 fixtures, limitations, and process exits | [root tests](tests/test_trustroot.py) |
| Retained R4 checkpoint workflow | [single-ledger tests](tests/test_single.py), [R4 baseline README](baseline-r4/README.md) |
| Recorded results and run interruption | [R5 summary](validation/r5-summary.json), [validation directory](validation/) |
| Publication/provenance boundary | [PUBLICATION.md](PUBLICATION.md), [SHA256SUMS](SHA256SUMS) |
| Other published track | [v0.19 how-to](../HOWTO.md) |

This guide adds documentation only. It does not change source behavior, resolve recorded limitations, supply a live service, or choose a license. Preserve the package's existing research and licensing boundaries when describing your results.
