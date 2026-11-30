# v0.11 validation accounting

| Suite | Executed result |
|---|---:|
| Continuity (UID integration enabled) | 28/28 |
| Kernel | 53/53 |
| Durability | 25/25 |
| Historical verification | 37/37 |
| Judgment (UID integration enabled) | 24/24 |
| Total current passes | 167 |
| Other inherited cases (isolated 25, anchored 29, domains 16, trust 23) | 93 not rerun |
| Cumulative executable cases | 260 |

The 28 new tests include an explicit known-limit demonstration: joint restoration of both databases returns the gate to genesis. It is not attack prevention. Historical verification also contains a joint rollback demonstration. All 167 tests passed their stated assertions, not necessarily a desired security property. One actual separate-UID gate integration fixture exercises filesystem denial, supervisor mutation denial, signed lifecycle, duplicate rejection and service unavailability. Its candidate judgment and sentinel signatures are produced by the trusted test process, not a full multi-service deployment. Exception-based fault injection covers before/after commit; real process termination is tested for gate availability only. All earlier suites and their historical logs retained; no full cumulative pass claimed.
