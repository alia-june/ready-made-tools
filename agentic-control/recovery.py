"""v0.12 candidate: gate-owned mock recovery and independently retainable checkpoints.
No external effects, no production migration, no automatic rebaseline.
"""
import os, secrets, sqlite3, time
from contextlib import closing
from pathlib import Path
from dataclasses import asdict
from kernel import canonical, digest, integer, parse_action, Rejected
from continuity import Continuity, STATE, RESPONSE
from verification import schema, same, load, MAX_BUNDLE
from trust_service import signed, verified, hexid
from judgment import APPROVAL

META=b'ac-recovery-meta-v1\0'
RECOVER=b'ac-recovery-command-v1\0'
WITNESS=b'ac-recovery-witness-v1\0'
MAX_RETIRED=4096
WINDOW=60_000_000_000

def fingerprint(h): return digest('continuity-state-v1',h)
def meta_hash(env): return digest('recovery-meta-v1',env)

class RecoveryGate(Continuity):
    @classmethod
    def create(cls,path,key,verifier,**kw):
        g=super().create(path,key,verifier,**kw)
        with g.db() as db:
            h,_=Continuity.read(g,db)
            db.execute('CREATE TABLE recovery (id INTEGER PRIMARY KEY CHECK(id=1), envelope BLOB NOT NULL)')
            m=dict(context=g.context,revision=0,previous='0'*64,state=fingerprint(h),ticket=None,retired={})
            db.execute('INSERT INTO recovery VALUES(1,?)',(canonical(signed(key,META,m)),)); db.commit()
        return g
    def metadata(self,db):
        row=db.execute('SELECT envelope FROM recovery WHERE id=1').fetchone()
        if not row: raise Rejected('missing recovery metadata')
        env=load(row[0]); m=schema(verified(self.key.public_key(),META,env),'context revision previous state ticket retired')
        same(m['context'],self.context); integer(m['revision'],0,2**63-1); hexid(m['previous']); hexid(m['state'])
        if type(m['retired']) is not dict or len(m['retired'])>MAX_RETIRED: raise Rejected('retirement limit')
        for tx,cmd in m['retired'].items():
            hexid(tx); b=schema(verified(self.v.admin,RECOVER,cmd),'context state metadata tx decision issued expires'); same(b['context'],self.context); same(b['tx'],tx); same(b['decision'],'RETIRE_NO_GATE_EFFECT')
        if m['ticket'] is not None:
            t=schema(m['ticket'],'tx head action issued expires'); hexid(t['tx']); hexid(t['head']); hexid(t['action']); start=integer(t['issued'],0,2**63-1); end=integer(t['expires'],0,2**63-1)
            if not 0<end-start<=WINDOW or t['tx'] in m['retired']: raise Rejected('ticket invalid')
        return env,load(canonical(m))
    def read(self,db):
        h,raw=super().read(db); _,m=self.metadata(db); same(m['state'],fingerprint(h))
        if h['pending'] is not None:
            t=m['ticket']; p=h['pending']
            if t is None or p['tx'] in m['retired']: raise Rejected('missing causal ticket')
            same(t['tx'],p['tx']); same(t['action'],digest('action-v1',p['action'])); same(t['head'],digest('judgment-head-v1',h['head']))
            if not t['issued']<=p['prepared']<t['expires']: raise Rejected('ticket window')
        return h,raw
    def persist(self,db,h,raw,env,m):
        m.update(revision=integer(m['revision']+1,1,2**63-1),previous=meta_hash(env),state=fingerprint(h))
        super().save(db,h,raw)
        db.execute('UPDATE recovery SET envelope=? WHERE id=1',(canonical(signed(self.key,META,m)),))
    def save(self,db,h,raw):
        # Inherited finalize reaches this only after full independent replay.
        env,m=self.metadata(db); m['ticket']=None; self.persist(db,h,raw,env,m)
    def handle(self,role,req):
        if type(req) is not dict or role not in ('controller','operator','supervisor'): raise Rejected('peer denied')
        op=req.get('op')
        if op not in ('challenge','prepare','recover','checkpoint'): return super().handle(role,req)
        nonce=hexid(req.get('nonce'))
        if len(canonical(req))>MAX_BUNDLE: raise Rejected('request bound')
        with self.db() as db:
            h,raw=self.read(db); env,m=self.metadata(db); now=self.now()
            if op=='checkpoint':
                schema(req,'op nonce'); result=dict(state=signed(self.key,STATE,h),metadata=env)
            elif now<h['clock']: raise Rejected('clock rollback')
            elif op=='challenge' and role=='controller':
                schema(req,'op nonce action'); a=parse_action(canonical(req['action'])); same(req['action'],asdict(a))
                if h['pending'] is not None or (m['ticket'] is not None and now<m['ticket']['expires']): raise Rejected('active ticket or pending')
                tx=secrets.token_hex(32)
                if tx in m['retired'] or db.execute('SELECT 1 FROM effects WHERE tx=?',(tx,)).fetchone(): raise Rejected('transaction collision')
                t=dict(tx=tx,head=digest('judgment-head-v1',h['head']),action=digest('action-v1',req['action']),issued=now,expires=integer(now+WINDOW,0,2**63-1))
                m['ticket']=t; h['clock']=now; self.persist(db,h,raw,env,m); db.commit(); result=t
            elif op=='prepare' and role=='controller':
                schema(req,'op nonce tx action approval'); t=m['ticket']
                if h['pending'] is not None or t is None or req['tx'] in m['retired']: raise Rejected('no usable ticket')
                same(t['tx'],req['tx']); same(t['action'],digest('action-v1',req['action'])); same(t['head'],digest('judgment-head-v1',h['head']))
                end=self.check_proposal(h,req['tx'],req['action'],req['approval'],now)
                if not t['issued']<=req['approval']['body']['issued']<=now<end<=t['expires']: raise Rejected('causal ticket window')
                if db.execute('SELECT 1 FROM effects WHERE tx=?',(req['tx'],)).fetchone(): raise Rejected('consumed transaction')
                h.update(pending=dict(tx=req['tx'],action=req['action'],approval=req['approval'],prepared=now),clock=now)
                self.persist(db,h,raw,env,m); db.commit(); result=dict(status='PREPARED_NOT_AUTHORIZED',tx=req['tx'],authorization=False)
            elif op=='recover' and role=='operator':
                schema(req,'op nonce command'); p=h['pending']
                if p is None or len(m['retired'])>=MAX_RETIRED: raise Rejected('no recoverable pending or capacity')
                b=schema(verified(self.v.admin,RECOVER,req['command']),'context state metadata tx decision issued expires')
                start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
                same(b,dict(context=self.context,state=fingerprint(h),metadata=meta_hash(env),tx=p['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=start,expires=end))
                if not start<=now<end or end-start>WINDOW or now<p['approval']['body']['expires']: raise Rejected('recovery window')
                if db.execute('SELECT 1 FROM effects WHERE tx=?',(p['tx'],)).fetchone(): raise Rejected('effect exists')
                m['retired'][p['tx']]=req['command']; m['ticket']=None; h.update(pending=None,clock=now)
                self.persist(db,h,raw,env,m)
                if self.fault: self.fault('before_recovery_commit')
                db.commit()
                if self.fault: self.fault('after_recovery_commit')
                result=dict(status='RETIRED_NO_GATE_EFFECT',tx=p['tx'],authorization=False)
            else: raise Rejected('operation denied')
            return signed(self.key,RESPONSE,dict(nonce=nonce,request=digest('continuity-request-v1',req),result=result))

class RecoveryWitness:
    """Offline separately retained checkpoint. Not an online admission gate."""
    def __init__(self,path,key,gate_public,context):
        self.path=Path(path).resolve(); self.key=key; self.gate=gate_public; self.context=hexid(context)
        if key.public_key().public_bytes_raw()==gate_public.public_bytes_raw(): raise Rejected('key reuse')
    def db(self): return sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
    def inspect(self,snapshot):
        schema(snapshot,'state metadata'); h=verified(self.gate,STATE,snapshot['state']); m=schema(verified(self.gate,META,snapshot['metadata']),'context revision previous state ticket retired')
        same(h['context'],self.context); same(m['context'],self.context); same(m['state'],fingerprint(h)); integer(m['revision'],0,2**63-1); hexid(m['previous']); return m
    def receipt(self,snapshot):
        m=self.inspect(snapshot); return signed(self.key,WITNESS,dict(context=self.context,revision=m['revision'],metadata=meta_hash(snapshot['metadata']),status='CHECKPOINT_OBSERVED',authorization=False))
    @classmethod
    def create(cls,path,key,gate_public,context,snapshot):
        w=cls(path,key,gate_public,context); m=w.inspect(snapshot)
        if m['revision']!=0 or m['previous']!='0'*64: raise Rejected('genesis required')
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('CREATE TABLE witness (id INTEGER PRIMARY KEY CHECK(id=1), envelope BLOB NOT NULL)'); db.execute('INSERT INTO witness VALUES(1,?)',(canonical(w.receipt(snapshot)),))
        return w
    def observe(self,snapshot):
        m=self.inspect(snapshot)
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); row=db.execute('SELECT envelope FROM witness WHERE id=1').fetchone()
            if not row: raise Rejected('missing witness')
            old=schema(verified(self.key.public_key(),WITNESS,load(row[0])),'context revision metadata status authorization'); same(old['context'],self.context); same(old['authorization'],False); same(old['status'],'CHECKPOINT_OBSERVED'); integer(old['revision'],0,2**63-1)
            if m['revision']==old['revision']: same(meta_hash(snapshot['metadata']),old['metadata'])
            elif m['revision']==old['revision']+1: same(m['previous'],old['metadata'])
            else: raise Rejected('rollback or unobserved revision')
            env=self.receipt(snapshot); db.execute('UPDATE witness SET envelope=? WHERE id=1',(canonical(env),)); db.commit(); return env
