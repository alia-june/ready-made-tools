# Checked structural copy

`checked_copy(root, *, max_items=100000, max_depth=64, max_cost=8388608)` copies stable exact Python lists, string-keyed dictionaries, tuples, deques and bytearrays, with exact immutable scalars (None, bool, int, float, complex, str, bytes). Sets, frozensets, composite keys and subclasses are rejected. No fallback. Immutable scalar identity may be shared. Mutable shells are allocated before tuple resolution, then populated; tuple memoization avoids expanded DAG traversal. Internal checks verify mutable identity separation, shape, edge correspondence, byte content and deque capacity. Empty tuples may share identity.

Limits are encounter, immutable-resolution depth and estimated scalar cost limits, not CPU or memory quotas. Stable inputs and trusted interpreter required; concurrent mutation and actual exhaustion are outside scope. No execution authority.

Run `python -m unittest -v` (5 methods, including 500 generated cyclic/shared list graphs; seed 10004).
