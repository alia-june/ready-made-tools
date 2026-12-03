"""Fixed interval, verifier and replay pilots; no engine/provider dispatch."""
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
 'types':('ca98df81d37652d0fff38555d7a295d796336c68',{'__future__','dataclasses','enum','typing'}),
 'linalg':('39ee0d3bd5f003d426efb44c1c86d057c7b74fac',{'__future__','fractions','typing','math'}),
 'backends.base':('a79030893720c91b4a6cacddd252ee006e0baa8e',{'__future__','abc','typing','..types'}),
 'backends.cpu':('afe32570c7206cc25b48415384804b5b6ae44386',{'__future__','math','statistics','functools','operator','.base','..types','..linalg'}),
 'interval':('d69861bd53a6adebaf6050987eb344839bb07523',{'__future__','dataclasses','fractions','typing','math','mpmath.libmp','mpmath.libmp.libmpi'}),
 'verifier':('8358f5bc23062bacfe28ff0651b6764ce8c51e58',{'__future__','math','fractions','numbers','.types','.backends.cpu','.interval','.linalg'}),
 'replay':('9c6d733647c4780aa48f2cc5fc5a198a1aa1bc85',{'__future__','hashlib','json','math','fractions','typing','.types'})}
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
I=mods['interval'];T=mods['types'];V=mods['verifier'].Verifier();R=mods['replay']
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
def req(op,*args,mode=T.NumericMode.EXACT,**kw):return T.ComputeRequest(op,args,mode=mode,allow_web=False,allow_llm=False,**kw)
def verify(request,value,backend='exact',exact=True,**kw):
    r=T.ComputeResult(value=value,status=T.ResultStatus.COMPUTED,backend=backend,exact=exact,**kw);r=V.verify(request,r);return r
for i in range(256):
    a=rng.randint(1,20);x=rng.randint(-30,30);b=a*x
    q=req('solve',[[a]],[b]);r=verify(q,[Q(x)]);check('006-D','exact_identity','solve'+str(i),(r.status.value,r.verified),('verified',True))
    r=verify(q,[Q(x+1)]);check('006-D','exact_identity','wrong solve'+str(i),(r.status.value,r.verified),('unverified',False))
    q=req('inverse',[[a]]);r=verify(q,[[Q(1,a)]]);check('006-D','exact_identity','inverse'+str(i),r.verified,True)
    r=verify(q,[[Q(1,a)+1]]);check('006-D','exact_identity','wrong inverse'+str(i),r.verified,False)
    q=req('add',a,x,mode=T.NumericMode.FLOAT64);r=verify(q,float(a+x),'synthetic',False);check('006-D','heterogeneous','add'+str(i),r.verified,True)
    r=verify(q,float(a+x+1),'synthetic',False);check('006-D','heterogeneous','wrong add'+str(i),r.verified,False)
# Explicit stronger correctness/shape/fail-closed expectations on deliberately injected results.
probes=[('wrong exact add',req('add',1,2),Q(999),'exact',True),('wrong CPU add',req('add',1,2,mode=T.NumericMode.FLOAT64),999.0,'cpu',False),('non-enclosing interval',req('add',1,2,mode=T.NumericMode.INTERVAL),wire(Q(99),Q(100)),'interval',False),('empty interval result',req('add',1,2,mode=T.NumericMode.INTERVAL),[],'interval',False),('exact solve check exception',req('solve',[[1]],[1]),[Q(1),Q(9)],'exact',True),('exact inverse check exception',req('inverse',[[1]]),[[Q(1)],[Q(9)]],'exact',True),('CPU solve extra columns',req('solve',[[1,0],[0,1]],[[0],[0]],mode=T.NumericMode.FLOAT64),[[0,99],[0,99]],'cpu',False),('CPU inverse extra column',req('inverse',[[1]],mode=T.NumericMode.FLOAT64),[[1,99]],'cpu',False),('CPU nonnumeric value',req('add',1,2,mode=T.NumericMode.FLOAT64),'not numeric','cpu',False)]
obs={}
for id,q,value,backend,exact in probes:
    r=verify(q,value,backend,exact);obs[id]={'status':r.status.value,'verified':r.verified,'trace':r.trace};check('006-D','proposed_correctness',id,r.verified,False)
q=req('add',1,2,mode=T.NumericMode.FLOAT64);r=verify(q,999.,'synthetic',False,verified=True);obs['stale verified flag']={'status':r.status.value,'verified':r.verified};check('006-D','proposed_consistency','stale flag cleared',r.verified,False)
for v in [float('nan'),float('inf'),None]:check('006-D','rigid','nonfinite '+str(v),verify(q,v,'cpu',False).verified,False)
observations['006-D']=obs
# Fingerprints are a projection, not authentication; test both stability and proposed typed metadata identity.
for i in range(512):
    a=rng.randint(-10000,10000);b=rng.randint(1,100);q=req('add',Q(a,b),i,metadata={'z':i,'a':'fixture'})
    h=R.request_fingerprint(q);check('006-I','metamorphic','order'+str(i),h,R.request_fingerprint(replace(q,metadata={'a':'fixture','z':i})))
    check('006-I','metamorphic','operand'+str(i),h!=R.request_fingerprint(replace(q,operands=(Q(a,b),i+1))),True)
    check('006-I','metamorphic','mode'+str(i),h!=R.request_fingerprint(replace(q,mode=T.NumericMode.AUTO)),True)
    r=T.ComputeResult(value=Q(a,b),status=T.ResultStatus.COMPUTED,backend='exact',exact=True)
    h=R.result_fingerprint(q,r);check('006-I','metamorphic','result'+str(i),h!=R.result_fingerprint(q,replace(r,value=Q(a,b)+1)),True)
q=req('add',1,2);r=T.ComputeResult(value=3,status=T.ResultStatus.COMPUTED,backend='exact')
for id,a,b in [('metadata float vs string',{'x':1.25},{'x':'1.25'}),('metadata fraction vs tag',{'x':Q(1,2)},{'x':{'$type':'fraction','numerator':1,'denominator':2}})]:
    check('006-I','proposed_typed_identity',id,R.request_fingerprint(replace(q,metadata=a))!=R.request_fingerprint(replace(q,metadata=b)),True)
check('006-I','rigid','nonfinite',outcome(lambda:R.request_fingerprint(replace(q,metadata={'x':float('nan')}))),'ValueError')
observations['006-I']={'mixed_key_projection_rejection':outcome(lambda:R.request_fingerprint(replace(q,metadata={1:'x'}))),'result_trace_not_bound':R.result_fingerprint(q,r)==R.result_fingerprint(q,replace(r,trace=['changed'])),'result_metadata_not_bound':R.result_fingerprint(q,r)==R.result_fingerprint(q,replace(r,metadata={'changed':True})),'result_error_text_not_bound':R.result_fingerprint(q,r)==R.result_fingerprint(q,replace(r,error='changed')),'result_tolerance_not_bound':R.result_fingerprint(q,r)==R.result_fingerprint(q,replace(r,tolerance=0.5))}
summary={k:{'checks':sum(x['checks'] for x in v.values()),'passed':sum(x['passed'] for x in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values());passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'qfactory.interval-verifier-replay/1','python':sys.version.split()[0],'mpmath':metadata.version('mpmath'),'seed':'0x006CD120','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
