# checkpoint-consistency-lab

Abstract checkpoint writes, intent/high-water, interrupted retirement and finalization, journal consistency.

SF API Application — divergent seed of SF API Foundation. Synthetic research preview, non-canonical. MIT (repository license).

## Run

From this directory, with Python 3.10+ and reviewed source:

```sh
python -B supervise.py --self-test
```

## Fresh validation and limits

4,107 checks; 11 controls; 656 reachable states for the fixed catalog. No actual storage or crash durability. Individual writes remain abstract atomic events.

## Recorded output

Excerpt from the checked-in [validation report](VALIDATION.json). Other fields are omitted.

```json
{
  "report": {
    "passed": 4107,
    "total": 4107,
    "states": 656,
    "scope": "R20_FIXED_CATALOG_SYNTHETIC_ONLY"
  }
}
```

The 656 states are reachable states in the model. The result does not test persistence on physical storage or survival after a real crash.

See the public [security and scope notes](../SECURITY.md) and [ethics notes](../ETHICS.md). Do not run untrusted code with this supervisor.
