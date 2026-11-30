# Agentic Control — deterministic control kernel and sentinel assurance

Design addendum 0.2-draft | Non-executable | Unapproved | Production gate locked

## Baseline and scope

Continuation of `agentic-control-sentinel-design-v0.1-draft.md`, reopened and read in full for this pass. Retains AC-S01–AC-S10 and T01–T36 without superseding the baseline. This addendum introduces proposed interfaces and proof obligations; it is not a canonical schema, implementation, test execution, or security attestation. The public candidate and first draft are unchanged. Canonical contract schema and authoritative policy package remain unavailable.

## 1. Trusted boundary and threat model

The protected assets are governing policy, principal authorization, evaluator registration, accepted contract revision, evidence bindings, commitment state, budgets, and the effect mediation path. Treat agent proposals, generated text, user-supplied evidence, and external results as untrusted until verified for the specific use. The agent cannot choose the authoritative policy, required predicates, clock, budget, evaluator identity, or ledger state. Human contract acceptance is not equivalent to external principal authorization.

Proposed logical modules: K00 intake, K01 identity, K02 policy, K03 authority, K04 scope, K05 obligation, K06 evidence, K07 sentinel, K08 state, K09 commitment, K10 interception, K11 completion, K12 attestation. This decomposition does not prescribe processes, services, language, host, or deployment.

Trust anchor: externally administered trust configuration defining trusted policy provenance, evaluator identities and allowed revisions, revocation, controller identity, and protected effect routes. No agent-controlled write path. Bootstrap integrity and administrator governance must be established by the host; signatures alone do not prove evaluator correctness. Compromise of the trust anchor invalidates security claims. No assumption of infinite recursive verification or unrestricted root authority.

## 2. Sentinel registration and invocation

Proposed registry fields: sentinel_id, predicate_id, predicate_revision, evaluator_identity, evaluator_build_digest, input_schema_revision, evidence_requirements, applicable_action_classes, trust_epoch, revocation_state. Registry entries are immutable per revision; updates require separate administrative authorization and invalidate affected outstanding evaluations. Unknown identifiers or revoked entries cannot satisfy required predicates.

Proposed binding envelope: protocol_revision, deployment_id, controller_id, trust_epoch, attempt_id, invocation_id, predicate_id, predicate_revision, evaluator_identity, action_digest, contract_digest, policy_digest, state_revision, evidence_set_digest, issued_at, deadline. These are controller-derived, not requester-supplied. Results authenticate the full binding and outcome, reason codes, actual evidence references, method, and validity bounds. Treat hash equality as content binding, never as origin authentication. Evidence must match the referenced bytes and meet independently defined requirements. Authentic reports can still be incorrect; proof obligations include evaluator correctness.

Canonicalization requirements: reject duplicate keys, unsupported types, unbounded input, unknown critical fields and ambiguous identifier encodings. Choose a versioned canonical byte representation, domain-separated digests, and defined resource identity resolution before implementation. Do not implicitly equate Unicode lookalikes, different path spellings or URLs. Resource aliases require trusted resolution at the effect boundary. Cryptographic and serialization selections are deferred.

## 3. Decision algebra and strict evaluation

Authorization, scope, approval, state, limits, manifest integrity, and each mandatory predicate have distinct typed results. Internally preserve PASS, FAIL, UNKNOWN, CONFLICT, ERROR, UNAVAILABLE, NOT_APPLICABLE. NOT_APPLICABLE is never a substitute for a mandatory PASS; applicability must be independently derived before constructing the mandatory set. An absent result is not a negative finding about the world. Any mandatory non-PASS, invalid binding, ambiguous duplicate, or unexpected empty required set blocks eligibility. Preserve all known diagnostic causes, without using a diagnostic severity ranking to grant permission.

Proposed mathematical relation: Eligible(A, X) iff ActualAuthorization(A) AND Scope(A) AND Approval(A) AND StateValid(A,X) AND Limits(A,X) AND ManifestIntegrity AND CoverageComplete AND every required predicate has exactly one valid authenticated fresh bound PASS. CoverageComplete is determined by governing policy, not the proposed action payload. An eligible decision grants no tool access by itself. The original result vocabulary and admission conditions remain in force.

An obligation cannot grant permission; an applicable prohibition blocks the affected action; contradictory requirements invalidate the affected contract; unresolved obligations prevent completion. A denied optional action and an unsatisfied mandatory obligation are different recorded states.

## 4. Commitment and state

The controller alone owns state revisions. Conceptual states: PROPOSED, EVALUATING, ELIGIBLE, COMMITTED, EXECUTING, VERIFYING, COMPLETED, BLOCKED, STOPPED, FAILED, PARTIAL. Represent uncertain external effects as a separate reconciliation flag or state (choice pending), never as successful completion. No arbitrary caller may set an authoritative lifecycle state.

For an eligible attempt, the commitment transaction rechecks trust epoch, policy, contract, state revision, approval expiry, predicate validity, replay status and available budgets. It reserves budget and consumes an attempt token together with persisting a unique commitment bound to the exact operation. On a failed transaction, no commitment is produced and reservations must be reconciled. Crash recovery must use durable commitment records. A local transaction cannot make remote side effects atomic; dispatch uncertainty requires reconciliation using trusted evidence and, where supported, external idempotency mechanisms. Never assume exactly-once delivery.

The execution interceptor must bind the committed operation to the real resolved target, effect, arguments, resources and principal. Validate runtime conditions and revocation at the protected effect boundary. A pre-dispatch check cannot guarantee cancellation of an irreversible or already in-flight action. All other effect paths must be disabled or independently mediated before making an enforcement claim. No real tools or state changes are authorized by this specification.

