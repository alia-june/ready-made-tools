"""Fixed manual grammar pilot; no WordNet or CLI invocation."""
import ast
import hashlib
import json
from pathlib import Path
import random
import sys
import types

PIN = 'bfcbddd8014bcf98d28a34c9ba67f68c9fc8c66c'
PATH = Path(__file__).resolve().parents[2] / 'intake-005/grammar/grammar_parser.py'
with PATH.open('rb') as f:
    source = f.read(16385)
if len(source)>16384 or hashlib.sha1(f'blob {len(source)}\0'.encode()+source).hexdigest()!=PIN:
    raise SystemExit('HOLD: SOURCE_IDENTITY')
tree=ast.parse(source)
imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
if imports!={'__future__','argparse','dataclasses','functools','json','re','pathlib','typing','wordnet_lexicon'}:
    raise SystemExit('HOLD: IMPORT_PROFILE')
module=types.ModuleType('fixed_grammar_manual');sys.modules[module.__name__]=module
exec(compile(tree,str(PATH),'exec'),module.__dict__)
parse=lambda s:module.parse(s,use_wordnet=False,include_senses=False)
# Independent bottom-up chart counting, with fixture-only manual vocabulary.
CAT={'the':'DET','a':'DET','old':'ADJ','red':'ADJ','cat':'N','dog':'N','park':'N','telescope':'N','she':'PRON','alice':'PROPN','runs':'IV','walks':'IV','saw':'TV','likes':'TV','in':'P','with':'P'}
def count_trees(words):
    c=[CAT.get(w.casefold(),'UNKNOWN') for w in words]; n=len(c); d={}
    def get(k,i,j):return d.get((k,i,j),0)
    for length in range(1,n+1):
        for i in range(n-length+1):
            j=i+length; frag=c[i:j]; middle=frag[:-1]
            bare= int(frag in [['PRON'],['PROPN']] or (frag[-1]=='N' and all(x=='ADJ' for x in (middle[1:] if middle and middle[0]=='DET' else middle))))
            d['NP',i,j]=bare+sum(get('NP',i,k)*get('PP',k,j) for k in range(i+1,j))
            d['PP',i,j]=get('NP',i+1,j) if c[i]=='P' and length>1 else 0
            d['VP',i,j]=int(frag==['IV'])+(get('NP',i+1,j) if c[i]=='TV' and length>1 else 0)+sum(get('VP',i,k)*get('PP',k,j) for k in range(i+1,j))
    return sum(get('NP',0,k)*get('VP',k,n) for k in range(1,n))
def leaves(t,s):
    if 'text' in t:
        assert s[t['start']:t['end']]==t['text']
        return [(t['start'],t['end'],t['text'])]
    ch=t['children'];assert ch and t['start']==ch[0]['start'] and t['end']==ch[-1]['end']
    return [a for x in ch for a in leaves(x,s)]
counts={};failures=[]
def check(g,label,got,want):
    c=counts.setdefault(g,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    elif len(failures)<100:failures.append({'group':g,'id':label,'got':repr(got)[:300],'expected':repr(want)[:300]})
fixtures=[('Alice runs.',True),('She saw the old dog!',True),('the cat runs with the dog',True),('Alice saw the dog with the telescope',True),('',False),('Alice, runs',False),('Alice runs??',False),('Alice blarg',False),('runs Alice',False),('Alice saw',False),('Alice runs dog',False),('the old red cat walks',True),('she run',True),('she runs\n',True)]
for i,(s,want) in enumerate(fixtures):check('rigid',str(i),parse(s)['accepted'],want)
check('rigid','ambiguity',len(parse('Alice saw the dog with the telescope')['trees']),2)
check('rigid','unknown',parse('Alice blarg blarg')['unknown_words'],['blarg'])
try:module.parse('Alice runs',include_senses=True,use_wordnet=False); got='NO_ERROR'
except ValueError:got='ValueError'
check('rigid','senses without WordNet',got,'ValueError')
rng=random.Random(0x005F2026)
for i in range(768):
    if i<384:words=[rng.choice(list(CAT)) for _ in range(rng.randrange(1,13))]
    else:
        words=rng.choice([['alice'],['she'],['the','old','cat']])+rng.choice([['runs'],['walks'],['saw','the','dog'],['likes','alice']])
        for _ in range(rng.randrange(3)):words+=rng.choice([['with','the','telescope'],['in','the','park'],['with','alice']])
    s=' '.join(words);expected=count_trees(words);out=parse(s)
    check('differential',str(i),len(out['trees']),expected)
    check('acceptance',str(i),out['accepted'],expected>0)
    alt='  '+' \t '.join(w.upper() for w in words)+'!'
    check('metamorphic',str(i),len(parse(alt)['trees']),len(out['trees']))
    ok=True
    try:
        token_spans=[(t['start'],t['end'],t['text']) for t in out['tokens']]
        ok=all(leaves(t,s)==token_spans for t in out['trees'])
    except (AssertionError,KeyError):ok=False
    check('span',str(i),ok,True)
# Bounds and witnessed partial-state truncation. Count only, not exhaustive enumeration.
obs=[]
for k in range(1,10):
    words=['alice','saw','the','dog']+['with','the','cat']*k
    if len(words)>30:break
    s=' '.join(words);out=parse(s);n=count_trees(words)
    obs.append({'words':len(words),'expected_tree_count':n,'returned':len(out['trees']),'accepted':out['accepted'],'truncated':out.get('truncated',False)})
    check('bounded','tree cap '+str(k),len(out['trees'])<=128,True)
    check('completeness','declared tree count and truncation '+str(k),(len(out['trees']),out.get('truncated',False)),(min(n,128),n>128))
check('bounded','31 words',parse('cat '*31)['accepted'],False)
check('bounded','30 words error not word limit','30-word limit' in parse('cat '*30).get('error',''),False)
check('bounded','31 words error','30-word limit' in parse('cat '*31).get('error',''),True)
check('bounded','word limit after tokenization',len(parse('cat '*4096)['tokens']),4096)
assert 'wordnet_lexicon' not in sys.modules
checks=sum(x['checks'] for x in counts.values());passed=sum(x['passed'] for x in counts.values())
print(json.dumps({'schema':'qfactory.manual-grammar-pilot/1','candidate':'005-F','profile':'MANUAL_VOCABULARY_ONLY','source_blob':PIN,'source_sha256':hashlib.sha256(source).hexdigest(),'python':sys.version.split()[0],'seed':'0x005F2026','counts':counts,'checks':checks,'passed':passed,'failures':failures,'bounded_observations':obs,'wordnet':'NOT_RUN','promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
