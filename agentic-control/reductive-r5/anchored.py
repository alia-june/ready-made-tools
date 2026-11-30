"""Standalone synthetic-only assurance profile. No production enforcement or predecessor import."""
import hashlib, json, os, re, sqlite3, time
from contextlib import closing
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey, Ed25519PrivateKey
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
def seal(key,domain,body):
    return {'body':body,'signature':key.sign(domain.encode()+b'\0'+encode(body)).hex()}
def verify(key,domain,packet):
    exact(packet,('body','signature'))
    try: key.verify(hexd(packet['signature'],128),domain.encode()+b'\0'+encode(packet['body']))
    except (InvalidSignature,ValueError,TypeError) as e: raise Block('signature') from e
    return packet['body']

def config(keys, budget, instance, namespace='synthetic-study'):
    """The public configuration must be pinned by the trusted provisioner."""
    return {'profile':'AC-REDUCTIVE-R2','namespace':namespace,'instance':instance,'keys':{r:public(k.public_key()) for r,k in keys.items()},'budget':budget,'resource':'sample','effect':'mock_write'}

def validate_config(cfg):
    exact(cfg,('profile','namespace','instance','keys','budget','resource','effect'))
    require(cfg['profile']=='AC-REDUCTIVE-R2' and cfg['resource']=='sample' and cfg['effect']=='mock_write','profile')
    token(cfg['namespace']); hexd(cfg['instance'],64); num(cfg['budget'],0,1000000); exact(cfg['keys'],ROLES)
    for k in cfg['keys'].values(): hexd(k,64)
    require(len(set(cfg['keys'].values()))==len(ROLES),'role key alias')
    return {r:Ed25519PublicKey.from_public_bytes(hexd(cfg['keys'][r],64)) for r in ROLES}

def approval(keys,cfg,tx,cost,issued,expires,resource='sample',effect='mock_write'):
    return seal(keys['operator'],'r2-approval',dict(config=digest(cfg),tx=tx,cost=cost,resource=resource,effect=effect,issued=issued,expires=expires))
def report(key,role,approved,outcome='PASS'):
    return seal(key,'r2-report:'+role,dict(approval=digest(approved),predicate=role,outcome=outcome))

def packet(keys,approved):
    return encode({'approval':approved,'reports':{r:report(keys[r],r,approved) for r in PREDICATES}})

def validate_checkpoint(cp,pin):
    exact(cp,('config','seq','head')); require(cp['config']==pin,'checkpoint config'); num(cp['seq'],0,MAX_RECORDS); hexd(cp['head'],64)
    if cp['seq']==0: require(cp['head']==pin,'genesis checkpoint')

def genesis(pin): return {'config':pin,'seq':0,'head':pin}

def advance_checkpoint(cp,receipt,cfg):
    """Trusted holder validates signed exact successor; does not itself prove full semantics."""
    pin=digest(cfg); validate_checkpoint(cp,pin); keys=validate_config(cfg)
    b=exact(verify(keys['witness'],'r2-receipt',receipt),('config','seq','tx','request','previous','state','reason','cost','remaining','observed'))
    require(b['config']==pin and type(b['seq']) is int and b['seq']==cp['seq']+1 and b['previous']==cp['head'],'receipt continuity')
    return {'config':pin,'seq':b['seq'],'head':digest(receipt)}

