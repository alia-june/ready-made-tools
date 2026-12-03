# Scope and security

Use only reviewed, finite inputs in an isolated, unprivileged development environment. Contract validation is not containment; direct backend calls can bypass admission. Known exponent representation incompatibility and permissive raw fraction coercion remain. No verifier, replay, dispatcher, authentication or production authorization is provided. Fixed test runners are not sandboxes. Review dependencies independently; the pinned version is a tested dependency, not a security certification.
