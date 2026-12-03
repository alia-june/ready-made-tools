"""Fixed numerical-evidence pilot; no governed engine or provider dispatch."""
import ast
import hashlib
import importlib.metadata as metadata
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import random
import sys
import types

ROOT=Path(__file__).resolve().parents[2]/'intake-006/source/src/xosg_math_sc0'
PINS={'types':('ca98df81d37652d0fff38555d7a295d796336c68',{'__future__','dataclasses','enum','typing'}),'linalg':('39ee0d3bd5f003d426efb44c1c86d057c7b74fac',{'__future__','fractions','math','typing'}),'backends.base':('a79030893720c91b4a6cacddd252ee006e0baa8e',{'..types','__future__','abc','typing'}),'backends.cpu':('afe32570c7206cc25b48415384804b5b6ae44386',{'..linalg','..types','.base','__future__','functools','math','operator','statistics'}),'interval':('d69861bd53a6adebaf6050987eb344839bb07523',{'__future__','dataclasses','fractions','math','mpmath.libmp','mpmath.libmp.libmpi','typing'}),'verifier':('8358f5bc23062bacfe28ff0651b6764ce8c51e58',{'.backends.cpu','.interval','.linalg','.types','__future__','fractions','math','numbers'}),'numerical':('fc572f0673192488e86edabf1b25ab4a52108efd',{'.interval','.linalg','.types','.verifier','__future__','fractions','math','numbers','numpy','typing'})}
parsed={};identities={}
for name,(pin,expected) in PINS.items():
    with (ROOT/(name.replace('.','/')+'.py')).open('rb') as f:raw=f.read(32769)
    if len(raw)>32768 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(raw);imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=expected:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree;identities[name]={'git_blob':pin,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
pkg=types.ModuleType('fixed_math');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
backends=types.ModuleType('fixed_math.backends');backends.__path__=[];sys.modules[backends.__name__]=backends
mods={}
for name,tree in parsed.items():
    m=types.ModuleType(pkg.__name__+'.'+name);m.__package__=m.__name__.rpartition('.')[0];sys.modules[m.__name__]=m
    exec(compile(tree,name+'.py','exec'),m.__dict__);mods[name]=m
T=mods['types'];N=mods['numerical'];counts={};failures=[];observations={}
def check(group,label,got,want):
    c=counts.setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    else:failures.append({'group':group,'id':label,'got':repr(got)[:250],'expected':repr(want)[:250]})
def req(op,*a,mode=T.NumericMode.FLOAT64,**kw):return T.ComputeRequest(op,a,mode=mode,allow_web=False,allow_llm=False,**kw)
def assess(q,v,backend='cpu',exact=False,status=T.ResultStatus.COMPUTED,verified=False):
    r=T.ComputeResult(value=v,backend=backend,exact=exact,status=status,verified=verified)
    return N.assess_numerics(q,r)
def evidence(r):return r.metadata['numerical_assessment']
def strict_json(x):
    try:json.dumps(x,allow_nan=False);return True
    except (ValueError,TypeError):return False
rng=random.Random(0x00682026)
for i in range(512):
    a=rng.randrange(-100000,100001)/7.0;b=rng.randrange(-100000,100001)/11.0
    for op,v,want in [('add',a+b,Q(a)+Q(b)),('sub',a-b,Q(a)-Q(b)),('mul',a*b,Q(a)*Q(b))]:
        r=assess(req(op,a,b),v);e=evidence(r);err=e['error_bound'];bound=err['max_absolute_error']
        check('float_model',op+str(i),isinstance(bound,float) and abs(Q(v)-want)<=Q(bound),True)
        check('labels',op+str(i),(err['rigor'],'error_bound_not_formal_proof' in e['warning_flags']),('model_based',True))
        check('non_upgrade',op+str(i),(r.status.value,r.verified),('computed',False))
for s in T.ResultStatus:
    for verified in [False,True]:
        r=assess(req('add',1,2),3.,status=s,verified=verified)
        check('status_preservation',s.value+str(verified),(r.status,r.verified),(s,verified))
        if s in {T.ResultStatus.FAILED,T.ResultStatus.WEB_SOURCED,T.ResultStatus.LLM_INFERRED}:check('skip_status',s.value+str(verified),r.metadata,{})
for i in range(128):
    lo=Q(rng.randrange(-30,31),7);hi=lo+Q(rng.randrange(20),3);q=req('add',0,0,mode=T.NumericMode.INTERVAL)
    r=assess(q,{'$type':'interval','lo':lo,'hi':hi},backend='interval');e=evidence(r)
    if lo <= 0 <= hi:
        check('interval_width',str(i),(e['error_bound'].get('rigor'),e['error_bound'].get('max_interval_width')),('rigorous',str(hi-lo)))
    else:
        check('interval_width',str(i),(e['error_bound'].get('rigor'),e['error_bound'].get('max_interval_width')),('not_established',None))
    check('interval_non_upgrade',str(i),(r.status.value,r.verified),('computed',False))
    x=Q(rng.randrange(-30,31),3);r=assess(req('add',x,0,mode=T.NumericMode.EXACT),x,backend='exact',exact=True)
    check('exact_label',str(i),(evidence(r)['error_bound']['rigor'],evidence(r)['error_bound']['interval']),('rigorous',{'lower':f'{x.numerator}/{x.denominator}','upper':f'{x.numerator}/{x.denominator}'}))
    check('exact_non_upgrade',str(i),(r.status.value,r.verified),('computed',False))
# Explicit correctness preconditions proposed for evidence claims; synthetic results only.
for label,q,v,backend,exact in [('wrong exact',req('add',1,2,mode=T.NumericMode.EXACT),Q(999),'exact',True),('wrong interval',req('add',1,2,mode=T.NumericMode.INTERVAL),{'$type':'interval','lo':Q(99),'hi':Q(100)},'interval',False),('empty interval',req('add',1,2,mode=T.NumericMode.INTERVAL),[],'interval',False)]:
    r=assess(q,v,backend,exact);e=evidence(r);observations[label]={'rigor':e['error_bound']['rigor'],'kind':e['error_bound']['kind'],'status':r.status.value,'verified':r.verified};check('proposed_evidence_admission',label,e['error_bound']['rigor']!='rigorous',True)
# Finite input and output fixture that triggers nonfinite diagnostic serialization.
r=assess(req('add',1e308,1e308),1e308);e=evidence(r);observations['finite_values_nonfinite_diagnostics']={'error_bound':e['error_bound']['max_absolute_error'],'strict_json':strict_json(e)}
check('proposed_evidence_admission','strict JSON evidence',strict_json(e),True)
r=assess(req('solve',[[1,0],[0,1]],[[0],[0]]),[[0,99],[0,99]]);e=evidence(r);observations['shape_mismatch_residual']={'residual_inf':e['linear_algebra']['residual_inf'],'relative_backward_error':e['linear_algebra']['relative_backward_error']}
check('proposed_evidence_admission','mismatched shape must not report zero residual',e['linear_algebra']['residual_inf']!=0,True)
r=assess(req('sub',1.,1.),0.);check('rigid','cancellation warning','ill_conditioned_or_cancellation_sensitive' in evidence(r)['warning_flags'],True)
r=assess(req('sqrt',4.),2.);check('rigid','transcendental diagnostic',evidence(r)['error_bound']['rigor'],'diagnostic')
r=assess(req('add',1,2,mode=T.NumericMode.HIGH_PRECISION,precision=30),3.,backend='high_precision');check('rigid','working precision model',evidence(r)['error_bound']['rigor'],'model_based')
r=assess(req('solve',[[2,0],[0,4]],[4,8]),[2.,2.]);check('rigid','valid solve residual',evidence(r)['linear_algebra']['residual_inf'],0.)
checks=sum(v['checks'] for v in counts.values());passed=sum(v['passed'] for v in counts.values())
print(json.dumps({'schema':'qfactory.numerical-evidence-pilot/2-proposed','candidate':'006-H','python':sys.version.split()[0],'numpy':metadata.version('numpy'),'seed':'0x00682026','source_identities':identities,'counts':counts,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2,allow_nan=False))
raise SystemExit(0 if checks==passed else 1)