class Anchored:
    """Trusted in-process host and SQLite file. Only one fresh fixed genesis; no external I/O effects.
    Private witness key and test hooks are not exposed to an untrusted process in this model.
    """
    def __init__(self,root,cfg,pin,witness,clock=time.time_ns):
        root=Path(root); require(root.is_dir() and not root.is_symlink(),'trusted root required'); self.path=root.resolve()/'authority.db'; require(not self.path.is_symlink(),'symlink store'); self._cfg=parse(encode(cfg)); self.keys=validate_config(self._cfg)
        require(pin==digest(self._cfg),'configuration pin mismatch'); self.pin=pin
        require(isinstance(witness,Ed25519PrivateKey) and public(witness.public_key())==self._cfg['keys']['witness'],'witness mismatch')
        self.witness=witness; self.clock=clock
    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        db.execute('PRAGMA synchronous=FULL'); return db
    @classmethod
    def provision(cls,root,cfg,pin,witness,clock=time.time_ns):
        obj=cls(root,cfg,pin,witness,clock)
        fd=os.open(obj.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(obj._db()) as db:
            db.executescript('BEGIN IMMEDIATE; CREATE TABLE meta(pin TEXT NOT NULL); CREATE TABLE ledger(seq INTEGER PRIMARY KEY, tx TEXT UNIQUE NOT NULL, request BLOB NOT NULL, receipt BLOB NOT NULL);')
            db.execute('INSERT INTO meta VALUES(?)',(pin,)); db.commit()
        return obj
    def _approved(self,approved):
        a=exact(verify(self.keys['operator'],'r2-approval',approved),('config','tx','cost','resource','effect','issued','expires'))
        require(a['config']==self.pin,'approval config'); token(a['tx']); num(a['cost'],1,1000000); token(a['resource']); token(a['effect'])
        issued=num(a['issued']); expires=num(a['expires']); require(issued<expires<=issued+MAX_WINDOW,'approval window'); return a
    def _predicate(self,req,role):
        try:
            reports=exact(req['reports'],PREDICATES)
            body=exact(verify(self.keys[role],'r2-report:'+role,reports[role]),('approval','predicate','outcome'))
            return body['approval']==digest(req['approval']) and body['predicate']==role and body['outcome']=='PASS'
        except (Block,TypeError,ValueError,RecursionError,OverflowError): return False
    def _reason(self,req,a,remaining,now):
        for role in PREDICATES:
            if not self._predicate(req,role): return 'sentinel:'+role
        if not (a['issued']<=now<a['expires']): return 'approval expiry'
        if (a['resource'],a['effect'])!=('sample','mock_write'): return 'scope'
        if a['cost']>remaining: return 'budget'
        return None
    def _history(self,db):
        require(db.execute('SELECT pin FROM meta').fetchall()==[(self.pin,)],'store pin')
        remaining=self._cfg['budget']; head=self.pin; previous=0; rows={}; effects=0
        for seq,tx,raw,receipt in db.execute('SELECT seq,tx,request,receipt FROM ledger ORDER BY seq'):
            require(seq==len(rows)+1 and seq<=MAX_RECORDS,'sequence'); req=exact(parse(raw),('approval','reports')); a=self._approved(req['approval']); require(tx==a['tx'],'transaction binding')
            r=parse(receipt); b=exact(verify(self.keys['witness'],'r2-receipt',r),('config','seq','tx','request','previous','state','reason','cost','remaining','observed'))
            now=num(b['observed']); require(now>=previous,'historical clock'); reason=self._reason(req,a,remaining,now)
            cost=a['cost'] if reason is None else 0; remaining-=cost
            expected=dict(config=self.pin,seq=seq,tx=tx,request=digest(req),previous=head,state='EFFECT_RECORDED' if reason is None else 'BLOCKED',reason=reason,cost=cost,remaining=remaining,observed=now)
            require(encode(b)==encode(expected),'invalid historical transition'); head=digest(r); previous=now; rows[tx]=(raw,r); effects+=int(reason is None)
        return remaining,head,previous,rows,effects
    def _checked_history(self,db):
        # A separate implementation reconstructs the same raw ledger, not our decisions.
        from oracle import audit
        internal=self._history(db)
        remaining,head,last,rows,effects=internal
        observed=audit(self._cfg,self.pin,db.execute('SELECT pin FROM meta').fetchall(),
                       db.execute('SELECT seq,tx,request,receipt FROM ledger ORDER BY seq').fetchall())
        require(observed==dict(remaining=remaining,head=head,last=last,records=len(rows),effects=effects),'oracle disagreement')
        return internal
    def _checkpoint(self,checkpoint,head,n):
        validate_checkpoint(checkpoint,self.pin)
        require(checkpoint['head']==head and checkpoint['seq']==n,'checkpoint mismatch')
    def snapshot(self,checkpoint):
        with closing(self._db()) as db:
            db.execute('BEGIN'); remaining,head,_,rows,effects=self._checked_history(db)
            self._checkpoint(checkpoint,head,len(rows))
            return dict(remaining=remaining,head=head,records=len(rows),effects=effects)
    def recover(self,raw,checkpoint):
        # Read-only: exactly one independently verified extension, bound to the lost request.
        req=exact(parse(raw),('approval','reports')); a=self._approved(req['approval']); normalized=encode(req)
        validate_checkpoint(checkpoint,self.pin)
        with closing(self._db()) as db:
            db.execute('BEGIN'); _,head,_,rows,_=self._checked_history(db)
            require(len(rows)==checkpoint['seq']+1,'not one extension')
            require(a['tx'] in rows,'missing recovery request')
            saved,receipt=rows[a['tx']]; b=receipt['body']
            require(saved==normalized and b['seq']==len(rows) and b['previous']==checkpoint['head'] and digest(receipt)==head,'recovery binding')
            return receipt
    def submit(self,raw,checkpoint): return self._submit(raw,checkpoint)
    def _submit(self,raw,checkpoint,hook=None):
        """Trusted test harness may inject a fault. No alternate effect route."""
        req=exact(parse(raw),('approval','reports')); a=self._approved(req['approval']); normalized=encode(req)
        require(len(normalized)<=MAX_PACKET,'normalized limit')
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE'); remaining,head,last,rows,_=self._checked_history(db)
            self._checkpoint(checkpoint,head,len(rows))
            if a['tx'] in rows:
                saved,receipt=rows[a['tx']]; require(saved==normalized,'transaction conflict'); return receipt
            require(len(rows)<MAX_RECORDS,'capacity')
            if hook: hook('after_history')
            # All authorization and ledger mutation share one transaction and fixed config.
            # Clock is sampled at the logical decision instant, not a hard wall-clock commit guarantee.
            now=num(self.clock()); require(now>=last,'clock rollback')
            reason=self._reason(req,a,remaining,now)
            if hook: hook('after_evaluation')
            # Recheck after any test interleaving, including expiry.
            now=num(self.clock()); require(now>=last,'clock rollback'); reason=self._reason(req,a,remaining,now)
            cost=a['cost'] if reason is None else 0
            body=dict(config=self.pin,seq=len(rows)+1,tx=a['tx'],request=digest(req),previous=head,state='EFFECT_RECORDED' if reason is None else 'BLOCKED',reason=reason,cost=cost,remaining=remaining-cost,observed=now)
            receipt=seal(self.witness,'r2-receipt',body)
            db.execute('INSERT INTO ledger VALUES(?,?,?,?)',(body['seq'],a['tx'],normalized,encode(receipt)))
            if hook: hook('before_commit')
            # Reconstruct the candidate, including the uncommitted row, before commit.
            self._checked_history(db)
            commit_check=num(self.clock()); require(commit_check>=now,'clock rollback')
            if reason is None: require(commit_check<a['expires'],'expired before commit')
            db.commit()
            if hook: hook('after_commit')
            return receipt
