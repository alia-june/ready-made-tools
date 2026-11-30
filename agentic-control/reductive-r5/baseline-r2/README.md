# Agentic Control — Reductive R2

**Synthetic research candidate only. No production security enforcement or real external effects.** Construction resumed by Operator authorization; production gate remains locked. R1 and v0.19 are preserved historical baselines. See SECURITY.md before testing.

## Goal

Keep R1's narrow effect language, fixed genesis, six distinct role keys, single SQLite ledger and terminal idempotent states. Add exact continuity checking and a separately implemented history oracle, without introducing another distributed commitment protocol or bringing back the subtracted capabilities.

R2 has no live predecessor, dynamic policy, key rotation, branch resumption, successor creation, external tool dispatcher or automatic trust rebaseline. `EFFECT_RECORDED` means only a committed row in the synthetic ledger. Reports are signed inputs rather than deployed independent semantic evaluators. All host code, database placement, clock, configuration and key custody are trusted reference assumptions.

## Control path

- Trusted provisioning fixes a 256-bit instance identifier in the signed configuration; the host supplies a trusted configuration digest. The authority filename is fixed within an administratively protected root; exclusive file creation prevents competing initializations at that path.
- Before every submission, including historical retries, compare the caller's independently retained `(configuration digest, sequence, receipt head)` with the ledger within a SQLite write transaction. A mismatch blocks; it cannot reset the baseline.
- Verify signed approval and all four required sentinel reports. Independently check fixed scope, budget and time. Record at most one terminal decision per transaction ID. An identical retry at the current checkpoint returns the existing receipt. A changed payload under the same ID is rejected.
- Reconstruct the ledger using the separate `oracle.py` implementation before admission and again on the uncommitted candidate row. An oracle failure, disagreement or exception cannot fall through to commitment.
- The checkpoint holder explicitly advances its retained pin using the next signed receipt. If acknowledgement is lost, `recover` can return the exact matching one-entry extension without writing anything or granting new authority. Ordinary submission never silently advances the retained pin. Multi-entry gaps, rollback against a current pin, and wrong requests block.

The retained pin must come from an independent trusted holder, NOT a proposal-generating agent or a store restored with the authority database. This candidate does not implement that holder or independently authenticate its identity; the API explicitly receives its pin. `advance_checkpoint` is a signature-and-prefix checker, not a standalone semantic verifier, so it must consume an independently verified exact receipt. The history oracle is independently written but runs in the same process, with common cryptographic and serialization dependencies. It does not establish protection from compromise of both implementations or of the host. Joint rollback and copied provisioning identities remain possible.

## Reproduce

In a disposable environment, Python 3.13.5 / cryptography 46.0.4:

```sh
python -m venv .venv
# activate the environment for your platform
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_anchored.py -v
python -m unittest discover -s tests -p test_reduced.py -v
cd comparison/v019
python -m unittest discover -s tests -v
```

The last command exercises only the original elementary kernel. No privileged tests, live services or real credentials are necessary. The tests create ephemeral synthetic keys and temporary databases. See `tests/test_anchored.py` for provisioning, submission, read-only recovery, independent inspection and the deliberately reproduced limitations. Historical R1 logs and registers are preserved; they are not fresh R2 evidence. This is not a publication-anonymization pass.

## Results

40 R2 tests passed (including 2 deliberate limitation demonstrations), 45 R1 tests passed (including 2 limitation demonstrations), and 53 original elementary v0.19 tests passed. 138 cases were executed across these three suites in this cycle. 16 comparison vectors in the common fixed-policy mock-operation subset agree between v0.19 elementary admission and R2. No full 479-case v0.19 regression rerun and no new reproduction of the original four hammer cases in this cycle. R2 tests include 16 binary sentinel vectors, 28 signed non-PASS inputs, 8 missing/forged reports, all 15 role-key pairs, 512 malformed packets, 200 state model steps, 12 same-checkpoint concurrent submissions, 8 competing budget submissions, 8 concurrent provisioners, actual process termination before/after commit, and a genuine SQLite snapshot rollback. Counts of iterations are not additional unittest cases.

R2 fixes neither H55-E01 nor H55-E02 in v0.19. It avoids the former through prior capability subtraction and rejects the demonstrated role aliases within its fixed six-key model. Global provisioning uniqueness and simultaneous rollback remain unresolved. Review required before additional deployment or new capability construction. Production gate locked.

## Files

- `anchored.py` — R2 restricted authority.
- `oracle.py` — separate raw-history reconstruction implementation.
- `tests/test_anchored.py` — R2 fall-through, idempotency, conditional rollback, fault and differential tests.
- `reduced.py`, `tests/test_reduced.py` — byte-identical R1 executable baseline.
- `comparison/v019/` — byte-identical elementary v0.19 kernel and tests.
- `baseline-r1/`, `records-r1/`, `validation-r1/` — preserved R1 history (the original manifest inside `baseline-r1` describes the original archive, not this directory layout).
- `records/`, `validation/` — current tranche status, findings and run logs.

Licensing and publication review remain pending. No production deployment or remote repository mutation was performed.
