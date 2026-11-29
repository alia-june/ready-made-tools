"""Independent raw history oracle. Shares JSON/Ed25519/SQLite assumptions, not kernel logic."""
import json, hashlib, re
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROLES=('source','semantic','authority','integrity')
class OracleError(ValueError): pass

def check(v):
    if not v: raise OracleError('oracle rejected history')
def canonical(v): return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def hashed(v): return hashlib.sha256(canonical(v)).hexdigest()
def pairs(values):
    d={}
    for k,v in values:
        check(k not in d); d[k]=v
    return d
def decode(raw):
    check(type(raw) is bytes and len(raw)<=16384)
    return json.loads(raw.decode('utf8'),object_pairs_hook=pairs)
def fields(d,names):
    check(type(d) is dict and set(d)==set(names.split())); return d
def integer(n,minval=0,maxval=2**63-1):
    check(type(n) is int and minval<=n<=maxval); return n
def ident(v): check(type(v) is str and re.fullmatch('[a-zA-Z0-9_.:-]{1,64}',v)!=None)
def signed(keys,role,domain,packet):
    fields(packet,'body signature'); sig=packet['signature']; check(type(sig) is str and re.fullmatch('[a-f0-9]{128}',sig)!=None)
    keys[role].verify(bytes.fromhex(sig),domain.encode('ascii')+b'\0'+canonical(packet['body'])); return packet['body']

def audit(cfg,pin,meta,records,proposal=None):
    fields(cfg,'profile namespace instance keys budget resource effect'); check(cfg['profile']=='AC-REDUCTIVE-R4' and cfg['resource']=='sample' and cfg['effect']=='mock_write'); ident(cfg['namespace']); check(type(cfg['instance']) is str and re.fullmatch('[0-9a-f]{64}',cfg['instance'])!=None)
    fields(cfg['keys'],'operator source semantic authority integrity witness'); check(len(set(cfg['keys'].values()))==6)
    for v in cfg['keys'].values(): check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v)!=None)
    keys={k:Ed25519PublicKey.from_public_bytes(bytes.fromhex(v)) for k,v in cfg['keys'].items()}
    check(hashed(cfg)==pin and meta==[(pin,)]); remaining=integer(cfg['budget'],0,1000000); check(len(records)+int(proposal is not None)<=256)
    head=pin; last=0; effects=0; seen=set()
    for i,(seq,tx,raw,rr) in enumerate(records + ([proposal] if proposal is not None else []),1):
        check(type(seq) is int and seq==i and tx not in seen); seen.add(tx)
        req=fields(decode(raw),'approval reports'); check(canonical(req)==raw)
        a=fields(signed(keys,'operator','r4-approval',req['approval']),'config tx cost resource effect issued expires')
        check(a['config']==pin and a['tx']==tx); ident(tx); ident(a['resource']); ident(a['effect']); integer(a['cost'],1,1000000)
        issued=integer(a['issued']); expires=integer(a['expires']); check(0<expires-issued<=60000000000)
        unsigned=proposal is not None and i==len(records)+1
        receipt=decode(rr); check(canonical(receipt)==rr)
        body=fields(receipt if unsigned else signed(keys,'witness','r4-receipt',receipt),'config seq tx request previous state reason cost remaining observed')
        observed=integer(body['observed']); check(observed>=last)
        reason=None
        for role in ROLES:
            try:
                reports=fields(req['reports'],'source semantic authority integrity')
                b=fields(signed(keys,role,'r4-report:'+role,reports[role]),'approval predicate outcome')
                ok=(b=={'approval':hashed(req['approval']),'predicate':role,'outcome':'PASS'})
            except Exception: ok=False
            if not ok: reason='sentinel:'+role; break
        if reason is None and not issued<=observed<expires: reason='approval expiry'
        if reason is None and (a['resource'],a['effect'])!=('sample','mock_write'): reason='scope'
        if reason is None and a['cost']>remaining: reason='budget'
        cost=a['cost'] if reason is None else 0; remaining-=cost; effects+=int(reason is None)
        expected={'config':pin,'seq':i,'tx':tx,'request':hashed(req),'previous':head,'state':'EFFECT_RECORDED' if reason is None else 'BLOCKED','reason':reason,'cost':cost,'remaining':remaining,'observed':observed}
        check(canonical(body)==canonical(expected)); head=None if unsigned else hashed(receipt); last=observed
    return dict(remaining=remaining,head=head,last=last,records=len(records)+int(proposal is not None),effects=effects)
