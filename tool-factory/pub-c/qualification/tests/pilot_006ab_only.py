"""Fixed exact arithmetic and linear algebra pilots (PUB-C; proposed residual contract). No dispatcher or providers."""
import ast
import hashlib
import itertools
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import random
import sys
import types
import unicodedata

ROOT=Path(__file__).resolve().parents[2]
M='intake-006/source/src/xosg_math_sc0/'
PINS={
 'fixed_math.types':(M+'types.py','ca98df81d37652d0fff38555d7a295d796336c68',{'__future__','dataclasses','enum','typing'}),
 'fixed_math.linalg':(M+'linalg.py','39ee0d3bd5f003d426efb44c1c86d057c7b74fac',{'__future__','fractions','typing','math'}),
 'fixed_math.backends.base':(M+'backends/base.py','a79030893720c91b4a6cacddd252ee006e0baa8e',{'__future__','abc','typing','..types'}),
 'fixed_math.backends.exact':(M+'backends/exact.py','290796e778ce21680a15329c35951e9704e0ff4e',{'__future__','fractions','math','.base','..types','..linalg'})}
parsed={};identities={}
for name,(path,pin,expected) in PINS.items():
    with (ROOT/path).open('rb') as f:raw=f.read(16385)
    if len(raw)>16384 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(raw);imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=expected:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree;identities[name]={'path':path,'git_blob':pin,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
for name in ['fixed_math','fixed_math.backends']:
    m=types.ModuleType(name);m.__path__=[];sys.modules[name]=m
for name,tree in parsed.items():
    m=types.ModuleType(name);m.__package__=name.rpartition('.')[0];sys.modules[name]=m
    exec(compile(tree,PINS[name][0],'exec'),m.__dict__)
L=sys.modules['fixed_math.linalg'];T=sys.modules['fixed_math.types'];E=sys.modules['fixed_math.backends.exact'].ExactBackend()
counts={};failures=[];observations={}
def check(cid,group,id,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    else:failures.append({'candidate':cid,'group':group,'id':id,'got':repr(got)[:250],'expected':repr(want)[:250]})
def outcome(fn):
    try:fn();return 'ACCEPT'
    except Exception as e:return type(e).__name__
rng=random.Random(0x006A2026)
# Preserve original random sequence: canonical fixtures consumed these draws.
for _ in range(512):
    rng.randint(-(2**63),2**63-1)
    rng.randrange(100)
def req(op,*a):return T.ComputeRequest(op,a,mode=T.NumericMode.EXACT,allow_web=False,allow_llm=False)
def calc(op,*a):return E.compute(req(op,*a))
for i in range(512):
    a,b,c,d=[rng.randrange(-40,41) for _ in range(4)];b=b or 1;c=c or 1;d=d or 1
    x,y=Q(a,b),Q(c,d); inputs=(str(x),str(y))
    for op,want in [('add',Q(a*d+b*c,b*d)),('sub',Q(a*d-b*c,b*d)),('mul',Q(a*c,b*d)),('div',Q(a*d,b*c))]:
        r=calc(op,*inputs);check('006-A','differential',op+str(i),(r.value,r.status.value,r.exact,r.verified),(want,'computed',True,False))
    check('006-A','differential','elementwise'+str(i),calc('add',[inputs[0],inputs[1]],[inputs[1],inputs[0]]).value,[x+y,x+y])
    check('006-A','metamorphic','sum'+str(i),calc('sum',[str(x),str(y),str(-x)]).value,y)
    check('006-A','differential','pow'+str(i),calc('pow',str(y),-3).value,Q(d**3,c**3))
for id,op,args,want in [('zero div','div',(1,0),'ZeroDivisionError'),('shape','add',([1,2],[1]),'ValueError'),('bool','add',(True,1),'TypeError'),('float','add',(1.0,1),'TypeError')]:check('006-A','rigid',id,outcome(lambda:calc(op,*args)),want)
check('006-A','rigid','empty product',calc('product',[]).value,Q(1))
check('006-A','rigid','empty sum',calc('sum',[]).value,Q(0))
observations['006-A']={'supports_fraction_integer_exponent':E.supports(req('pow',2,Q(2))),'compute_fraction_integer_exponent':outcome(lambda:calc('pow',2,Q(2))),'supports_shape_mismatch':E.supports(req('add',[1,2],[1])),'compute_shape_mismatch':outcome(lambda:calc('add',[1,2],[1])),'scope':'raw backend; governed engine and operation contract not loaded; supports is not complete request validation'}
def det(a):
    n=len(a);return sum((-1 if sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))%2 else 1)*math.prod(a[i][p[i]] for i in range(n)) for p in itertools.permutations(range(n)))
