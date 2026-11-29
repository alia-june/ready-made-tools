# NLP Offline Interpreter 0.1.1rc1 — standalone source kit

A generic non-executing interpretation core and a dependency-free basic text analyzer. Basic mode proposes `text.analyze` with bounded structural/token information. It does not resolve natural-language intent, open files, dispatch commands or grant authority.

## Source-only use

Follow the [worked how-to](HOW_TO.md) for sample JSON, token/span interpretation, unavailable-integration responses and a generic-core Python example.

Python 3.11+ is required. There is no wheel, installer or distribution metadata in this kit. From this folder, expose only `src/` for the current shell session.

PowerShell:

```powershell
$env:PYTHONPATH = 'src'
python -B -m nlp_offline_interpreter --basic "Open the sample notes."
python -B -m nlp_offline_interpreter --check-integration
```

Bash:

```bash
PYTHONPATH=src python -B -m nlp_offline_interpreter --basic "Open the sample notes."
PYTHONPATH=src python -B -m nlp_offline_interpreter --check-integration
```

The phrase is data to analyze; no notes are opened. Basic results declare `authority_effect: NONE` and `execution_allowed: false`. The generic core can preserve candidates, unresolved regions and layer traces; no supported interpretation remains unresolved rather than becoming a command.

| Task | Where to start |
| --- | --- |
| Analyze text and read the response | [Basic analysis](HOW_TO.md#1-run-a-basic-analysis) and [field guide](HOW_TO.md#2-read-the-important-fields) |
| Interpret standalone exit code 4 | [Missing integration](HOW_TO.md#3-observe-missing-suite-integration) |
| Preserve a request with no supported interpretation | [Generic-core example](HOW_TO.md#4-use-the-generic-core-without-a-matching-layer) |

Basic mode analyzes structure rather than action intent. The how-to distinguishes basic results from normal suite-mode errors and shows which responses use stdout versus stderr.

## Expected integration unavailability

`integration.py` is retained unchanged because it supplies the CLI. Optional `lexicon_core.tasks`, `omni_cli` and `wordnet_lexicon` dependencies, suite schema/data and surrounding NLP projects are not shipped. In a clean standalone environment, `--check-integration` returns JSON with `available: false`, no authority/execution, and **exit code 4**. This is the expected standalone outcome. Normal suite mode is unavailable; basic mode remains usable. Ambient optional modules on a user's environment may change availability, which is why the smoke checks isolate the module path.

## Local smoke checks

```powershell
python -B smoke_check.py
```

Checks run temporary package copies without site packages or sibling source trees. They verify basic JSON output, unavailable integration, normal-mode refusal and an unresolved generic-core request. They do not qualify unbundled integration or reproduce upstream test claims.

## Source and licenses

Canonical development remains in [the upstream interpreter](https://github.com/alia-june/xOSG-prototype/tree/e1ea86c0f05359bacccbea19c8e1e140b80c0ea8/nlp-development-suite/development/nlp-offline-interpreter). [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records the actual copy pin and exact file hashes.

The five imported modules are copyright 2026 Alia June and available under [MIT](LICENSES/MIT.txt) **OR** [Apache-2.0](LICENSES/Apache-2.0.txt). [The retained upstream notice](LICENSES/NOTICE.txt) is verbatim: its historical baseline and wheel wording describe upstream history, not a wheel shipped here. The actual copy pin is `e1ea86c0f05359bacccbea19c8e1e140b80c0ea8`. Fresh README, smoke checks and source manifest use the destination repository's [MIT license](../LICENSE). No broader grant to upstream data, schemas, tests or other projects is implied.
