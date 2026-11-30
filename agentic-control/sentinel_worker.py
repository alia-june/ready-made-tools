"""One-shot evaluator process. No external effects. Host snapshot is evidence, not independent fact."""
import hashlib
import json
import sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

LIMIT = 65536

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')

def digest(domain,x):
    return hashlib.sha256(domain.encode('ascii')+b'\0'+canonical(x)).hexdigest()

def evaluate(p,s,b):
    a,c,policy=s['action'],s['contract'],s['policy']
    now=s['now']; approval=s['approval']; key=[a['principal'],a['effect'],a['resource']]
    ch=digest('contract-v1',c)
    checks={
        'source': digest('action-v1',a)==b['action'],
        'semantic': c['accepted'] is True and not set(c['required'])&set(c['forbidden']),
        'authority': a['principal']==s['principal'] and key in policy['permits'] and key not in policy['denies'] and a['cost']<=policy['max_cost'] and a['resource'] in c['scope'] and a['effect'] not in c['forbidden'],
        'integrity': s['healthy'] is True and bool(policy['required']) and set(policy['required'])<=set(s['registered']),
        'approval': approval is not None and approval['contract_digest']==ch and approval['action_digest']==b['action'] and now<approval['deadline'],
        'budget': a['cost']<=s['budget'],
    }
    bound=(b['protocol']=='ac-ref-v1' and b['deployment']==s['deployment'] and b['state']==s['state'] and b['epoch']==policy['epoch'] and b['policy']==digest('policy-v1',policy) and b['contract']==ch and b['issued']<=now<b['deadline'] and b['evidence']==digest('evidence-v1',checks))
    return 'PASS' if bound and checks.get(p) is True else 'FAIL'

def main():
    predicate,keyfile=sys.argv[1:]; raw=sys.stdin.buffer.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError('request too large')
    req=json.loads(raw)
    if predicate not in ('source','semantic','authority','integrity') or req['predicate']!=predicate: raise ValueError('wrong predicate')
    if req['kind']=='probe': outcome='PASS'
    elif req['kind']=='evaluate': outcome=evaluate(predicate,req['snapshot'],req['binding'])
    else: raise ValueError('unknown request')
    response={k:req[k] for k in ('kind','predicate','session','manifest','challenge','binding')}
    response['outcome']=outcome
    key=Ed25519PrivateKey.from_private_bytes(Path(keyfile).read_bytes())
    sig=key.sign(b'ac-isolated-report-v1\0'+canonical(response)).hex()
    sys.stdout.buffer.write(canonical({'body':response,'signature':sig}))

if __name__=='__main__': main()
