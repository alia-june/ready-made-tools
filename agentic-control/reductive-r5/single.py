"""Single authoritative ledger. Trusted host, mock effects only; no candidate store."""
import os, sqlite3, time
from contextlib import closing
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pure as p
import oracle4

# Signing functions reside outside the pure evaluator. These helpers are test/provisioner utilities.
def seal(key,domain,body):
    return {'body':body,'signature':key.sign(domain.encode()+b'\0'+p.encode(body)).hex()}
def config(keys, budget, instance, namespace='synthetic-study'):
    """The public configuration must be pinned by the trusted provisioner."""
    return {'profile':'AC-REDUCTIVE-R4','namespace':namespace,'instance':instance,'keys':{r:p.public(k.public_key()) for r,k in keys.items()},'budget':budget,'resource':'sample','effect':'mock_write'}

def approval(keys,cfg,tx,cost,issued,expires,resource='sample',effect='mock_write'):
    return seal(keys['operator'],'r4-approval',dict(config=p.digest(cfg),tx=tx,cost=cost,resource=resource,effect=effect,issued=issued,expires=expires))
def report(key,role,approved,outcome='PASS'):
    return seal(key,'r4-report:'+role,dict(approval=p.digest(approved),predicate=role,outcome=outcome))
def packet(keys,approved):
    return p.encode({'approval':approved,'reports':{r:report(keys[r],r,approved) for r in p.PREDICATES}})

class Single:
    def __init__(self,root,cfg,pin,witness,clock=time.time_ns):
        root=Path(root); p.require(root.is_dir() and not root.is_symlink(),'trusted root')
        self.path=root.resolve()/'r4-authority.db'; p.require(not self.path.is_symlink(),'symlink store')
        self._cfg=p.encode(cfg); keys=p.validate_config(p.parse(self._cfg)); self.pin=pin
        p.require(pin==p.digest(p.parse(self._cfg)),'config pin')
        p.require(isinstance(witness,Ed25519PrivateKey) and p.public(witness.public_key())==p.parse(self._cfg)['keys']['witness'],'witness key')
        self._witness=witness; self._clock=clock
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
    def _read(self,db):
        meta=db.execute('SELECT pin FROM meta').fetchall(); rows=db.execute('SELECT seq,tx,request,receipt FROM ledger ORDER BY seq LIMIT 257').fetchall()
        state=oracle4.audit(p.parse(self._cfg),self.pin,meta,rows)
        return meta,rows,state
    def _match(self,cp,st):
        p.validate_checkpoint(cp,self.pin); p.require(cp['seq']==st['records'] and cp['head']==st['head'],'checkpoint mismatch')
    def _request(self,raw):
        req=p.exact(p.parse(raw),('approval','reports')); a=p.approved(p.parse(self._cfg),req); raw=p.encode(req)
        p.require(len(raw)<=p.MAX_PACKET,'canonical size'); return raw,a
    def snapshot(self,cp):
        with closing(self._db()) as db:
            db.execute('BEGIN'); _,_,st=self._read(db); self._match(cp,st); return st
    def recover(self,raw,cp):
        raw,a=self._request(raw); p.validate_checkpoint(cp,self.pin)
        with closing(self._db()) as db:
            db.execute('BEGIN'); _,rows,st=self._read(db)
            p.require(st['records']==cp['seq']+1,'not exact extension')
            _,tx,saved,r=rows[-1]; body=p.parse(r)['body']
            p.require(tx==a['tx'] and saved==raw and body['previous']==cp['head'],'recovery binding'); return p.parse(r)
    def submit(self,raw,cp): return self._submit(raw,cp)
    def _submit(self,raw,cp,hook=None):
        # Hooks are trusted test instrumentation, not exposed across a security boundary.
        raw,a=self._request(raw); p.validate_checkpoint(cp,self.pin); cp=p.parse(p.encode(cp)); cfg=p.parse(self._cfg)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE'); meta,rows,st=self._read(db); self._match(cp,st)
            for _,tx,saved,r in rows:
                if tx==a['tx']:
                    p.require(saved==raw,'transaction conflict'); return p.parse(r)
            p.require(len(rows)<p.MAX_RECORDS,'capacity')
            if hook: hook('before_evaluation')
            now=p.num(self._clock()); proposed=p.propose(self._cfg,raw,p.encode(st),now)
            if hook: hook('after_evaluation')
            p.require(type(proposed) is bytes,'proposal type')
            body=p.parse(proposed); p.require(p.encode(body)==proposed and type(body['observed']) is int and body['observed']==now,'proposal time/canonical binding')
            # Independent reconstruction of the proposed UNSIGNED transition, before signing.
            candidate=(len(rows)+1,a['tx'],raw,proposed)
            predicted=oracle4.audit(cfg,self.pin,meta,rows,candidate)
            p.require(predicted['records']==len(rows)+1 and predicted['head'] is None,'oracle candidate result')
            receipt=seal(self._witness,'r4-receipt',body); rr=p.encode(receipt)
            db.execute('INSERT INTO ledger VALUES(?,?,?,?)',(len(rows)+1,a['tx'],raw,rr))
            if hook: hook('before_commit')
            _,_,actual=self._read(db)
            p.require(actual==dict(predicted,head=p.digest(receipt)),'post-insert disagreement')
            commit_check=p.num(self._clock()); p.require(commit_check>=now,'clock rollback')
            if body['state']=='EFFECT_RECORDED': p.require(commit_check<a['expires'],'expired before commit')
            db.commit()
            if hook: hook('after_commit')
            return receipt
