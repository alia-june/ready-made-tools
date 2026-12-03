"""Fixed synthetic characterization of assurance boundaries; not security certification."""
from pathlib import Path
import sys, json
from fractions import Fraction as Q
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parent/'intake-006/source/src'))
from xosg_math_sc0.types import ComputeRequest, ComputeResult, NumericMode as M, ResultStatus as S
from xosg_math_sc0.verifier import Verifier
from xosg_math_sc0.numerical import assess_numerics
from xosg_math_sc0.replay import request_fingerprint, result_fingerprint
checks=[]
def check(label, fn, expected):
    try: got=fn()
    except Exception as e: got=type(e).__name__
    checks.append({'id':label,'got':got,'expected':expected,'passed':type(got) is type(expected) and got==expected})
def req(op,*a,mode=M.EXACT):return ComputeRequest(op,a,mode=mode,allow_web=False,allow_llm=False)
def result(v,backend='exact',exact=True,status=S.COMPUTED,verified=False):return ComputeResult(value=v,status=status,backend=backend,exact=exact,verified=verified)
def verify(q,r):return Verifier().verify(q,r).verified
def rigor(q,r):return assess_numerics(q,r).metadata['numerical_assessment']['error_bound']['rigor']
q=req('add',1,2); r=result(Q(3));
check('exact positive',lambda:verify(q,r),True)
check('wrong exact',lambda:verify(q,result(Q(4),verified=True)),False)
check('unsupported exact power',lambda:verify(req('pow',2,3),result(8)),False)
check('unsupported auto',lambda:verify(req('add',1,2,mode=M.AUTO),result(3)),False)
check('unsupported high precision',lambda:verify(req('add',1,2,mode=M.HIGH_PRECISION),result(3)),False)
check('proof bit budget',lambda:verify(req('add',2**256,0),result(2**256)),False)
check('matrix dimension budget',lambda:verify(req('solve',[[int(i==j) for j in range(9)] for i in range(9)],[1]*9),result([1]*9)),False)
check('rounded float rejected',lambda:verify(req('add',0.1,0.2,mode=M.FLOAT64),result(0.1+0.2,'cpu',False)),False)
check('float integer exact identity',lambda:verify(req('add',1.,2.,mode=M.FLOAT64),result(3.,'cpu',False)),True)
check('external status not authority',lambda:verify(q,result(3,status=S.EXTERNALLY_VERIFIED,verified=True)),False)
check('exact proof evidence',lambda:rigor(q,result(3)), 'rigorous')
check('wrong exact no proof',lambda:rigor(q,result(4)), 'not_established')
iq=req('add',1,2,mode=M.INTERVAL)
check('interval correct enclosure',lambda:rigor(iq,result({'$type':'interval','lo':2,'hi':4},'interval',False)), 'rigorous')
check('interval wrong enclosure',lambda:rigor(iq,result({'$type':'interval','lo':99,'hi':100},'interval',False)), 'not_established')
check('float wrong value model is not proof',lambda:rigor(req('add',1.,2.,mode=M.FLOAT64),result(999.,'cpu',False)), 'model_based')
a=result(3);assess_numerics(q,a)
check('assessment does not upgrade status',lambda:[a.status.value,a.verified],['computed',False])
a.value=4
check('stored evidence stale after mutation (limitation)',lambda:a.metadata['numerical_assessment']['error_bound']['rigor'],'rigorous')
check('fresh assessment removes stale evidence',lambda:rigor(q,a),'not_established')
b=result(3); h=result_fingerprint(q,b)
for field,value in [('trace',['altered']),('metadata',{'altered':True}),('error','altered'),('tolerance',0.5)]:
    check('excluded result '+field,lambda field=field,value=value:result_fingerprint(q,replace(b,**{field:value}))==h,True)
check('bound value changes digest',lambda:result_fingerprint(q,replace(b,value=4))!=h,True)
check('typed metadata difference',lambda:request_fingerprint(replace(q,metadata={'x':1.25}))!=request_fingerprint(replace(q,metadata={'x':'1.25'})),True)
check('non-string key rejected',lambda:request_fingerprint(replace(q,metadata={1:'x'})),'ValueError')
check('projection bit budget',lambda:request_fingerprint(req('add',2**256,0)),'ValueError')
check('same request repeats digest (no freshness)',lambda:request_fingerprint(q)==request_fingerprint(q),True)
passed=sum(c['passed'] for c in checks)
print(json.dumps({'scope':'synthetic boundary characterization','checks':len(checks),'passed':passed,'results':checks,'promotion':'HOLD'},indent=2,allow_nan=False))
raise SystemExit(0 if passed==len(checks) else 1)
