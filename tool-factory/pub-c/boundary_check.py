"""Fixed benign checks, no dispatcher, no arbitrary input."""
import sys,json
from pathlib import Path
from fractions import Fraction as Q
sys.path.insert(0,str(Path(__file__).resolve().parent/'intake-006/source/src'))
from xosg_math_sc0.types import ComputeRequest,NumericMode
from xosg_math_sc0.contracts import OperationContractRegistry,ContractError
from xosg_math_sc0.backends.exact import ExactBackend
from xosg_math_sc0 import interval,linalg
R=OperationContractRegistry();E=ExactBackend();rows=[]
def check(label,got,want): rows.append({'id':label,'got':got,'want':want,'pass':got==want})
def outcome(f):
    try: f();return 'ACCEPT'
    except Exception as e:return type(e).__name__
def req(op,*a,mode=NumericMode.EXACT):return ComputeRequest(op,a,mode=mode,allow_web=False,allow_llm=False)
for exp in (Q(2),'2/1'):
    q=req('pow',2,exp)
    check('contract admits '+repr(exp),outcome(lambda:R.validate(q)),'ACCEPT')
    check('raw exact rejects '+repr(exp),outcome(lambda:E.compute(q)),'ValueError')
check('integer power',E.compute(req('pow',2,3)).value==Q(8),True)
check('auto exponent cap',outcome(lambda:R.validate(req('pow',2,100001,mode=NumericMode.AUTO))),'ContractError')
check('raw interval fraction coercion observed',str(interval.as_interval({'$type':'fraction','numerator':2.9,'denominator':True}).lo),'2')
check('strict interval endpoint',outcome(lambda:interval.as_interval({'$type':'interval','lo':{'$type':'fraction','numerator':2.9,'denominator':True},'hi':3})),'TypeError')
check('malformed residual',outcome(lambda:linalg.residual_inf_norm([[1]],[[0,99]],[[0]])),'ValueError')
check('nonfinite residual',str(linalg.residual_inf_norm([[1]],[float('nan')],[0])),'inf')
print(json.dumps({'checks':len(rows),'passed':sum(x['pass'] for x in rows),'rows':rows},indent=2));sys.exit(0 if all(x['pass'] for x in rows) else 1)
