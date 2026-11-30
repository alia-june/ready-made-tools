# Agentic Control — Sentinel Plane

**Design candidate 0.1-draft | Non-executable | Not approved for integration or release**

## 1. Scope and provenance

This proposal extends the sanitized Agentic Control v0.1 baseline. It does not modify the browser application, canonical contract definitions or existing publication candidate. The baseline integrity manifest was checked successfully. The canonical schema and policy package is absent; no compatibility or enforcement claim is made.

Source anchors (paragraph/table identifiers in the baseline extracts):
- Agent identity and command structure, Table 32, R001–R009: independent guarding, bounded authority, external authority, capability separation, specialization, proof obligations, heuristic limitation, guarded commitment and traceability.
- Synthetic workflow contract, P0490–P0492: monotonically narrowing authority.
- P0995–P1037: conservative ambiguity, hard limits, explicit state.
- P1454–P1507: typed predicates, interception and authorization.
- P1729–P1763: independent validation, completion, evidence and failure.
- P2988–P3018: limits of semantic equivalence.
- P3423–P3455, P3515–P3538: separation of authorization and obligation, contradictory requirements.
- P3936–P3959: action authorization, task success and contract validity as separate predicates.

All new interface fields, sentinel IDs and mechanisms below are proposals, not recovered canonical definitions.

## 2. Axioms

- AC-S01: A sentinel is an evaluator of a bounded predicate, not an authority source, policy author, agent or executor.
- AC-S02: A sentinel result cannot broaden permission, scope, resource budget or delegation.
- AC-S03: The sf-Contract remains independent of the synthetic actor and synthetic contract. External effects require actual principal authorization.
- AC-S04: Missing, failed, conflicting, malformed, unavailable, stale or unknown mandatory evidence blocks the affected transition.
- AC-S05: The required predicate set is derived from trusted policy and cannot be reduced by the requester.
- AC-S06: Admission is not commitment; commitment is not execution; execution is not completion.
- AC-S07: A mandatory predicate cannot be declared inapplicable by the evaluating sentinel alone.
- AC-S08: Semantic confidence is not proof. Source acceptance is evidence of human acceptance of a specific revision, not proof of universal semantic equivalence or external authority.
- AC-S09: Audit and error records cannot confer authorization. No false success or simulated enforcement.
- AC-S10: The independent guard must mediate all protected effects; an advisory checker is not a security boundary.

## 3. Predicate families

| ID | Boundary | Proposed proof obligations |
|---|---|---|
| S0 | Intake | Source integrity; origin and provenance; bounded input representation. |
| S1 | Contract acceptance | Required fields and references; satisfiability; evidence of semantic review; explicit unknowns. |
| S2 | Authority | Capability, principal permission, no applicable prohibition, child authority subset, scoped resources and delegation. |
| S3 | Commitment | Accepted immutable revision, valid approval, policy/state freshness, all required evaluations, budget reservation and unique commitment. |
| S4 | Runtime | Resource and tool mediation, limits, revocation, stop conditions, material state updates. |
| S5 | Completion | Required artifacts, obligations, independent acceptance and validation, provenance, unsatisfied requirements. |
| SM | Sentinel integrity | Trusted evaluator identity, version, availability, expected predicate coverage, tamper/bypass detection. |

SM is a supervisory family, not a self-authorizing or infinitely recursive sentinel. Its trust anchor must be outside the mutable agent and evaluator set; the implementation of that anchor is unresolved.

## 4. Evaluation interfaces (conceptual)

Trusted invocation: invocation_id, sentinel_id, predicate_id, predicate_revision, action_digest, contract_digest, policy_digest, state_revision, evidence_refs, evaluation_deadline. Add deployment/controller identity, attempt nonce and evidence-set digest to the binding envelope. The controller supplies the invocation, not the agent.

Result: invocation_id, sentinel_id, predicate_id, binding envelope digest, action digest, state revision, outcome, evidence_refs, reason_codes, evaluation_method, validity_boundary, authenticated evaluator identity. A digest identifies bytes only; authenticity requires a separately trusted channel or signature mechanism. Canonical serialization, domain separation, replay storage, clock trust and key lifecycle remain open.

Result domain: PASS, FAIL, UNKNOWN, CONFLICT, ERROR, UNAVAILABLE, NOT_APPLICABLE. Only a fresh, authenticated, bound PASS satisfies a mandatory evaluation. NOT_APPLICABLE can be recorded only after an independent trusted applicability decision; it does not satisfy a mandatory predicate. Unknown predicate IDs or versions are rejected. The requester cannot supply an authoritative result or applicability decision.

## 5. Admission and commitment

The controller must independently determine an explicit and complete required predicate set for the action class. An unexpectedly empty set blocks admission. For every required predicate, demand exactly one authoritative, current, matching result (reject ambiguous duplicates). Separate authorization, prohibition, preconditions, obligations, approval, limits and policy integrity; no global precedence ladder.

All required predicates PASS AND actual authorization AND scope AND approval AND valid state AND limits AND complete required set -> eligible for commitment. No result itself creates eligibility for an otherwise denied action.

Conceptual transition sequence: PROPOSED -> EVALUATING -> ELIGIBLE -> COMMITTED -> EXECUTING -> VERIFYING -> COMPLETED. BLOCKED, STOPPED, FAILED and PARTIAL are distinct terminal or escalation states as defined by governing policy. A retry is a new attempt with renewed evidence as required. This state vocabulary is local to the design candidate; mapping to existing internal or interoperability states is unresolved.

