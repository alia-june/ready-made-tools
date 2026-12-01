# observational-ambiguity

Finite observation equivalence classes, retained/erasable latches and unknown-world diagnostics.

SF API Application — divergent seed of SF API Foundation. Synthetic research preview, non-canonical. MIT (repository license).

## Run

From this directory, with Python 3.10+ and reviewed source:

```sh
python -B supervise.py --self-test
python -B validate_open_world.py
```

## Fresh validation and limits

R21: 37 checks and 10 controls, 9,976 classes per envelope; R22 extension: 19,957 checks. The open-world extension compares each modeled membership and no-authority ceilings; its deny-only monotonicity is trivial. The fixed catalog is not an exhaustive real-world fault universe.

## Recorded output

Excerpt from the checked-in [validation report](VALIDATION.json). Other fields are omitted.

```json
{
  "report": {
    "passed": 37,
    "total": 37,
    "scope": "R21_FIXED_CATALOG_FAULT_ENVELOPES_ONLY"
  }
}
```

These 37 checks apply to the fixed base catalog. A passing report does not identify the true history when multiple histories fit the same observation.

See the public [security and scope notes](../SECURITY.md) and [ethics notes](../ETHICS.md). Do not run untrusted code with this supervisor.
