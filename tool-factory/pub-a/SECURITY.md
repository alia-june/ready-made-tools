# Scope and security

Use reviewed local inputs in an isolated, unprivileged development environment. This package does not authenticate data, enforce CPU or memory limits, or isolate arbitrary code. The test runners compile fixed local sources after identity and import checks; these checks do not make a sandbox. Do not use this package as a production admission gate. See README for interface-specific limitations.
