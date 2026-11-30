"""R5 local simulator of one authoritative trust root, NOT a deployed trust service.
No external effects. Root DB and witness/registrar custody are assumed trusted.
"""
import os, sqlite3, time
from contextlib import closing, contextmanager
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey, Ed25519PrivateKey
import pure as p
import oracle4
from single import seal

MAX_AUTHORITIES = 16
MAX_AGE_NS = 1_000_000_000

class TrustRoot:
    def __init__(self, path, root_id, registrar, witnesses, clock=time.time_ns):
        self.path=Path(path).absolute(); p.require(not self.path.is_symlink(),'symlink')
        p.hexd(root_id,64); p.hexd(registrar,64)
        self.root_id=root_id; self.registrar=registrar
        self._registrar=Ed25519PublicKey.from_public_bytes(bytes.fromhex(registrar))
        self._witnesses=dict(witnesses); self._clock=clock
    @classmethod
    def create(cls,path,root_id,registrar,witnesses,clock=time.time_ns):
        obj=cls(path,root_id,registrar,witnesses,clock)
        fd=os.open(obj.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(obj._db()) as db:
            db.executescript('BEGIN IMMEDIATE; CREATE TABLE meta(root TEXT, registrar TEXT); CREATE TABLE registry(namespace TEXT PRIMARY KEY, instance TEXT UNIQUE NOT NULL, pin TEXT UNIQUE NOT NULL, registration BLOB NOT NULL); CREATE TABLE ledger(namespace TEXT NOT NULL REFERENCES registry(namespace), seq INTEGER NOT NULL, tx TEXT NOT NULL, request BLOB NOT NULL, receipt BLOB NOT NULL, PRIMARY KEY(namespace,seq), UNIQUE(namespace,tx));')
            db.execute('INSERT INTO meta VALUES(?,?)',(root_id,registrar)); db.commit()
        return obj
    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        db.execute('PRAGMA synchronous=FULL'); db.execute('PRAGMA foreign_keys=ON'); return db
    @contextmanager
    def _transaction(self,write=False):
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            p.require(db.execute('SELECT root,registrar FROM meta').fetchall()==[(self.root_id,self.registrar)],'root identity mismatch')
            yield db
            if write: db.commit()
    def _registration(self,raw):
        packet=p.parse(raw); p.require(p.encode(packet)==raw,'canonical registration')
        b=p.exact(p.verify(self._registrar,'r5-registration',packet),('root','config'))
        p.require(b['root']==self.root_id,'registration root'); cfg=b['config']; p.validate_config(cfg)
        p.require(self.registrar not in cfg['keys'].values(),'registrar alias')
        return cfg
    def _registry(self,db):
        rows=db.execute('SELECT namespace,instance,pin,registration FROM registry ORDER BY namespace LIMIT ?', (MAX_AUTHORITIES+1,)).fetchall()
        p.require(len(rows)<=MAX_AUTHORITIES,'registry capacity'); keys=set(); result={}; instances=set()
        for ns,instance,pin,raw in rows:
            cfg=self._registration(raw); p.require((ns,instance,pin)==(cfg['namespace'],cfg['instance'],p.digest(cfg)),'registry binding')
            roles=set(cfg['keys'].values()); p.require(not keys.intersection(roles) and instance not in instances,'registry alias')
            keys.update(roles); instances.add(instance); result[ns]=(cfg,pin,raw)
        return result
    def register(self,raw):
        cfg=self._registration(raw); ns=cfg['namespace']; pin=p.digest(cfg)
        with self._transaction(True) as db:
            reg=self._registry(db)
            if ns in reg:
                p.require(reg[ns][2]==raw,'namespace conflict'); return pin
            p.require(len(reg)<MAX_AUTHORITIES,'registry capacity')
            for other,_,_ in reg.values():
                p.require(other['instance']!=cfg['instance'],'instance conflict')
                p.require(not set(other['keys'].values()).intersection(cfg['keys'].values()),'cross-authority key alias')
            self._witness(cfg)
            db.execute('INSERT INTO registry VALUES(?,?,?,?)',(ns,cfg['instance'],pin,raw)); return pin
    def _witness(self,cfg):
        k=self._witnesses.get(cfg['namespace']); p.require(isinstance(k,Ed25519PrivateKey) and p.public(k.public_key())==cfg['keys']['witness'],'witness custody'); return k
    def _read(self,db,ns):
        p.token(ns); reg=self._registry(db); p.require(ns in reg,'unregistered authority'); cfg,pin,_=reg[ns]
        rows=db.execute('SELECT seq,tx,request,receipt FROM ledger WHERE namespace=? ORDER BY seq LIMIT 257',(ns,)).fetchall()
        state=oracle4.audit(cfg,pin,[(pin,)],rows); return cfg,pin,rows,state
    def view(self,ns):
        """Read-only public input for an untrusted pure evaluator; no reserved authority."""
        with self._transaction() as db:
            cfg,pin,_,state=self._read(db,ns); now=p.num(self._clock()); p.require(now>=state['last'],'clock rollback')
            return p.encode(dict(root=self.root_id,config=cfg,state=state,observed=now))
    def lookup(self,ns,raw):
        with self._transaction() as db:
            cfg,_,rows,_=self._read(db,ns); req=p.exact(p.parse(raw),('approval','reports')); a=p.approved(cfg,req); canonical=p.encode(req)
            for _,tx,saved,receipt in rows:
                if tx==a['tx']:
                    p.require(saved==canonical,'transaction conflict'); return p.parse(receipt)
            return None
    def accept(self,ns,raw,proposal):
        """CAS on root-owned history; only verified committed root rows count as effects."""
        with self._transaction(True) as db:
            cfg,pin,rows,st=self._read(db,ns); req=p.exact(p.parse(raw),('approval','reports')); a=p.approved(cfg,req); raw=p.encode(req)
            p.require(len(raw)<=p.MAX_PACKET,'canonical size')
            for _,tx,saved,r in rows:
                if tx==a['tx']:
                    p.require(saved==raw,'transaction conflict'); return p.parse(r)
            p.require(len(rows)<p.MAX_RECORDS,'ledger capacity')
            body=p.parse(proposal); p.require(p.encode(body)==proposal,'canonical proposal'); observed=p.num(body.get('observed') if type(body) is dict else None)
            now=p.num(self._clock()); p.require(st['last']<=observed<=now and now-observed<=MAX_AGE_NS,'stale/future observation')
            # Independent oracle enforces exact history, request, sequence, semantics and budget.
            # Rebind unsigned observation to the trusted root clock, not the caller's chosen time.
            # If the decision changes across the time boundary, the oracle rejects it.
            seq=len(rows)+1; body['observed']=now
            predicted=oracle4.audit(cfg,pin,[(pin,)],rows,(seq,a['tx'],raw,p.encode(body)))
            p.require(predicted['records']==seq and predicted['head'] is None,'oracle result')
            if body['state']=='EFFECT_RECORDED': p.require(a['issued']<=now<a['expires'],'approval expiry at root')
            receipt=seal(self._witness(cfg),'r4-receipt',body); rr=p.encode(receipt)
            db.execute('INSERT INTO ledger VALUES(?,?,?,?,?)',(ns,seq,a['tx'],raw,rr))
            _,_,_,actual=self._read(db,ns); p.require(actual==dict(predicted,head=p.digest(receipt)),'post-insert mismatch')
            end=p.num(self._clock()); p.require(now<=end and end-observed<=MAX_AGE_NS,'clock or observation drift')
            if body['state']=='EFFECT_RECORDED': p.require(end<a['expires'],'approval expiry before commit')
            return receipt
