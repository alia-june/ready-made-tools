"""Fixed operation-contract pilot; no dispatcher or numerical kernels executed."""
import ast
import hashlib
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import random
import sys
import types

ROOT=Path(__file__).resolve().parents[2]/'intake-006/source'
PINS={'src/xosg_math_sc0/types.py':'ca98df81d37652d0fff38555d7a295d796336c68','src/xosg_math_sc0/contracts.py':'f0c760d27f05e8b2e4a4f6f4d1117e4c0d23bba5','protocol/operation_contracts.v0.6.json':'f3c998084cbba8204136774cee46f79febbbf202'}
raws={};identities={}
for rel,pin in PINS.items():
    with (ROOT/rel).open('rb') as f:raw=f.read(32769)
    if len(raw)>32768 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+rel)
    raws[rel]=raw;identities[rel]={'git_blob':pin,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
parsed={}
for name,expected in [('types',{'__future__','dataclasses','enum','typing'}),('contracts',{'__future__','json','math','dataclasses','fractions','pathlib','typing','.types'})]:
    tree=ast.parse(raws['src/xosg_math_sc0/'+name+'.py']);imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=expected:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree
pkg=types.ModuleType('fixed_math');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
mods={}
for name,tree in parsed.items():
    m=types.ModuleType(pkg.__name__+'.'+name);m.__package__=pkg.__name__;m.__file__=str(ROOT/'src/xosg_math_sc0'/(name+'.py'));sys.modules[m.__name__]=m
    exec(compile(tree,m.__file__,'exec'),m.__dict__);mods[name]=m
C=mods['contracts'];T=mods['types'];R=C.OperationContractRegistry(ROOT/'protocol/operation_contracts.v0.6.json')
counts={};failures=[];observations={}
def check(group,label,got,want):
    c=counts.setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    else:failures.append({'group':group,'id':label,'got':repr(got)[:250],'expected':repr(want)[:250]})
def req(op,*a,mode=T.NumericMode.EXACT,**kw):return T.ComputeRequest(op,a,mode=mode,allow_web=False,allow_llm=False,**kw)
def outcome(q,**kw):
    try:return R.validate(q,**kw).contract_state
    except Exception as e:return type(e).__name__
F=T.NumericMode.FLOAT64;I=T.NumericMode.INTERVAL;A=T.NumericMode.AUTO
# Reference shape oracle on finite rectangular arrays with typed integers.
def shape(x):
    if isinstance(x,list):return (len(x),)+shape(x[0]) if x else (0,)
    return ()
def count(x):return sum(map(count,x)) if isinstance(x,(list,tuple)) else 1
rng=random.Random(0x006A2027)
for i in range(512):
    n=rng.randrange(1,9);m=rng.randrange(1,9);k=rng.randrange(1,9)
    v=[rng.randrange(-100,101) for _ in range(n)];w=[rng.randrange(-100,101) for _ in range(n)]
    a=[[rng.randrange(-10,11) for _ in range(k)] for _ in range(n)];b=[[rng.randrange(-10,11) for _ in range(m)] for _ in range(k)]
    for op,args,mode in [('add',(v,w),A),('sum',(v,),A),('matmul',(a,b),F),('dot',(v,w),F)]:
        r=R.validate(req('math.sc0.'+op+'.v1',*args,mode=mode))
        check('valid',op+str(i),(r.contract_state,r.request.operation,r.operation_id,r.input_shapes,r.scalar_count),('contracted',op,'math.sc0.'+op+'.v1',tuple(map(shape,args)),count(args)))
    check('invalid_shape','add'+str(i),outcome(req('add',v,w+[0])),'ContractError')
    check('invalid_shape','matmul'+str(i),outcome(req('matmul',a,b+[[0]*m],mode=F)),'ContractError')
    check('invalid_arity','dot'+str(i),outcome(req('dot',v,mode=F)),'ContractError')
for label,q in [('version',req('add',1,2,protocol_version='0')),('contract version',req('add',1,2,contract_version='0')),('unknown',req('not_an_op',1)),('bool',req('add',True,2)),('nan operand',req('add',float('nan'),2,mode=F)),('inf operand',req('add',float('inf'),2,mode=F)),('ragged',req('add',[[1],[2,3]],[[1],[2,3]])),('rank',req('add',[[[1]]],[[[1]]])),('mode',req('sqrt',2)),('zero div',req('div',1,0)),('negative sqrt',req('sqrt',-1,mode=F)),('zero log',req('log',0,mode=F)),('base 1',req('log',2,1,mode=F)),('empty mean',req('mean',[],mode=F)),('exponent cap',req('pow',2,100001)),('precision cap',req('add',1,2,precision=4097)),('tolerance cap',req('add',1,2,tolerance=1.01)),('negative tolerance',req('add',1,2,tolerance=-0.1)),('nonintegral exact power',req('pow',2,'1/2')),('oversize numeric string',req('add','0'*10001,2)),('interval reverse',req('add',{'$type':'interval','lo':2,'hi':1},1,mode=I)),('interval zero div',req('div',1,{'$type':'interval','lo':-1,'hi':1},mode=I))]:check('rigid_rejection',label,outcome(q),'ContractError')
check('rigid','explicit uncontracted',outcome(req('unknown',1),allow_uncontracted=True),'uncontracted')
check('rigid','exponent boundary no computation',outcome(req('pow',2,100000)),'contracted')
check('rigid','precision boundary',outcome(req('add',1,2,precision=4096)),'contracted')
check('rigid','tolerance boundary',outcome(req('add',1,2,tolerance=1.0)),'contracted')
# Proposed stricter input/control requirements, separate from existing documented contract checks.
probes=[('nan tolerance',req('add',1,2,tolerance=float('nan'))),('negative precision',req('add',1,2,precision=-1)),('fractional precision',req('add',1,2,precision=2.5)),('bool precision',req('add',1,2,precision=True)),('bool tolerance',req('add',1,2,tolerance=True)),('float exact operand',req('add',1.25,2)),('interval extra fields',req('add',{'$type':'interval','lo':0,'hi':1,'extra':True},1,mode=I)),('fraction endpoint coercion',req('add',{'$type':'interval','lo':{'$type':'fraction','numerator':2.9,'denominator':True},'hi':3},1,mode=I)),('auto exponent cap',req('pow',2,100001,mode=A)),('endpoint bit limit',req('add',{'$type':'interval','lo':0,'hi':1<<1000000},1,mode=I))]
for label,q in probes:
    result=outcome(q);observations[label]=result;check('proposed_strict_admission',label,result,'ContractError')
# Cross-interface compatibility observation only; backend not loaded or invoked.
observations['exact fraction exponent admitted']=outcome(req('pow',2,Q(2)))
observations['exact rational string exponent admitted']=outcome(req('pow',2,'2/1'))
observations['large exact decimal string']=outcome(req('add','1e400',1))
observations['uncontracted rank-1 shape']=R.validate(req('unknown',[1,2]),allow_uncontracted=True).input_shapes
# Shape-dependent work and result guard witnesses; allocation is bounded by fixture sizes.
check('resource','matrix work estimate',outcome(req('det',[[0]*465 for _ in range(465)])),'ContractError')
check('resource','matrix result estimate',outcome(req('matmul',[[1]]*1001,[[1]*1000],mode=F)),'ContractError')
checks=sum(v['checks'] for v in counts.values());passed=sum(v['passed'] for v in counts.values())
print(json.dumps({'schema':'qfactory.operation-contract-pilot/1','candidate':'006-J','python':sys.version.split()[0],'seed':'0x006A2027','source_identities':identities,'counts':counts,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
