# Restricted lexical research utilities — PUB-B v0.1.0

**Research preview. MIT for first-party material. Not a production system or security certification.**

| ID | Interface | Scope |
|---|---|---|
| 005-D | Relation traversal | Finite stable graphs; per-parent output quota, not a work bound |
| 005-F | Grammar parser | Manual vocabulary only |
| 005-I | Alias resolver | Synthetic catalog; proposals only |
| 005-J | Session history / proposal helpers | Synthetic callbacks and local history |

No WordNet adapter or data, actual catalog, external provider, command or file dispatch, execution engine, or authority plane included. The grammar source retains an optional WordNet import and CLI; these paths are not qualified. Alias resolution is not authorization. Session history is not a durable ledger. Do not supply untrusted callbacks, iterators, mappings, or unbounded graph input. The graph's visited-edge scan has no enforced work ceiling, and its per_level_limit is per parent.

Review code and run in an externally isolated unprivileged development environment. Python standard library for the selected profiles only. From this directory:

```sh
python -I -B qualification/tests/pilot_005d_only.py
python -I -B qualification/tests/pilot_005f_manual.py
python -I -B qualification/tests/pilot_005ij.py
python -I -B qualification/tests/test_preview_boundary.py
```

Repeat with -O before script path. Fixed pilot totals 1,033 / 3,109 / 2,601; additional finite observations 9. No sandbox, authentication or security certification. No actual provider invocation or dispatch.

## Provenance and qualification

AI-assisted first-party development, with original candidate source and fixed test bytes preserved. Tested on Python 3.13.5. The four runners report 6,752 checks in each normal and optimized mode; nine checks characterize boundaries, not mitigations. The historical pilot `promotion: HOLD` field refers to production qualification, not this proposed source publication. See LICENSE, NOTICE, SECURITY.md and MANIFEST.json.
