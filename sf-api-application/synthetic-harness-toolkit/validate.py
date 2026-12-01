import json,sys,tempfile,shutil
from pathlib import Path
from report_guard import accept,invoke
P=Path(__file__).resolve().parent
expected=tuple(f'debit/{n}/{c}' for n in range(9) for c in range(1,9))+('boolean','negative','zero-cost','out-of-range')
checks={}
def report(checks,complete=True):
    return json.dumps(dict(checks=checks,total=len(checks),passed=sum(checks.values()),complete=complete)).encode()
good={k:True for k in expected}; raw=report(good)
checks['valid']=accept(0,raw,expected)
checks['exit']=not accept(1,raw,expected)
checks['bool_exit']=not accept(False,raw,expected)
checks['unhashable_inventory']=not accept(0,raw,([],))
checks['duplicate_inventory']=not accept(0,raw,expected+(expected[0],))
checks['empty']=not accept(0,b'',expected)
checks['duplicate']=not accept(0,b'{"checks":{},"checks":{},"total":0,"passed":0,"complete":true}',expected)
checks['truncated']=not accept(0,raw[:-1],expected)
checks['coverage']=not accept(0,report(dict(list(good.items())[:-1])),expected)
checks['incomplete']=not accept(0,report(good,False),expected)
wrong=good.copy();wrong[expected[0]]=1
checks['integer_result']=not accept(0,report(wrong),expected)
wrong=good.copy();wrong.pop(expected[0]);wrong['substitute']=True
checks['substituted_name']=not accept(0,report(wrong),expected)
wrong=good.copy();wrong[expected[0]]=False
checks['failed_check']=not accept(0,report(wrong),expected)
checks['oversize']=not accept(0,b' '*2_000_001,expected)
checks['extra_field']=not accept(0,raw[:-1]+b',"extra":1}',expected)
checks['nonfinite']=not accept(0,raw[:-1]+b',"extra":NaN}',expected)
normal=invoke(P/'example_harness.py',expected);opt=invoke(P/'example_harness.py',expected,optimized=True)
checks['example']=normal[0];checks['optimization_equivalence']=normal==opt and opt[0]
for label,old,new in [('inflation','return remaining-cost','return remaining'),('overspend','if cost > remaining:','if False:')]:
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        for f in ('example_model.py','example_harness.py'):shutil.copyfile(P/f,folder/f)
        src=(folder/'example_model.py').read_text()
        checks['mutation/'+label]=src.count(old)==1
        (folder/'example_model.py').write_text(src.replace(old,new))
        checks['mutation/'+label] &= not invoke(folder/'example_harness.py',expected)[0]
with tempfile.TemporaryDirectory() as td:
    script=Path(td)/'slow.py';script.write_text('import time\ntime.sleep(5)\n')
    checks['timeout']=not invoke(script,expected,timeout=0.2)[0]
print(json.dumps(dict(checks=checks,total=len(checks),passed=sum(checks.values()),example_checks=len(expected)),indent=2,sort_keys=True))
sys.exit(0 if all(checks.values()) else 1)
