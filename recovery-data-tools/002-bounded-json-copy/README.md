# Bounded JSON-value copy

`copy_json(value, *, max_depth=64, max_items=100_000, max_scalar_cost=8_388_608)` returns a detached structural tree. Admits exact list and dict containers, exact string keys, and exact str, int, finite float, bool and None scalars. Immutable scalars may be shared; mutable aliases expand independently. Cycles and unsupported values are rejected. No parsing, serialization, fallback or execution authority. `CopyRejected` denotes contract/limit rejection, not every runtime exception.

Root depth is zero. Items count keys, values and containers per occurrence. Limits are exact integers between zero and their default ceilings. Cost units: str 12*len+2, int bit_length+2, float 32, bool/None 5, container 2. These are accounting units, not physical memory or encoded-size quotas. Large integers and lone surrogates are retained; wire interoperability is not asserted. Requires stable inputs and trusted interpreter; concurrent mutation and actual exhaustion are outside the contract. No partial tree is returned on rejection.

Run `python -m unittest -v` (10 methods, including 2,000 deterministic differential values; seed 8002).
