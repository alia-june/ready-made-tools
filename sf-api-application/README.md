# SF API Application

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

**Public research preview · P01–P05 · MIT · Production locked**

When a system reports success, what does the evidence actually prove? SF API Application uses small, synthetic models to explore three questions: can two different histories look the same, can a checkpoint record contradict itself, and can a shared ledger stay within its budget?

This is a divergent seed of **SF API Foundation**, the principal theory project under construction. The application tests ideas alongside the foundation rather than speaking for it. Neither branch automatically adopts the other’s results. The historical lineage is SF-FAMILY R14–R28.

> **Research only.** These models are not a sandbox, storage service, or access-control system. Passing a check does not authorize a real action. Independent assurance has not been established.

## Choose a starting point

| Tranche | Start here | What you can learn |
| --- | --- | --- |
| P01 | [Propositions](research/PROPOSITIONS.md), [countermodels](research/COUNTERMODELS.md), and [method](research/METHOD.md) | See the claims, the cases that challenge them, and how the fixtures were built. |
| P02 | [Synthetic Harness Toolkit](synthetic-harness-toolkit/README.md) | See how a small harness checks a report’s structure and completeness and rejects selected invalid reports. |
| P03 | [Observational Ambiguity](observational-ambiguity/README.md) | See how distinct modeled histories can produce indistinguishable evidence. |
| P04 | [Checkpoint Consistency Lab](checkpoint-consistency-lab/README.md) | Examine simulated checkpoint writes, interrupted retirement, and journal consistency. |
| P05 | [Bounded Allocation Lab](bounded-allocation-lab/README.md) | Follow budget limits, replay, and conflicting records in a model of one shared ledger. |

These are separate research modules, not stages in a deployment pipeline.

### Work through a concrete case

- [P03: One known history, one unresolved question](guides/observational-ambiguity.md)
- [P04: Read a checkpoint interrupted at its first write](guides/checkpoint-consistency.md)
- [P05: Check one ledger's arithmetic, then split it in two](guides/bounded-allocation.md)

The guides explain the examples and quote the saved results. The original module READMEs and reports remain beside the source in each tranche.

## A worked reading: two histories, one report

Suppose two different modeled histories produce the same visible report. The report alone cannot tell you which history occurred. Keep both possibilities instead of selecting the more convenient one.

```text
modeled history A --+
                    +--> same observation --> both remain possible
modeled history B --+                          no action authorized
```

This is an illustration of the P03 question, not output from a harness run.

## What the recorded checks establish

| Module | Recorded result | Limit |
| --- | --- | --- |
| P02 Harness | 21 supervisor controls and 76 example checks passed | A well-formed report can still contain false results. |
| P03 Observation | 37 checks and 10 controls in the base model; 19,957 checks in the extension | A finite catalog does not cover every possible fault. |
| P04 Checkpoint | 4,107 checks and 11 controls across 656 reachable modeled states | No physical storage or crash durability was tested. |
| P05 Allocation | 10,054 checks and 17 controls | No guarantee of conservation across independent ledgers or entitlement to real resources. |

The numbers describe recorded local checks, not independent certification. Do not add them together as a measure of system safety.

## Reproduce a local check

Start with the [P02 instructions](synthetic-harness-toolkit/README.md) for a standalone standard-library Python 3.10+ example. Read [security and scope](SECURITY.md) and [research ethics](ETHICS.md) first. Run only reviewed source under an unprivileged account in an isolated development environment. The supervisors do not safely contain untrusted programs.

## Release boundary and provenance

**Public:** P01–P05. **Withheld:** P06 witness assurance and P07 operational contracts. No private histories, donor archives, or operational implementation are included.

The public modules derive from the December 1, 2026 release candidate. Source and recorded results were retained through the public transfer; publication edits updated selected READMEs and their manifests. Per-module SHA-256 manifests identify the included bytes. They do not authenticate a witness or certify a claim. This research was AI-assisted.
