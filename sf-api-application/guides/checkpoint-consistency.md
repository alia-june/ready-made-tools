# P04: Read a checkpoint interrupted at its first write

During a checkpoint transition, the current slot, intended successor, and final marker can describe different stages of the same change. The lab represents each write as an abstract event and checks whether the assessor preserves that distinction at each cut in the modeled schedule.

## Walk the first transition

The [R20 harness](../checkpoint-consistency-lab/harness_r20.py) compares the implementation with a separately enumerated sequence of expected fields and statuses. Here are three points from its first generation transition:

| What the model has recorded | Expected assessment | Diagnostic budget |
| --- | --- | --- |
| The prior fixture is finalized and matched | `MATCHED_FINALIZED_FIXTURE` | 21 |
| `WRITE_INTENT` names the next generation; the head has not advanced | `HEAD_PENDING` | Not reported |
| The new generation's final marker is published and the fixture matches | `MATCHED_FINALIZED_FIXTURE` | 20 |

Those numbers are diagnostic values in the fixture. None is a spendable budget. No row permits restart or admission. The harness separately checks a countermodel where losing the first intent write while the witnesses are stale can look like the older finalized state. A matched status alone does not establish freshness.

## Read the saved output

Selected fields from the [recorded R20 report](../checkpoint-consistency-lab/VALIDATION.json):

```json
{
  "passed": 4107,
  "total": 4107,
  "states": 656,
  "scope": "R20_FIXED_CATALOG_SYNTHETIC_ONLY"
}
```

The 656 states are reachable in the fixed model. The lab does not measure the durability of a disk write or demonstrate recovery after a physical crash.

[Module and local run instructions](../checkpoint-consistency-lab/README.md) · [Research scope](../SECURITY.md) · [Back to SF API Application](../README.md)
