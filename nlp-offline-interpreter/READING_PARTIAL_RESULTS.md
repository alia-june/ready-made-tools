# Reading a partial text analysis

Basic mode can return one useful analysis candidate and still report that it did not scan all the tokens. Readers who record only an exit code or candidate count miss that distinction.

## Compare inputs on either side of the token limit

From `nlp-offline-interpreter/`, put `src/` on the Python module path as shown in the [main walkthrough](HOW_TO.md). Using Python 3.11 or newer, save the following as `demo.py` and run `python -B demo.py`.

```python
from nlp_offline_interpreter.basic import analyze_text

for count in (256, 257):
    text = " ".join(["ink"] * count)
    result = analyze_text(text)
    args = result.candidates[0].arguments
    print(count, result.status, args["token_count"], args["truncated"])
    for region in result.unresolved:
        print(f"[{region.start},{region.end}): {region.reason}")
```

Captured output:

```text
256 parsed_single 256 False
257 partial 256 True
[1023,1027): token limit exceeded
```

The 256-word fixture fits. Adding one word causes a `partial` result while retaining the same 256-token prefix. The unresolved region starts at the end of the last retained token, so it includes the separating space as well as the unrepresented word. Offsets are zero-based Python character positions with an exclusive end, not UTF-8 byte offsets.

Check `status`, `truncated`, and `unresolved` before treating the token list as complete. The separate source-length limit rejects inputs over 4,096 characters; this example stays comfortably below it. The basic CLI can exit 0 for a partial result. Neither a complete nor a partial structural scan interprets intent, dispatches work, or grants authority.

[Return to the source kit README](README.md)