def mv(a,x):return [sum(u*v for u,v in zip(row,x)) for row in a]
def mm(a,b):return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
for i in range(384):
    n=rng.randrange(1,5);a=[[Q(rng.randrange(-8,9),rng.randrange(1,5)) for _ in range(n)] for _ in range(n)];d=det(a);x=[Q(rng.randrange(-8,9),rng.randrange(1,5)) for _ in range(n)];b=mv(a,x)
    check('006-B','differential','det'+str(i),L.determinant(a,Q),d)
    check('006-B','differential','matmul'+str(i),L.matmul(a,a,Q),mm(a,a))
    check('006-B','differential','dot'+str(i),L.dot(x,x,Q),sum(v*v for v in x))
    if d:
        sol=L.solve(a,b,Q); inv=L.inverse(a,Q); identity=[[Q(j==k) for k in range(n)] for j in range(n)]
        check('006-B','differential','solve'+str(i),sol,x)
        check('006-B','invariant','inverse'+str(i),mm(a,inv),identity)
        check('006-B','invariant','inverse other side'+str(i),mm(inv,a),identity)
    else:
        check('006-B','rigid','singular'+str(i),outcome(lambda:L.solve(a,b,Q)),'ArithmeticError')
        check('006-B','rigid','singular inverse'+str(i),outcome(lambda:L.inverse(a,Q)),'ArithmeticError')
        check('006-B','rigid','singular det'+str(i),d,Q(0))
    check('006-A','integration','det'+str(i),calc('det',a).value,d)
for id,fn in [('empty',lambda:L.determinant([],Q)),('nonsquare',lambda:L.solve([[1,2]],[1],Q)),('matmul dims',lambda:L.matmul([[1,2]],[[1]],Q)),('dot dims',lambda:L.dot([1],[1,2],Q))]:check('006-B','rigid',id,outcome(fn),'ValueError')
# Characterize residual conventions and unsafe inputs separately from exact-math checks.
observations['006-B']={'matrix_residual_max_entry':L.residual_inf_norm([[1,0],[0,1]],[[1,2],[3,4]],[[0,0],[0,0]]),'induced_inf_norm_same_matrix':7,'narrow_rhs_matrix_residual':outcome(lambda:L.residual_inf_norm([[1,0],[0,1]],[[0,99],[0,99]],[[0],[0]])),'nan_residual':str(L.residual_inf_norm([[1]],[float('nan')],[0])),'scope':'exact arithmetic only; diagnostic matrix norm is max element and mismatched RHS must be rejected'}
check('006-B','boundary','max entry norm',observations['006-B']['matrix_residual_max_entry'],4.0)
check('006-B','boundary','mismatch rejected',observations['006-B']['narrow_rhs_matrix_residual'],'ValueError')
# Proposed diagnostic admission requirement, not an existing promise by raw helpers.
summary={k:{'checks':sum(x['checks'] for x in v.values()),'passed':sum(x['passed'] for x in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values());passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'qfactory.numeric-canonical-pilots/1','python':sys.version.split()[0],'seed':'0x006A2026','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2,ensure_ascii=True))
raise SystemExit(0 if checks==passed else 1)
