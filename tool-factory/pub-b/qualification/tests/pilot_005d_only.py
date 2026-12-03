"""Derived fixed 005-D pilot. Original graph fixture sequence retained."""
import ast
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import sys
import types

BASE = Path(__file__).resolve().parents[2] / 'intake-005/lexical-primitives/lexicon_core'
PINS = {'relations':'4464762d2ee2a945a51cf4e7ffe157c557c0df3b'}
EXPECTED = {'relations':{'__future__','collections','dataclasses','typing'}}
# Verify every input before loading any candidate. Reviewed direct-file closure only.
parsed, identities = {}, {}
for name,pin in PINS.items():
    with (BASE / (name+'.py')).open('rb') as f:
        data = f.read(16385)
    if len(data)>16384 or hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=pin:
        raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(data)
    imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=EXPECTED[name]:
        raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree
    identities[name]={'git_blob':pin,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
pkg=types.ModuleType('fixed_lexical_pilot'); pkg.__path__=[]; sys.modules[pkg.__name__]=pkg
mods={}
for name,tree in parsed.items():
    m=types.ModuleType(pkg.__name__+'.'+name); m.__package__=pkg.__name__; sys.modules[m.__name__]=m
    exec(compile(tree,name+'.py','exec'),m.__dict__); mods[name]=m
rng=random.Random(0x005B2026)
counts={}; failures=[]; observations={}
def check(cid,group,label,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0}); c['checks']+=1
    if got==want: c['passed']+=1
    elif len(failures)<100: failures.append({'candidate':cid,'group':group,'id':label,'got':repr(got),'expected':repr(want)})
def raises(fn):
    try: fn(); return 'NO_ERROR'
    except (ValueError,TypeError) as e: return type(e).__name__
# Advance the RNG exactly as the original B and C fixture generators did.
for i in range(512):
    rows=[{'term':rng.choice(['a',' A ','b','ß','SS',' ','é','é']),'source':rng.choice(['x','y','z']),'id':j} for j in range(rng.randrange(33))]
labels={'N':'noun','PL':'plural','V':'verb','PST':'past','1':'first person','X.Y':'x y','n':'n'}
for i in range(512):
    parts=[rng.choice(list(labels)+['',' ']) for _ in range(rng.randrange(20))]
    rows=[{'lemma':rng.choice([' a ','A','a','b',' ']),'form':j} for j in range(rng.randrange(20))]
R=mods['relations'].traverse_relations
def flatten(r): return [(n.node,n.depth,n.relation,n.parent) for n in r.nodes],r.truncated
# Independent breadth layers, per-parent quota; exact-total flag reflects observed contract.
def ref_graph(adj,depth,per,total):
    seen={'0'}; layer=['0']; result=[]; trunc=False
    for d in range(1,depth+1):
        nxt=[]
        for parent in layer:
            added=0
            for target,rel in adj.get(parent,[]):
                if not target or target in seen: continue
                if added==per: trunc=True; break
                seen.add(target); nxt.append(target); result.append((target,d,rel,parent)); added+=1
                if len(result)==total: return result,True
        layer=nxt
    return result,trunc
for i in range(512):
    adj={str(j):[(str(rng.randrange(12)),rng.choice(['r','s'])) for _ in range(rng.randrange(9))] for j in range(12)}
    depth,per,total=rng.randrange(1,6),rng.randrange(1,5),rng.randrange(1,14)
    got=flatten(R('0',adj,max_depth=depth,per_level_limit=per,total_limit=total))
    check('005-D','differential',str(i),got,ref_graph(adj,depth,per,total))
    check('005-D','invariant',str(i),len({n[0] for n in got[0]})==len(got[0]) and len(got[0])<=total and all(n[1]<=depth for n in got[0]),True)
for depth in [0,6]: check('005-D','rigid','invalid depth '+str(depth),raises(lambda:R('0',{},max_depth=depth)),'ValueError')
check('005-D','rigid','invalid total',raises(lambda:R('0',{},total_limit=0)),'ValueError')
check('005-D','rigid','invalid per',raises(lambda:R('0',{},per_level_limit=0)),'ValueError')
a={'0':['a','b'],'a':['c','d'],'b':['e','f']}; result=R('0',a,per_level_limit=2)
check('005-D','boundary','per parent count',sum(n.depth==2 for n in result.nodes),4)
check('005-D','boundary','exact total truncation',R('0',{'0':['a']},total_limit=1).truncated,True)
class Edges:
    def __init__(self): self.inspected=0
    def __iter__(self):
        for _ in range(4096): self.inspected+=1; yield '0'
e=Edges(); result=R('0',{'0':e},total_limit=1,per_level_limit=1)
check('005-D','boundary','finite repeated visited edges scanned',e.inspected,4096)
check('005-D','boundary','no output from visited edges',len(result.nodes),0)
observations['005-D']={'per_level_is_per_parent':True,'exact_total_truncated':True,'finite_edges_inspected':e.inspected,'output_nodes':0,'work_limit_enforced':False}
check('005-D','negative_control','detect wrong model',sum(n.depth==2 for n in R('0',a,per_level_limit=2).nodes)!=2,True)
summary={k:{'checks':sum(g['checks'] for g in v.values()),'passed':sum(g['passed'] for g in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values()); passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'qfactory.fixed-lexical-pilots/1','python':sys.version.split()[0],'seed':'0x005B2026','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