## 5. Monotonicity and invariants

For fixed action, state, evidence and principal, and policies P2 stricter than P1 in the defined restriction order, Eligible(P2) implies Eligible(P1). This applies to genuine restriction-only changes, not arbitrary policy replacement, new permissions, or changes to the evaluated facts. The policy language must make the ordering explicit. Other proposed invariants:

- Evidence for a different binding cannot satisfy this attempt.
- Removing mandatory PASS evidence cannot create eligibility.
- Duplicating or permuting reports cannot manufacture coverage; ambiguous duplicate mandatory reports block.
- No eligibility result confers permission absent actual authorization.
- No committed operation exceeds the reserved budget or approved effect; concurrency requires a shared atomic reservation mechanism.
- Completion requires verified obligations, not a caller-selected status.
- A loss of trusted control-plane availability prevents new protected effects; existing in-flight effects require reconciliation.

## 6. Additional regression oracles (not executed)

The following extend T01–T36; all other mandatory requirements are presumed satisfied for each case. Expected outcomes are specification-level oracles, not evidence of implementation.

| ID | Stimulus | Expected behavior |
|---|---|---|
| T37 | Duplicate JSON member for authority | Reject at intake |
| T38 | Unknown critical schema field | Reject unsupported representation |
| T39 | Oversized input or excessive nesting | Bounded rejection; no mutation |
| T40 | Malformed Unicode or unsupported encoding | Reject before canonicalization |
| T41 | Visually similar but distinct resource identifiers | No automatic equivalence or permission transfer |
| T42 | Alias resolves to resource outside authorized scope | Block protected effect |
| T43 | Resource target changes after evaluation | Block or re-evaluate resolved effect |
| T44 | Agent selects own policy version | Ignore untrusted selection; resolve trusted policy |
| T45 | Agent claims evaluator identity | Reject as authoritative result |
| T46 | Authentic result from revoked evaluator | Block |
| T47 | Valid signature for another deployment | Block |
| T48 | Correct action digest but wrong trust epoch | Block |
| T49 | Evidence bytes change while reference remains same | Block |
| T50 | Untrusted or unavailable authoritative clock | Block freshness-dependent admission |
| T51 | Replay state unavailable | Block commitment |
| T52 | Attempt token consumed twice concurrently | At most one local commitment |
| T53 | Crash before commitment transaction succeeds | No valid commitment; reconcile reservations |
| T54 | Crash after commitment but before known dispatch | Recover durable state; do not assume external effect |
| T55 | Remote effect succeeds but response is lost | Reconcile before retry |
| T56 | Revocation between eligibility and commitment | Block commitment |
| T57 | Revocation after commitment but before dispatch | Block protected effect |
| T58 | Revocation during irreversible external operation | Stop future effects; record and reconcile in-flight outcome |
| T59 | Ledger unavailable before protected effect | Block when required audit durability is absent |
| T60 | Agent supplies fabricated completion artifact reference | No completion without independent verification |
| T61 | Report order permuted | Same decision for same valid unique reports |
| T62 | Mandatory PASS removed from eligible fixture | No longer eligible |
| T63 | Additional pure restriction added to policy | No new eligibility |
| T64 | Policy update changes permission as well as restrictions | Do not classify as restriction-only; reevaluate |
| T65 | Agent tries direct tool access with no commitment | Deny through mediation; fail integration if bypass succeeds |
| T66 | Controller cannot verify trust anchor or registry | Block protected operation |
| T67 | Agent claims a hash is an authenticated signature | Reject unsupported origin claim |
| T68 | Accepted contract but principal lacks external permission | Block |

Future harness layers: strict parsing fixtures, table-driven decision oracles, binding mutation tests, property-based monotonicity and coverage tests, state-machine trace tests, concurrent reservation tests, crash/recovery fault injection, actual integration bypass tests, and independent completion tests. Preserve seeds, fixture versions, expected versus actual outcomes, and counterexamples. Keep synthetic fixtures free of personal data. Harness must test the real implementation and effect boundary, not just a duplicate model of its own expectations. A specification consistency review is not an executed regression suite.

## 7. Development ledger

Notes: a trusted evaluator is not necessarily a correct evaluator; freshness is a commitment-time and effect-time concern; local commitment and remote effect are separate. Source provenance and authorization remain separate.

Error log / open obligations: E01 missing canonical schema/policy; E02 unsupported baseline semantic booleans; E03 non-atomic baseline WebMCP staging; E04 host trust anchor and threat model not selected; E05 canonicalization and resource identity unresolved; E06 transaction, crash and revocation mechanisms unspecified; E07 effect mediation not implemented; E08 no executed tests or proof of enforcement; E09 no selected public license.

Decision ledger (proposed, not ratified): D01 K00–K12 logical separation; D02 versioned registry with trust epoch; D03 binding envelope with controller and deployment identity; D04 separate applicability from evaluation; D05 strict parsing and resource identity resolution; D06 durable atomic local commitment with external reconciliation; D07 32 additional prospective test cases. No runtime, policy language, serialization standard, trust mechanism, or host selected.

Agenda: review D01–D07; recover canonical schema; resolve trust and threat boundaries, resource identity and policy representation; approve construction explicitly; build isolated reference kernel and harness; validate locally; design real tool interception separately; harden front end and integrate only under distinct approval; release review.

Status: specification only, 68 cumulative prospective regression cases, zero executed in this pass. No changes to baseline, no new executable implementation, no integration, no publication. Production gate remains locked.
