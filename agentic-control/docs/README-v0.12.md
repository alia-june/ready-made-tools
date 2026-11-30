# Agentic Control — Recovery and Continuity v0.12

Isolated development candidate. Production locked. No external execution or publication. This extends the v0.11 gate with an alternative Python RecoveryGate API. Do not use legacy adapters on its database; legacy exclusion and service deployment are not implemented. No migration provided.

Tranches 5–10: signed retirement of expired pending gate transactions, gate-generated action tickets, separately retainable offline RecoveryWitness, fault and adversarial tests, all working registers updated. Witness is not mandatory online enforcement. Retirement proves only absence of a protected mock effect in the gate ledger, not absence of external effects or reversal of an already staged judgment. See `docs/recovery-v0.12.md` for assumptions and limits.

Install requirements and run `python -m unittest discover -s tests -p test_recovery.py -v`. Two POSIX crash tests skip where fork is unavailable. Existing UID fixtures are opt-in on disposable Linux; consult historical README. 30 new and 167 inherited cases passed (197 current; 290 cumulative; 93 deferred). Known-limit tests are not prevention. See `validation/coverage-v0.12.md` and raw logs. All working registers in `records/`, historical copies in `docs/records-v0.11/`. No license selected.
