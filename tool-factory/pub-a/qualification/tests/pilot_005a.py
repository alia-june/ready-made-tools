"""Fixed 005-A qualification pilot; trusted checkout, no generic dispatch."""
import ast
import hashlib
import json
from pathlib import Path
import random
import sys

PIN = '11b73f6001d1ed73bb2938ac02dd9c5d12bc52ee'
REL = 'intake-005/lexical-primitives/lexicon_core/normalize.py'
ROOT = Path(__file__).resolve().parents[2]
path = ROOT / REL
with path.open('rb') as stream:
    source = stream.read(16385)
if len(source) > 16384 or hashlib.sha1(f'blob {len(source)}\0'.encode() + source).hexdigest() != PIN:
    raise SystemExit('HOLD: SOURCE_IDENTITY')
# Fixed digest binds the manually reviewed source. AST check is a secondary guard,
# not a Python sandbox. No package __init__, external dependency or CLI is loaded.
tree = ast.parse(source, filename=REL)
imports = [(n.module, [a.name for a in n.names]) if isinstance(n, ast.ImportFrom)
           else (None, [a.name for a in n.names]) for n in ast.walk(tree)
           if isinstance(n, (ast.Import, ast.ImportFrom))]
if imports != [('__future__', ['annotations']), (None, ['re'])]:
    raise SystemExit('HOLD: IMPORT_PROFILE')
ns = {'__name__': 'qualification_fixture_005a'}
exec(compile(tree, REL, 'exec'), ns)
normalize, root, tokens = (ns[n] for n in ('normalize_text', 'root_token', 'token_set'))

STOP = set('a an and are as at be by for from in into is it of on or that the their this to was with'.split())
SUFFIX = ('ingly', 'edly', 'ing', 'ed', 'es', 's')
LETTERS = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'

def ref_normalize(s):
    out = []
    gap = False
    for c in s.casefold():
        if c.isspace():
            gap = bool(out)
        else:
            if gap:
                out.append(' ')
                gap = False
            out.append(c)
    return ''.join(out)

def ref_root_ascii(s):
    # Independent suffix selection for ASCII fixtures, including regex $ before final LF.
    tail = '\n' if s.endswith('\n') else ''
    base = s[:-1] if tail else s
    for suffix in SUFFIX:
        if base.lower().endswith(suffix):
            return base[:-len(suffix)] + tail
    return s

def ref_tokens(s, remove, roots):
    out = set()
    i = 0
    while i < len(s):
        if s[i] not in LETTERS:
            i += 1
            continue
        end = i + 1
        while end < len(s) and s[end] in LETTERS + "'-":
            end += 1
        if end - i >= 3:
            out.add(s[i:end].lower())
        i = end
    if remove:
        out -= STOP
    if roots:
        out = {ref_root_ascii(t) for t in out}
    return out

counts, failures, vectors = {}, [], []
def check(group, label, got, expected):
    stat = counts.setdefault(group, {'checks': 0, 'passed': 0})
    stat['checks'] += 1
    if type(got) is type(expected) and got == expected:
        stat['passed'] += 1
    elif len(failures) < 100:
        failures.append({'group': group, 'id': label, 'got': repr(got), 'expected': repr(expected)})

norm_cases = [('', ''), ('  A\tB\n ', 'a b'), ('Straße', 'strasse'), ('İ', 'i\u0307'), ('\u00a0A\u2003B\u3000', 'a b'), ('e\u0301', 'e\u0301'), ('\u200bA', '\u200ba'), ('\x00A', '\x00a')]
root_cases = [('RUNNING', 'RUNN'), ('ingly', ''), ('ties', 'ti'), ('cats\n', 'cat\n'), ('cats\r\n', 'cats\r\n'), ('walkedly', 'walk'), ('BUS', 'BU'), ('ſ', ''), ('İNG', '')]
token_cases = [('', True, False, set()), ('The cats and dogs', True, False, {'cats','dogs'}), ('The cats and dogs', False, False, {'the','cats','and','dogs'}), ('ing edly', True, True, {''}), ('a-- b\'\' --abc', False, False, {'a--',"b''",'abc'}), ('café naïve Straße', False, False, {'caf','stra'}), ('the the THE', False, False, {'the'}), ('a ab abc', True, False, {'abc'}), ('walked walking walks', True, True, {'walk'}), ('thees', True, True, {'the'})]
for i,(s,want) in enumerate(norm_cases):
    check('rigid',f'n{i}',normalize(s),want)
