# P03: One known history, one unresolved question

A report can match the history you expected without proving that history occurred. This lab asks how many of the histories in a fixed catalog could have produced a given observation. Its open-world extension asks what happens when that catalog might be incomplete.

## Follow one observation

The [R22 validator](../observational-ambiguity/validate_open_world.py) checks a real case from the finite catalog where the retained-latch model finds exactly one matching history. Compare the two assessments:

```text
R21, fixed catalog : MODEL_CONSISTENT_ONLY
R22, open world    : OPEN_WORLD_AMBIGUOUS
Known matches      : 1
Unknown world      : still possible
Permitted actions  : none
```

This is a transcription of the validator's checks, not a console transcript. The second result keeps the known match. It changes what you can conclude from it: the observation does not rule out a history outside the catalog. An observation that does not match any known history is classified separately as `OUTSIDE_ENUMERATED_MODEL`; it also supplies no action authority.

## Read the saved output

The [recorded R22 result](../observational-ambiguity/OPEN_WORLD_VALIDATION.json) contains:

```json
{
  "failed": [],
  "passed": 19957,
  "scope": "OPEN_WORLD_DIAGNOSTIC_ONLY",
  "total": 19957
}
```

The count measures checks against the published model, not the number of real failures covered. The test includes the singleton case above and confirms that the modeled assessments do not authorize restart, admission, or spending.

[Module and local run instructions](../observational-ambiguity/README.md) · [Research scope](../SECURITY.md) · [Back to SF API Application](../README.md)
