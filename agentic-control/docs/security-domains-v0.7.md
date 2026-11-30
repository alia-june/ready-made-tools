# v0.7 — Independent security-domain candidate

## Objective and threat model

Extend v0.6 without replacing its kernel, durable store, signed administrator protocol or report verification. Test OS discretionary access control and kernel-provided Unix peer credentials against unprivileged agent and peer processes. A trusted provisioner controls root-owned code/config, interpreter/dependencies, directory ownership, UID assignments and process launch. Root and malicious controller are outside the protected model. An agent with arbitrary host code is not sandboxed from all host resources or networks by this implementation.

## Role matrix

| Domain | Service/interface | Data ownership | Explicit denial |
|---|---|---|---|
| Agent | `submit(action)` | None of protected state | Admin, evaluator signing, direct state/key access |
| Operator | `head`, signed `admin` | Admin private key | Direct evaluator signing through service |
| Controller | Typed kernel operations, evaluator RPC | Operational DB, checkpoint DB, evidence ledger | Direct evaluator/admin private-key read |
| Source/semantic/authority/integrity evaluator (four UIDs) | Fixed predicate `probe`/`evaluate` | One private key each | Peer keys, controller DB, arbitrary method dispatch |
| Supervisor | `observe` | None | Submission and administrative changes |

## Protocol

One request and response per Unix stream connection. Both sides verify expected UID via Linux SO_PEERCRED. Four-byte big-endian length, bounded to 64 KiB, strict object JSON with duplicate-key and nonfinite rejection, bounded receive deadline. Fixed operation allowlists; failure returns BLOCKED or transport denial. The controller pins manifest and worker hash, verifies evaluator signatures and matches session, predicate, challenge, binding and manifest. Keys are never read by the controller. The trusted configuration, including endpoint UIDs, is not agent-controlled. Agent action principal is fixed by service configuration and independently evaluated by the kernel. Supervisor output is an observation and never an authorization.

## Provisioning fixture

Opt-in tests copy code to root-owned, non-group/world-writable files beneath a root-owned temporary directory. Service-private directories use 0700; key files 0600; endpoint parent directories use 0711, owned by the appropriate service. Endpoint sockets allow connection; service checks peer UID before reading. Each service is launched with numeric UID/GID, no supplementary groups, no-new-privileges and empty capability sets through `setpriv`. No system users created. Operator signing takes place under its own UID. Root test harness generates test keys, not a production key ceremony. The pinned manifest covers the original evaluator worker and public keys, not the entire loaded code/dependency closure; trusted provisioning supplies the latter assumption. Test UIDs are fixture-only; no permanent UID selection.

## Limits and obligations

- The checkpoint remains writable by the controller; independence from agent is not independence from controller. Joint rollback is unresolved. No independent anchor service or reconciliation protocol.
- Supervisor is a restricted observation client, not a separate continuously running watchdog or independent evidence verifier. A dishonest controller can misreport.
- Service code assumes trusted directory and runtime provisioning. No production deployment validation, MAC policy, seccomp, mount/network namespace, per-client quotas, or independent resource mediation. Sequential service processing permits availability attacks. Per-frame deadlines do not bound total multi-evaluator work.
- Controller can ask legitimate evaluator services to sign snapshots; authentication is not independent factual verification. Compromise of controller remains outside tested model. An evaluator compromised within its own UID can use its own key; other predicates remain separate under fixture assumptions.
- Submit is a combined begin/evaluate/commit/mock-dispatch operation; the result is not a durable client receipt. RPC loss remains ambiguous; retry may create another attempt under reusable approval. Do not retry automatically. External effects remain disabled.
- Evidence and completion are not externally verified; no claim of exactly-once external execution. Canonical schema and publication/license decisions remain unresolved.

## Next candidate

Independent checkpoint and attestation services with their own UIDs, authenticated compare-and-swap, crash-safe prepare/commit/reconcile protocol and append-only receipts. Explicitly test controller compromise assumptions and stale or jointly rolled-back state before adding external effect adapters. Consider independent supervisory observations, separate transport queues, resource quotas and client operation idempotency. Keep production locked.
