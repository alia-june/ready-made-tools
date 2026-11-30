# Anti-patterns

Treating a signed assertion as truth; treating a PASS or receipt as authority; counting successful legacy execution as gate-mediated execution; automatic trust rebaseline; retrying on lost acknowledgement; using same-store checksum as independent anchor; inferring causality solely from timestamps; assuming a separate process is a security domain; treating test count as complete proof; treating historical records as current executed tests; hiding known limitations or changing historical errors silently.

## v0.12 update

Treating retirement as rollback or external absence; treating an offline witness as mandatory admission; using an old adapter on a new store; silently skipping witness revisions; hashing a mutated signed envelope.


## v0.13 update

Trusting gate-signed fingerprint alone; counting legacy candidate effects as witnessed effects; claiming two stores prevent joint rollback; treating replayable historical timestamps as independent time proof; skipping a revision or automatically rebasing after a fault.


## v0.14 update

Calling locally recorded candidate transitions protected effects; deleting abandoned history; equating role strings with authenticated peers; counting skips/timeouts as passes; equating hash chain with rollback immunity.


## v0.15 update

Treating local journal write as anchored effect; using signed but invalid transitions as proof; silently catching up mismatched heads; labeling same-host dual storage as joint rollback resistance; counting known-limit assertions as successful prevention.


## v0.16 update

Treating rollback as interruption without independently retained head; reviving expired original approval via new recovery signature; restarting branch at fresh unbound genesis; silently dropping tombstones; equating reference role parameter with authenticated identity.

## v0.17 update

Fresh genesis as reset; reusing retired identifiers; restoring unverified budget; trusting a fresh signature as proof of unique latest state; treating source change detection as writer exclusion; mistaking a caller-supplied head for an independently protected witness; duplicating successors.


## v0.18 update

Treat public fencing identifier as authority, accept caller-reported head as independent evidence, infer globally exclusive writer from a single SQLite database, recreate authority to clear pending constraints.


## v0.19 — tranche 55 cutoff

Treating direct authority writes as v0.19 effects; treating joint rollback demonstration as prevention; resetting history to repair mismatch; silently advancing beyond tranche 55; inferring OS isolation from an in-process test.


## Tranche 55 post-freeze assurance supplement

Treating subsequent divergence detection as prevention; checking only one role pair for key aliasing; counting expected vulnerability reproductions as attack prevention.
