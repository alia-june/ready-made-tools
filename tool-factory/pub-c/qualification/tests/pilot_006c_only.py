"""Fixed interval pilot (PUB-C); no engine/provider dispatch."""
import ast
from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction as Q
import hashlib
import importlib.metadata as metadata
import itertools
import json
import math
from pathlib import Path
import random
import sys
import types

ROOT=Path(__file__).resolve().parents[2]/'intake-006/source/src/xosg_math_sc0'
PINS={
 'interval':('d69861bd53a6adebaf6050987eb344839bb07523',{'__future__','dataclasses','fractions','typing','math','mpmath.libmp','mpmath.libmp.libmpi'})}
parsed={};identities={}
for name,(pin,expected) in PINS.items():
    path=ROOT/(name.replace('.','/')+'.py')
    with path.open('rb') as f:raw=f.read(32769)
    if len(raw)>32768 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(raw);imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=expected:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree;identities[name]={'git_blob':pin,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
for name in ['fixed_math','fixed_math.backends']:
    m=types.ModuleType(name);m.__path__=[];sys.modules[name]=m
mods={}
for name,tree in parsed.items():
    fullname='fixed_math.'+name;m=types.ModuleType(fullname);m.__package__=fullname.rpartition('.')[0];sys.modules[fullname]=m
    exec(compile(tree,name+'.py','exec'),m.__dict__);mods[name]=m
I=mods['interval']
counts={};failures=[];observations={}
def check(cid,group,id,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    else:failures.append({'candidate':cid,'group':group,'id':id,'got':repr(got)[:300],'expected':repr(want)[:300]})
def outcome(fn):
    try:fn();return 'ACCEPT'
    except Exception as e:return type(e).__name__
def pair(x):return (x.lo,x.hi)
def hull(values):v=list(values);return min(v),max(v)
def points(a):return [a.lo,a.hi]+([Q(0)] if a.lo<=0<=a.hi else [])
def wire(lo,hi):return {'$type':'interval','lo':lo,'hi':hi}
rng=random.Random(0x006CD120)
for i in range(512):
    a,b=[I.Interval(*sorted([Q(rng.randint(-30,30),rng.randint(1,9)) for _ in range(2)])) for _ in range(2)]
    pa,pb=points(a),points(b)
    for op,fn in [('add',lambda x,y:x+y),('sub',lambda x,y:x-y),('mul',lambda x,y:x*y)]:
        check('006-C','rational',op+str(i),pair(getattr(I,op)(a,b)),hull(fn(x,y) for x,y in itertools.product(pa,pb)))
    if b.lo<=0<=b.hi:check('006-C','rational','div'+str(i),outcome(lambda:I.div(a,b)),'ZeroDivisionError')
    else:check('006-C','rational','div'+str(i),pair(I.div(a,b)),hull(x/y for x,y in itertools.product(pa,pb)))
    exp=rng.randint(-4,5)
    if exp<0 and a.lo<=0<=a.hi:check('006-C','rational','pow'+str(i),outcome(lambda:I.pow_int(a,exp)),'ZeroDivisionError')
    else:check('006-C','rational','pow'+str(i),pair(I.pow_int(a,exp)),hull(x**exp for x in pa))
    check('006-C','roundtrip',str(i),pair(I.as_interval(a.to_wire())),pair(a))
    check('006-C','reduction','sum'+str(i),pair(I.reduce_sum([a,b])),hull(x+y for x,y in itertools.product(pa,pb)))
    check('006-C','reduction','product'+str(i),pair(I.reduce_product([a,b])),hull(x*y for x,y in itertools.product(pa,pb)))
# Directed square root enclosure certified by rational squares; decimal point checks are approximate independent references.
for i in range(64):
    lo=Q(rng.randint(1,60),rng.randint(1,20));hi=lo+Q(rng.randint(0,20),10);a=I.Interval(lo,hi)
    out=I.transcendental_unary(a,'sqrt',decimal_digits=30)
    check('006-C','directed_sqrt',str(i),out.lo>=0 and out.lo*out.lo<=lo and out.hi*out.hi>=hi,True)
    with localcontext() as ctx:
        ctx.prec=100
        for op in ['exp','log']:
            out=I.transcendental_unary(a,op,decimal_digits=30)
            samples=[lo,(lo+hi)/2,hi]
            refs=[getattr(Decimal(x.numerator)/Decimal(x.denominator),'exp' if op=='exp' else 'ln')() for x in samples]
            check('006-C','decimal_sample',op+str(i),all(out.lo<=Q(v)<=out.hi for v in refs),True)
for op,want in [('sin',Q(0)),('cos',Q(1)),('tan',Q(0)),('exp',Q(1))]:
    o=I.transcendental_unary(I.as_interval(0),op,decimal_digits=30);check('006-C','directed_special',op,o.lo<=want<=o.hi,True)
for id,fn,want in [('reverse',lambda:I.as_interval(wire(2,1)),'ValueError'),('bool',lambda:I.as_interval(True),'TypeError'),('sqrt negative',lambda:I.transcendental_unary(I.as_interval(-1),'sqrt'),'ValueError'),('log zero',lambda:I.transcendental_unary(I.as_interval(0),'log'),'ValueError'),('empty mean',lambda:I.mean([]),'ValueError')]:check('006-C','rigid',id,outcome(fn),want)
check('006-C','rigid','float vs decimal exact input',I.as_interval(0.1).lo!=I.as_interval('0.1').lo,True)
check('006-C','rigid','zero product',pair(I.reduce_product([])),(Q(1),Q(1)))
observations['006-C']={'empty_wire_valid':I.validate_wire([]),'ragged_wire_valid':I.validate_wire([[wire(0,1)],[]]),'extra_fields_valid':I.validate_wire({**wire(0,1),'extra':True}),'fraction_endpoint_coercion':str(I.as_interval({'$type':'fraction','numerator':2.9,'denominator':True}).lo),'raw_constructor_float':type(I.Interval(0.1,0.2).lo).__name__}
# Stricter proposed wire/type expectations, not claims upstream promised exact fields or shape.
for k in ['empty_wire_valid','ragged_wire_valid','extra_fields_valid']:check('006-C','proposed_strict_wire',k,observations['006-C'][k],False)
summary={k:{'checks':sum(x['checks'] for x in v.values()),'passed':sum(x['passed'] for x in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values());passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'qfactory.interval-verifier-replay/1','python':sys.version.split()[0],'mpmath':metadata.version('mpmath'),'seed':'0x006CD120','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
