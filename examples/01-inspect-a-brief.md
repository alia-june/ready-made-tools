# 1. Compare briefs without inventing their intent

Suppose you are reviewing two versions of a release-note brief. Before asking whether the requested work changed, establish which text you actually analyzed and where the observed tokens occur.

From the repository root, in PowerShell:

```powershell
Set-Location .\nlp-offline-interpreter
$env:PYTHONPATH = 'src'
$first = python -B -m nlp_offline_interpreter --basic "Draft a release note; do not publish it." | ConvertFrom-Json
$second = python -B -m nlp_offline_interpreter --basic "Draft a release note; do not send it." | ConvertFrom-Json
$first.candidates[0].arguments.tokens | Format-Table text, start, end, kind
$first.source_sha256
$second.source_sha256
$first.authority_effect
$first.execution_allowed
```

The first text has **40 characters and 10 tokens**. The word `publish` and the word `send` yield different text and therefore different source hashes. The analyzer reports token ranges; offsets start at zero and the end is exclusive. Each token's text must equal the corresponding source substring.

Both responses still carry `authority_effect: NONE` and `execution_allowed: false`. Basic analysis proposes `text.analyze`; it does not classify either sentence as an approved publication action, infer the meaning of negation, or decide whether the briefs are semantically equivalent.

**Useful result:** attach the original text, source hash and selected spans to a review record so another person can identify the exact brief you inspected. Let the reviewer make the meaning/adoption decision. A hash identifies text bytes; it does not prove who wrote or approved them.

The [fixed verifier](verify_examples.py) checks both basic results, verifies token substrings and source hashes, and checks the absence of authority/execution permission. [Next: preserve an unsupported request](02-preserve-uncertainty.md).
