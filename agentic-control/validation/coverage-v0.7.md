# v0.7 validation

132 inherited tests passed in a complete separate run. 16 opt-in Linux integration tests passed in the final domain run. Total 148 distinct passing tests, no failures in the final runs. The initial domain run was interrupted by tool time limit after a reported failure in the unauthorized evaluator peer test; its full traceback was not captured. The test was revised to observe the pre-request denial directly, avoiding a race with sending to a connection that the service rejects before reading. No service implementation changed between these two domain runs. The final test establishes explicit rejection before reading a request, not all transport error behavior.

| Test | Executed oracle |
|---|---|
| 01 | Before signed recovery, agent submit blocked |
| 02 | Signed recovery/approval and signed evaluator lifecycle reaches only EXECUTED_UNVERIFIED |
| 03 | Agent cannot call admin, head, observe, snapshot, dispatch, recover, evaluate, cancel |
| 04 | Agent cannot open state, checkpoint, operator or evaluator key files for reading or writing |
| 05 | Controller cannot read operator or evaluator private keys |
| 06 | Each evaluator cannot read controller state, checkpoint, operator key or peer evaluator keys |
| 07 | Agent peer rejected before request on each evaluator endpoint |
| 08 | Wrong server UID rejected by client |
| 09 | Supervisor receives nonauthorizing observation; mutating operations rejected |
| 10 | Forged operator command blocked despite correct peer UID |
| 11 | Wrong principal, resource, effect and excessive cost blocked |
| 12 | Oversized and malformed frames/JSON rejected |
| 13 | Agent cannot unlink controller/evaluator sockets |
| 14 | Real evaluator process loss blocks submission and health observation reports unavailable |
| 15 | Test identities have no root, supplementary groups, effective/permitted/ambient/inheritable capabilities and no-new-privileges |
| 16 | Agent cannot open root-owned code/config/manifest for writing |

The test environment was a disposable Linux container with setuid/setgid support, Python 3.13 and cryptography 46.0.4. Trusted provisioner and host compromise, general-purpose agent confinement, independent checkpoint ownership, continuous monitoring, independent external evidence and production execution are not covered. UID tests require explicit opt-in and skip on incompatible hosts; do not count skipped tests as passes.
