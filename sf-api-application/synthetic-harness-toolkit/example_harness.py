import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from example_model import debit
checks={}
for n in range(9):
    for c in range(1,9):
        expected= n-c if c<=n else None
        checks[f'debit/{n}/{c}']=debit(n,c)==expected
for label,n,c in [('boolean',True,1),('negative',-1,1),('zero-cost',2,0),('out-of-range',9,1)]:
    checks[label]=debit(n,c) is None
print(json.dumps(dict(checks=checks,total=len(checks),passed=sum(checks.values()),complete=True),sort_keys=True))
sys.exit(0 if all(checks.values()) else 1)
