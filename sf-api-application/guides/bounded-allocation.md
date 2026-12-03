# P05: Check one ledger's arithmetic, then split it in two

The lab tracks a finite budget inside a single shared ledger. The [harness](../bounded-allocation-lab/harness.py) checks that unallocated units, outstanding claims, and recorded observations add up to the initial budget. It also checks replay and retains conflicting evidence instead of treating a disagreement as permission to move resources.

## Work the arithmetic

Here is a small illustration of the invariant. The numbers show categories in the accounting, not a transcript or a grant of resources.

```text
Initial budget       2
Unallocated          1
Outstanding claims   0
Recorded observations 1
Check                1 + 0 + 1 = 2
```

Now give two independent ledgers an initial budget of one each. Each can record one observation and pass its local check. Together they record two observations against what was supposed to be one shared unit. The [allocation countermodel](../research/COUNTERMODELS.md) illustrates why the two local results cannot prove global conservation. The harness's fork check expects the comparison to hold, confer no authority, and expose no spendable budget.

## Read the saved output

Selected fields from the [recorded P05 report](../bounded-allocation-lab/VALIDATION.json):

```json
{
  "passed": 10054,
  "total": 10054,
  "schedules": 10000,
  "depth": 4,
  "scope": "SINGLE_SHARED_LEDGER_SYNTHETIC_ONLY"
}
```

The schedule count comes from a fixed alphabet and depth. It does not establish behavior for arbitrary sequences, independent ledgers, or real-world allocation.

[Module and local run instructions](../bounded-allocation-lab/README.md) · [Research scope](../SECURITY.md) · [Back to SF API Application](../README.md)
