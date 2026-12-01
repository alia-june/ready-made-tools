# Harness method: lessons, patterns and anti-patterns

Freeze the baseline; define independently expected results; build the harness; challenge the harness with malformed reports, omissions, forced caps and mutations; patch the candidate; rerun baseline and adversarial checks; preserve failed cases; publish the limits with the results.

Patterns: strict type checks, exact test inventories, explicit completeness, deterministic fixture ordering, conserved budgets, monotonic uncertainty, independent oracle construction, temporary mutation copies and provenance-bound reports.

Anti-patterns: counting a timed-out run as successful, treating Boolean as integer identity, counting overlapping tests as independent assurance, masking a negative test with an unrelated restriction, accepting a favorable branch of an ambiguous set, equating a reference match with authority, silently importing a donor's provisional policy, or making a finite endpoint appear globally fresh.

A negative test should isolate the restriction under evaluation. A hardwall is an identified limitation, not permission to invent an assurance bridge. Every proposed reconciliation should preserve original evidence.
