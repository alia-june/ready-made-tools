# v0.9 regression accounting

24 new tests passed (23 portable method-level tests and one opt-in real Linux UID service integration test). 53 inherited kernel and 25 inherited durability tests passed in complete reruns. Total distinct known tests: 195 (171 inherited + 24 new); 102 current-run passes in complete suites. The remaining 93 inherited cases were not rerun in this pass; historical reports are retained. No claim of complete cumulative validation.

The v0.9 Linux integration test exercises a real service, four evaluator processes, distinct UIDs, direct controller file-access denial, signed approval, forbidden arbitrary fingerprint submission, supervisor denial, replay and evaluator termination. Portable tests cover approval and report forgery, head/action/tx binding, stale/expired approvals, exact authorization, budget, role restrictions, concurrent replay, pre/post-commit exception injection, evidence/head tamper and config substitution. The fixture uses a trusted provisioner to create operator signatures. No actual external effect, independent completion, full-store rollback or production sandbox proof.

Legacy paths preserved unchanged; their documented weaknesses remain. The new path is not an in-place integration. No power-loss or real cross-service transactional guarantees claimed.
