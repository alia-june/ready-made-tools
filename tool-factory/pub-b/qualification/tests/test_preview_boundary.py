"""Additional finite boundary checks. Load only pinned, reviewed modules."""
import ast, hashlib, json, sys, types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PINS={'intake-005/lexical-primitives/lexicon_core/relations.py': '105ee87eaf459f6b5573468583f37bdd317b960fe3d8d4221fe2ccd0bbb9febc', 'intake-005/grammar/grammar_parser.py': '3ed5e23d5f1bd63da854fa2fe62c25f0c0c7bff1954e1393e44b4e57920a0ca4', 'intake-005/file-cli/command_aliases.py': '7deb460f85bccebd4e29248ad9a510c92de04e2feb745c61435c9fd5e0596b80', 'intake-005/file-cli/semantic_layers.py': '2f1fa549f3b05390b2949b178a3367792570b86781b5b784b5b0db054e15b048'}
def load(name, rel):
    b=(ROOT/rel).read_bytes()
    if hashlib.sha256(b).hexdigest()!=PINS[rel]: raise RuntimeError('SOURCE_IDENTITY')
    m=types.ModuleType(name);m.__file__=str(ROOT/rel);sys.modules[name]=m
    exec(compile(ast.parse(b),m.__file__,'exec'),m.__dict__);return m
R=load('pub_b_relations','intake-005/lexical-primitives/lexicon_core/relations.py')
G=load('pub_b_grammar','intake-005/grammar/grammar_parser.py')
A=load('command_aliases','intake-005/file-cli/command_aliases.py')
J=load('semantic_layers','intake-005/file-cli/semantic_layers.py')
checks=[]
def check(name,condition):
    checks.append({'id':name,'pass':condition is True})
class Edges:
    def __init__(self,n):self.n=n;self.visits=0
    def __iter__(self):
        for _ in range(self.n):self.visits+=1;yield 'root'
for n in (0,1,20,1000,4096):
    e=Edges(n);r=R.traverse_relations('root',{'root':e},total_limit=1,per_level_limit=1)
    check('finite_scan_'+str(n),e.visits==n and not r.nodes and not r.truncated)
check('manual_grammar',G.parse('Alice runs',use_wordnet=False)['accepted'] is True)
check('wordnet_not_loaded','wordnet_lexicon' not in sys.modules)
check('word_limit',G.parse('cat '*31,use_wordnet=False)['accepted'] is False)
h=J.SessionHistory();v={'path':'one'};h.record_choice('choice','read_file',v);v['path']='two';r=h.prior_choice('choice');r[1]['path']='three'
check('history_detached',h.prior_choice('choice')==('read_file',{'path':'one'}))
print(json.dumps({'checks':len(checks),'passed':sum(c['pass'] for c in checks),'results':checks,'scope':'finite trusted fixtures; work cap NOT established'},indent=2))
sys.exit(0 if all(c['pass'] for c in checks) else 1)
