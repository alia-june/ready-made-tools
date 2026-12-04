# Ready-Made Mocks

[Repository home](../README.md) · [Complete documentation map](../guides/README.md)

**Compare two ways to write the same research boundary before building anything.**

This collection holds paper specifications. The [Agentic Control mock pair](agentic-control/README.md) gives reviewers a prose version and a guarded-rule logic version. Read them side by side to see whether a requirement keeps its meaning when written more formally. Neither version is an active policy, an executable gate, or evidence of runtime protection.

## What to open first

| If you want to… | Start here | Read for |
| --- | --- | --- |
| Explain a requirement to a project owner | [Prose mock](agentic-control/prose/AGENTS.md) | Who can authorize a change, what must be shown, and what happens when a prerequisite is missing |
| Check whether a requirement is explicit enough to review | [Logic mock](agentic-control/logic/AGENTS.md) | Which facts a rule needs, which conditions block it, and what the rule actually concludes |
| Confirm which versions and bytes you’re comparing | [Mock index and provenance](agentic-control/README.md) | Candidate IDs, source digests, recorded limits, and unresolved obligations |

Read these files as artifacts. Don’t put either `AGENTS.md` in an active workspace to compare it: an agent that automatically loads workspace instructions may apply it instead of treating it as review material.

## Worked paper exercise: a missing receipt

Use this fictional case to compare the two styles. It is a documentation exercise, not an assertion about a running system.

```text
Request: update a fictional local note.
Owner approval: recorded for that note.
Required evidence receipt: missing.
Question: does the stated approval alone let the review proceed?
```

In the prose version, find the sentence that says which prerequisites are required. In the logic version, find the matching guard and check whether the receipt is a separate condition. Write down what each version would require and what remains unknown. Do not treat a missing receipt as satisfied or substitute a favorable reading for a missing rule.

A useful review note looks like this:

```text
Prose reference: [section or clause]
Logic reference: [rule or predicate]
Agreement: [same result / different result / not clear]
Missing evidence: receipt
Review disposition: leave the proposal unresolved
```

If the two formulations differ, keep the disagreement in the note. Do not silently combine the mocks or treat the more formal wording as proof that the rule works.

## What this work can establish

A side-by-side reading can expose a missing condition, an ambiguous term, or a disagreement about the outcome. It cannot establish that a program enforces the condition, that evidence is independently trustworthy, or that a production gate should open. Source versions and their recorded limits remain in the [mock index](agentic-control/README.md).

[Back to Ready-Made Tools](../README.md)