for i,(s,want) in enumerate(root_cases):
    check('rigid',f'r{i}',root(s),want)
for i,(s,remove,roots,want) in enumerate(token_cases):
    check('rigid',f't{i}',tokens(s,remove_stopwords=remove,roots=roots),want)

rng = random.Random(0x005A2026)
alphabet = LETTERS + "'-0129 ,.!\t\n\r\u00a0éßİſ中🙂\u0301"
for i in range(1024):
    s = ''.join(rng.choice(alphabet) for _ in range(rng.randrange(129)))
    check('differential',f'normalize-{i}',normalize(s),ref_normalize(s))
    check('metamorphic',f'idempotent-{i}',normalize(normalize(s)),normalize(s))
    a = ''.join(rng.choice(LETTERS) for _ in range(rng.randrange(16))) + rng.choice(SUFFIX+('', 'xyz'))
    check('differential',f'root-{i}',root(a),ref_root_ascii(a))
    for remove in (False, True):
        for roots in (False, True):
            expected = ref_tokens(s,remove,roots)
            check('differential',f'tokens-{i}-{remove}-{roots}',tokens(s,remove_stopwords=remove,roots=roots),expected)
    check('metamorphic',f'stopword-subset-{i}',tokens(s) <= tokens(s,remove_stopwords=False),True)

for i,s in enumerate(['a'*65536, 'cat '*16384, '中'*65536, ('a--  \t')*8192]):
    check('bounded_torture',f'n{i}',normalize(s),ref_normalize(s))
    check('bounded_torture',f't{i}',tokens(s,roots=True),ref_tokens(s,True,True))

# Negative controls are intentionally incorrect stand-ins, not source mutations.
controls = {
    'lower_not_casefold': any(s.lower().strip() != e for s,e in norm_cases),
    'no_suffix_reduction': any(s != e for s,e in root_cases),
    'no_stopword_filter': any(ref_tokens(s,False,r) != e for s,rm,r,e in token_cases if rm),
    'discard_empty_root': any((ref_tokens(s,rm,r)-{''}) != e for s,rm,r,e in token_cases if r),
    'remove_stopwords_after_root': any((ref_tokens(s,False,True)-STOP) != e for s,rm,r,e in token_cases if rm and r),
}
for name,killed in controls.items():
    check('negative_control',name,killed,True)
# Out-of-contract observations are not treated as qualification failures.
observations = {'normalize_none': normalize(None), 'normalize_false': normalize(False),
                'empty_root': sorted(tokens('ing',roots=True)),
                'punctuation_tokens': sorted(tokens("a-- b''",remove_stopwords=False)),
                'ascii_only_example': sorted(tokens('café naïve Straße',remove_stopwords=False)),
                'stopword_after_root': sorted(tokens('thees',roots=True))}
checks = sum(c['checks'] for c in counts.values())
passed = sum(c['passed'] for c in counts.values())
print(json.dumps({'schema':'qfactory.pilot/1','candidate':'005-A','source_git_blob':PIN,
                  'source_sha256':hashlib.sha256(source).hexdigest(),'python':sys.version.split()[0],
                  'unicode_version':__import__('unicodedata').unidata_version,
                  'seed':'0x005A2026','counts':counts,'checks':checks,'passed':passed,
                  'failures':failures,'negative_controls':controls,'observations':observations,
                  'scope':'three functions; bounded string fixtures; ASCII suffix differential domain',
                  'execution':'FIXED_PILOT_ONLY','qualification':'SCOPED_TEST_EVIDENCE_ONLY',
                  'promotion':'HOLD'},ensure_ascii=True,indent=2))
raise SystemExit(0 if checks == passed else 1)
