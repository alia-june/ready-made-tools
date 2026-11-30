# v0.14 regression accounting

Baseline v0.13 manifest verified before changes. 27 new tests passed in 1.187s. These include an intentional known-limit demonstration of valid-tail deletion. The retained-prefix check detects that deletion when supplied a trusted external head. Fault tests inject exceptions before/after commit, not hardware failures. The inherited test files are unchanged.

Completed suites (no skips): kernel 53, durable 25, judgment 24 (sequential rerun), verification 37, continuity 28, recovery 30, online 26 = 223; with 27 new = 250 current passing cases. The cumulative prior count is 316; new total 343 by historical accounting, not a full cumulative pass. 93 older cases not fully revalidated. A parallel regression attempt timed out in isolated/anchored/domains, and skipped competing UID fixtures in judgment/trust. The sequential judgment rerun completed; trust rerun was interrupted. Partial logs retained, not included in current passes. New class tests are in-process with trusted roles, not UID isolation. No external execution.

Raw logs: test-run-v0.14-*.txt. Prior logs retained. Known-limit tests are not prevention successes.
