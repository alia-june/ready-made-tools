"""Pure R4 evaluator: public inputs only, no store, clock, signing key or effect API."""
import hashlib, json, re
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.exceptions import InvalidSignature

ROLES = ('operator','source','semantic','authority','integrity','witness')
PREDICATES = ROLES[1:-1]
STAGES = ('source','semantic','authority','integrity','approval','budget','commit')
MAX_PACKET = 16384
MAX_WINDOW = 60_000_000_000
MAX_RECORDS = 256
class Block(ValueError): pass

def require(ok, reason):
    if not ok: raise Block(reason)
def encode(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'duplicate key'); result[k]=v
    return result

def parse(raw, limit=MAX_PACKET):
    require(type(raw) is bytes and len(raw)<=limit,'input limit')
    try: return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Block('nonfinite')))
    except (ValueError, TypeError, RecursionError, OverflowError) as e: raise Block('invalid encoding') from e

def exact(v, keys):
    require(type(v) is dict and set(v)==set(keys),'schema'); return v

def num(v, lo=0, hi=2**63-1):
    require(type(v) is int and lo<=v<=hi,'integer'); return v

def token(v):
    require(type(v) is str and re.fullmatch('[a-zA-Z0-9_.:-]{1,64}',v) is not None,'identifier'); return v

def hexd(v,n):
    require(type(v) is str and re.fullmatch('[0-9a-f]{%d}'%n,v) is not None,'hex'); return bytes.fromhex(v)

def digest(v): return hashlib.sha256(encode(v)).hexdigest()
def public(key): return key.public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def verify(key,domain,packet):
    exact(packet,('body','signature'))
    try: key.verify(hexd(packet['signature'],128),domain.encode()+b'\0'+encode(packet['body']))
    except (InvalidSignature,ValueError,TypeError) as e: raise Block('signature') from e
    return packet['body']

def validate_config(cfg):
    exact(cfg,('profile','namespace','instance','keys','budget','resource','effect'))
    require(cfg['profile']=='AC-REDUCTIVE-R4' and cfg['resource']=='sample' and cfg['effect']=='mock_write','profile')
    token(cfg['namespace']); hexd(cfg['instance'],64); num(cfg['budget'],0,1000000); exact(cfg['keys'],ROLES)
    for k in cfg['keys'].values(): hexd(k,64)
    require(len(set(cfg['keys'].values()))==len(ROLES),'role key alias')
    return {r:Ed25519PublicKey.from_public_bytes(hexd(cfg['keys'][r],64)) for r in ROLES}

def validate_checkpoint(cp,pin):
    exact(cp,('config','seq','head')); require(cp['config']==pin,'checkpoint config'); num(cp['seq'],0,MAX_RECORDS); hexd(cp['head'],64)
    if cp['seq']==0: require(cp['head']==pin,'genesis checkpoint')

def genesis(pin): return {'config':pin,'seq':0,'head':pin}

def advance_checkpoint(cp,receipt,cfg):
    """Trusted holder validates signed exact successor; does not itself prove full semantics."""
    pin=digest(cfg); validate_checkpoint(cp,pin); keys=validate_config(cfg)
    b=exact(verify(keys['witness'],'r4-receipt',receipt),('config','seq','tx','request','previous','state','reason','cost','remaining','observed'))
    require(b['config']==pin and type(b['seq']) is int and b['seq']==cp['seq']+1 and b['previous']==cp['head'],'receipt continuity')
    return {'config':pin,'seq':b['seq'],'head':digest(receipt)}


def approved(cfg, req):
    keys=validate_config(cfg)
    a=exact(verify(keys['operator'],'r4-approval',req['approval']),('config','tx','cost','resource','effect','issued','expires'))
    require(a['config']==digest(cfg),'approval config'); token(a['tx']); num(a['cost'],1,1000000); token(a['resource']); token(a['effect'])
    issued=num(a['issued']); expires=num(a['expires']); require(issued<expires<=issued+MAX_WINDOW,'approval window'); return a

def propose(cfg_bytes, raw, state_bytes, observed):
    """A deterministic function of canonical bytes and explicit logical time.
    Returns immutable canonical bytes, not authorization or a signed receipt.
    Caller must independently establish current state and time.
    """
    cfg=parse(cfg_bytes); keys=validate_config(cfg); pin=digest(cfg)
    req=exact(parse(raw),('approval','reports')); a=approved(cfg,req)
    require(encode(req)==raw,'canonical request required')
    st=exact(parse(state_bytes),('remaining','head','last','records','effects'))
    remaining=num(st['remaining'],0,cfg['budget']); hexd(st['head'],64)
    n=num(st['records'],0,MAX_RECORDS-1); num(st['effects'],0,n); last=num(st['last']); now=num(observed)
    require(now>=last,'clock rollback')
    reason=None
    for role in PREDICATES:
        try:
            reports=exact(req['reports'],PREDICATES)
            b=exact(verify(keys[role],'r4-report:'+role,reports[role]),('approval','predicate','outcome'))
            ok=b==dict(approval=digest(req['approval']),predicate=role,outcome='PASS')
        except (Block,TypeError,ValueError,RecursionError,OverflowError): ok=False
        if not ok: reason='sentinel:'+role; break
    if reason is None and not a['issued']<=now<a['expires']: reason='approval expiry'
    if reason is None and (a['resource'],a['effect'])!=('sample','mock_write'): reason='scope'
    if reason is None and a['cost']>remaining: reason='budget'
    cost=a['cost'] if reason is None else 0
    return encode(dict(config=pin,seq=n+1,tx=a['tx'],request=digest(req),previous=st['head'],state='EFFECT_RECORDED' if reason is None else 'BLOCKED',reason=reason,cost=cost,remaining=remaining-cost,observed=now))