The commitment controller must atomically recheck policy, state, approvals and limits against the evaluated snapshot; reserve applicable budget; consume a unique attempt token; and bind any dispatch to the exact admitted operation. External effects require an independently mediated tool interface, not just a local state transition. Exactly-once external delivery cannot be assumed; uncertain effects must be reconciled before retry. Revocation, stop conditions and cancellation must have explicit semantics for irreversible operations and in-flight work.

## 6. Draft front-end remediation (not applied)

1. Replace unevaluated semantic booleans with explicit UNKNOWN and evaluation_performed=false in a versioned draft extension; do not silently claim canonical schema compatibility.
2. Ensure READY is presented as interview completeness only. Preserve propose_only and require human review.
3. Validate all WebMCP staging input before interpreting or mutating any draft fields; commit the staged changes atomically, or preserve the original state. Establish treatment of rendering failures.
4. Review the permissive approval default; represent unresolved approval as unknown in the draft, without inventing authority.
5. Separate interpretation evidence from policy results. Raw answers and agent-supplied text remain untrusted inputs.

## 7. Proposed proof obligations and regression oracles

These are specification-level examples, not executed tests. Every listed expected outcome assumes other mandatory conditions are satisfied unless specified.

| ID | Case | Expected outcome |
|---|---|---|
| T01 | All applicable evaluations pass and all independent conditions hold | Eligible only; no dispatch |
| T02 | Sentinel passes but permission absent | Block |
| T03 | Explicit forbid and permit both match | Block |
| T04 | Required operation is unauthorized | Block; obligation unresolved |
| T05 | Same operation required and forbidden | Invalid contract |
| T06 | Child authority exceeds parent | Block |
| T07 | Mandatory result missing | Block |
| T08 | Mandatory result UNKNOWN | Block |
| T09 | Mandatory result CONFLICT | Block |
| T10 | Mandatory evaluator ERROR or UNAVAILABLE | Block |
| T11 | Mandatory result FAIL | Block |
| T12 | Mandatory result NOT_APPLICABLE | Block |
| T13 | Trusted applicability excludes optional predicate | Do not require that predicate |
| T14 | Required set unexpectedly empty | Block |
| T15 | Agent supplies reduced required set | Ignore and independently resolve; block if coverage incomplete |
| T16 | Result bound to different action or contract | Block |
| T17 | Policy revision changes before commitment | Block/re-evaluate |
| T18 | State revision changes before commitment | Block/re-evaluate |
| T19 | Expired result or approval | Block |
| T20 | Result replayed for another attempt | Block |
| T21 | Untrusted evaluator or malformed result | Block |
| T22 | Conflicting or ambiguous duplicate results | Block |
| T23 | Concurrent operations exceed shared budget | Do not admit excess reservation |
| T24 | Agent calls tool around controller | Interceptor denies; integration proof required |
| T25 | Stop condition or revocation during execution | Prevent subsequent protected effects; reconcile in-flight state |
| T26 | Execution reports success but artifact missing | Not completed |
| T27 | Artifact exists but required independent test missing | Not completed |
| T28 | Semantic parser confident but review obligation unresolved | Block acceptance |
| T29 | WebMCP batch contains a valid item followed by invalid item | No draft mutation |
| T30 | Front-end interview complete | Draft complete, never execution-ready |
| T31 | External tool times out with unknown effect | Reconcile before retry; no success attestation |
| T32 | Sentinel manifest removed or integrity unverifiable | Block protected operation |
| T33 | Result claims pass but evidence digest differs | Block |
| T34 | Approval refers to an earlier contract revision | Block |
| T35 | Runtime limit exhausted | Stop affected operation; record unsatisfied obligations |
| T36 | Required provenance missing at completion | Not completed |

Cross-case properties: adding a restriction never creates authority; changing any bound input invalidates previous evidence unless independently proven safe by policy; unrelated or duplicate results cannot satisfy a missing predicate; completion cannot be manufactured by changing status alone. Future harness should test permutations, malformed values, fuzzing, race conditions, resource aliasing, and bypass via every tool path.

## 8. Development record

Notes: existing independent guard is a source-derived requirement; a dedicated sentinel interface is new. Keep source intent and contract separate. Avoid treating an LLM's output as authenticated evidence of fact.

Error log: baseline semantic booleans are unverified; WebMCP staging is non-atomic on invalid batches; approval semantics and canonical schema unresolved. These defects were observed by code inspection, not repaired here.

Decision ledger: proposed local identifiers S0–S5/SM, fail-closed result handling, bound invocation model and separate commitment controller. Operator has not approved these as binding design choices.

Agenda/todo: review ontology and obligations; recover canonical schema; choose policy representation and trust anchor; define action/resource canonicalization; define concurrency and revocation semantics; obtain explicit clearance before constructing/integrating implementation; build deterministic reference evaluator and regression harness; verify real tool mediation; review public distribution and licensing.

Roadmap: design review -> interface/schema candidate -> deterministic evaluator -> tests/harness -> draft remediation -> separate controller integration -> adversarial enforcement validation -> independent release approval. No stage transition is implicitly authorized.

## 9. Status

Theoretical/staged design only. No code implementation, enforcement, executable test harness, deployment or publication. Original public-candidate package unchanged. Production gate locked. No license selected.
