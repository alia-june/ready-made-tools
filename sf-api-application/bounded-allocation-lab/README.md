# bounded-allocation-lab

Single shared ledger accounting, replay, merge, retirement and contradiction retention.

SF API Application — divergent seed of SF API Foundation. Synthetic research preview, non-canonical. MIT (repository license).

## Run

From this directory, with Python 3.10+ and reviewed source:

```sh
python -B supervise.py --self-test
```

## Fresh validation and limits

10,054 checks; 17 controls. Global conservation across independent ledgers remains unproven. No actual allocation entitlement or authenticated identity.

## Recorded output

Excerpt from the checked-in [validation report](VALIDATION.json). Other fields are omitted.

```json
{
  "report": {
    "passed": 10054,
    "total": 10054,
    "scope": "SINGLE_SHARED_LEDGER_SYNTHETIC_ONLY"
  }
}
```

The checks concern one modeled shared ledger. They do not establish conservation across independent ledgers or authorize real allocations.

See the public [security and scope notes](../SECURITY.md) and [ethics notes](../ETHICS.md). Do not run untrusted code with this supervisor.
