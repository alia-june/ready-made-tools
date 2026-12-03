# Reproduction guide

[Tool Factory](README.md) · [Release ledger](RELEASES.md) · [TODO](TODO.md)

## 1. Select an edition and a revision

Use the publication commit in the [release ledger](RELEASES.md) as a reference for inspection. Review all code, security notes, and applicable license notices before executing anything. Use a separate, unprivileged development environment, with reviewed dependencies and finite synthetic inputs. No shipped runner is a sandbox.

## 2. Check file identity before execution

Each release includes `MANIFEST.json` with a `files` array of paths, byte counts and SHA-256 digests. Inspect the manifest against a separately accepted revision. For each listed regular file, compare its exact bytes and size to the recorded values; also check that the release contains only the expected files plus the manifest. Reject unexpected paths, duplicate entries, symlinks, missing files, or mismatches instead of rewriting the reference. This is a description of the check, not a new verification program or an independent trust claim.

## 3. Reproduce the intended profiles

Run the following commands **from the corresponding edition directory**, after reviewing the original release instructions. A tested dependency profile is not a recommendation to run arbitrary packages or a claim that these versions are free of vulnerabilities.

### PUB-A

Python standard library. No external dependency is needed for these selected profiles.

```sh
python -I -B qualification/tests/pilot_001b_only.py
python -I -B qualification/tests/pilot_005a.py
python -I -B qualification/tests/pilot_005bce.py
```

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_001b_only.py](pub-a/qualification/tests/pilot_001b_only.py) | 1,546 |
| [qualification/tests/pilot_005a.py](pub-a/qualification/tests/pilot_005a.py) | 8,232 |
| [qualification/tests/pilot_005bce.py](pub-a/qualification/tests/pilot_005bce.py) | 4,108 |

### PUB-B

Python standard library (selected profiles). No external dependency is needed for these selected profiles.

```sh
python -I -B qualification/tests/pilot_005d_only.py
python -I -B qualification/tests/pilot_005f_manual.py
python -I -B qualification/tests/pilot_005ij.py
python -I -B qualification/tests/test_preview_boundary.py
```

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_005d_only.py](pub-b/qualification/tests/pilot_005d_only.py) | 1,033 |
| [qualification/tests/pilot_005f_manual.py](pub-b/qualification/tests/pilot_005f_manual.py) | 3,109 |
| [qualification/tests/pilot_005ij.py](pub-b/qualification/tests/pilot_005ij.py) | 2,601 |
| [qualification/tests/test_preview_boundary.py](pub-b/qualification/tests/test_preview_boundary.py) | 9 (boundary observations) |

### PUB-C

Python + mpmath 1.3.0. See [tested dependency versions](pub-c/requirements-tested.txt). External packages are not bundled.

```sh
python -I -B qualification/tests/pilot_006ab_only.py
python -I -B qualification/tests/pilot_006c_only.py
python -I -B qualification/tests/pilot_006j.py
python -I -B boundary_check.py
```

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_006ab_only.py](pub-c/qualification/tests/pilot_006ab_only.py) | Exact and linear algebra: 6,284 |
| [qualification/tests/pilot_006c_only.py](pub-c/qualification/tests/pilot_006c_only.py) | 4,302 |
| [qualification/tests/pilot_006j.py](pub-c/qualification/tests/pilot_006j.py) | 3,622 |
| [boundary_check.py](pub-c/boundary_check.py) | 10 (boundary observations) |

### PUB-D

Python + NumPy 2.3.5 + mpmath 1.3.0. See [tested dependency versions](pub-d/requirements-tested.txt). External packages are not bundled.

```sh
python -I -B qualification/tests/pilot_006cdi_v2_proposed.py
python -I -B qualification/tests/pilot_006h_v2_D06_candidate.py
python -I -B boundary_check.py
```

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_006cdi_v2_proposed.py](pub-d/qualification/tests/pilot_006cdi_v2_proposed.py) | 7,902 (includes 4,302 shared interval checks) |
| [qualification/tests/pilot_006h_v2_D06_candidate.py](pub-d/qualification/tests/pilot_006h_v2_D06_candidate.py) | 5,149 |
| [boundary_check.py](pub-d/boundary_check.py) | 27 (boundary observations) |

Repeat each command with `-O` before the script path to exercise optimized Python. Do not use `assert` alone as an admission mechanism. Keep the normal and optimized reports separate. Record the exact Python version, platform, dependency versions, revision, command, exit status and observed totals. A runner's historical `promotion: HOLD` means production qualification remains held.

## 4. Interpret results

A passing boundary observation may confirm that a resource cap is not enforced or evidence can become stale. A hash match confirms the compared bytes only. A test count is not an independent proof count. If a test diverges, preserve the actual output and environment; do not edit expected results merely to pass. If an optional dependency is absent, report that profile as not run rather than as a successful test.

No new executions were performed by this documentation edition.
