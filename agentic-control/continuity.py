"""v0.11 continuity gate: only this service's ledger defines protected mock effects.
Legacy Judgment events are candidate evidence, not effects in this domain.
Trusted host/provisioning; no external effects, reset, or automatic reconciliation.
"""
import os, secrets, sqlite3, time, sys
from pathlib import Path
from contextlib import closing, contextmanager
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, parse_action, integer, Rejected
from judgment import APPROVAL
from verification import Verifier, load, schema, same, MAX_BUNDLE
from trust_service import hexid, signed, verified
from anchored import public_key
from domains import identity, trusted_config, serve, exchange
from isolated import LIMIT

STATE=b'ac-continuity-state-v1\0'
EFFECT=b'ac-continuity-effect-v1\0'
RESPONSE=b'ac-continuity-response-v1\0'

class Continuity:
    def __init__(self,path,key,verifier,clock=time.time_ns,fault=None):
        self.path=Path(path).resolve(); self.key=key; self.v=verifier; self.clock=clock; self.fault=fault
        k=key.public_key().public_bytes_raw()
        if k in [x.public_bytes_raw() for x in [verifier.key,verifier.admin,*verifier.keys.values()]]: raise Rejected('key reuse')
        self.context=digest('continuity-context-v1',dict(verification=verifier.identity,key=k.hex()))
    def now(self): return integer(self.clock(),0,2**63-1)
    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); yield db
    @classmethod
    def create(cls,path,key,verifier,**kw):
        c=cls(path,key,verifier,**kw); fd=os.open(c.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with c.db() as db:
            db.execute('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), envelope BLOB NOT NULL, history BLOB NOT NULL)')
            db.execute('CREATE TABLE effects (seq INTEGER PRIMARY KEY, tx TEXT UNIQUE NOT NULL, envelope BLOB NOT NULL)')
            raw=canonical(dict(head=verifier.genesis,events=[])); h=dict(context=c.context,head=verifier.genesis,pending=None,clock=max(c.now(),verifier.genesis['clock']),last='0'*64,history=digest('continuity-history-v1',load(raw)))
            db.execute('INSERT INTO state VALUES(1,?,?)',(canonical(signed(key,STATE,h)),raw)); db.commit()
        return c
    def read(self,db):
        row=db.execute('SELECT envelope,history FROM state WHERE id=1').fetchone()
        if not row: raise Rejected('missing gate state')
        h=schema(verified(self.key.public_key(),STATE,load(row[0])),'context head pending clock last history')
        same(h['context'],self.context); integer(h['clock'],0,2**63-1)
        raw=row[1]; bundle=load(raw); same(h['history'],digest('continuity-history-v1',bundle)); heads=self.v.replay(raw); same(heads[-1],h['head'])
        prev='0'*64; n=0
        for seq,tx,envraw in db.execute('SELECT seq,tx,envelope FROM effects ORDER BY seq'):
            n+=1
            if n>=len(heads): raise Rejected('extra effect')
            env=load(envraw); b=schema(verified(self.key.public_key(),EFFECT,env),'context seq tx head previous status authorization committed')
            same(b,dict(context=self.context,seq=n,tx=bundle['events'][n-1]['receipt']['body']['tx'],head=heads[n],previous=prev,status='MOCK_EFFECT_RECORDED',authorization=False,committed=integer(b['committed'],0,2**63-1)))
            if seq!=n or tx!=b['tx'] or b['committed']<heads[n]['clock'] or b['committed']>h['clock']: raise Rejected('effect ledger integrity')
            prev=digest('continuity-effect-v1',env)
        same(n,h['head']['seq']); same(prev,h['last'])
        if h['pending'] is not None:
            p=schema(h['pending'],'tx action approval prepared'); self.check_proposal(h,p['tx'],p['action'],p['approval'],p['prepared']); integer(p['prepared'],0,h['clock'])
        return h,raw
    def check_proposal(self,h,tx,act,approval,now):
        hexid(tx); a=parse_action(canonical(act)); same(act,asdict(a)); cfg=self.v.config
        b=schema(verified(self.v.admin,APPROVAL,approval),'deployment config head tx action issued expires')
        start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
        same(b,dict(deployment=cfg['deployment'],config=self.v.pin,head=digest('judgment-head-v1',h['head']),tx=tx,action=digest('action-v1',act),issued=start,expires=end))
        if not start<=now<end or end-start>60_000_000_000: raise Rejected('approval window')
        if not (a.principal==cfg['principal'] and self.v.policy.allows(a) and self.v.contract.accepted and self.v.contract.consistent and a.resource in self.v.contract.scope and a.effect not in self.v.contract.forbidden and a.cost<=h['head']['budget']): raise Rejected('independent preflight denied')
        return end
    def save(self,db,h,raw):
        db.execute('UPDATE state SET envelope=?,history=? WHERE id=1',(canonical(signed(self.key,STATE,h)),raw))
    def handle(self,role,req):
        if role not in ('controller','supervisor','operator') or type(req) is not dict: raise Rejected('peer denied')
        nonce=hexid(req.get('nonce')); op=req.get('op')
        if len(canonical(req))>MAX_BUNDLE: raise Rejected('request bound')
        with self.db() as db:
            h,raw=self.read(db)
            if op=='status': schema(req,'op nonce'); result=h
            elif op=='receipt':
                schema(req,'op nonce tx'); tx=hexid(req['tx']); row=db.execute('SELECT envelope FROM effects WHERE tx=?',(tx,)).fetchone()
                if not row: raise Rejected('unknown effect')
                result=load(row[0])
            elif role=='controller' and op=='prepare':
                schema(req,'op nonce tx action approval'); now=self.now()
                if h['pending'] is not None or now<h['clock']: raise Rejected('pending or clock rollback')
                self.check_proposal(h,req['tx'],req['action'],req['approval'],now)
                if db.execute('SELECT 1 FROM effects WHERE tx=?',(req['tx'],)).fetchone(): raise Rejected('consumed transaction')
                h['pending']=dict(tx=req['tx'],action=req['action'],approval=req['approval'],prepared=now); h['clock']=now
                self.save(db,h,raw); db.commit(); result=dict(status='PREPARED_NOT_AUTHORIZED',tx=req['tx'],authorization=False)
            elif role=='controller' and op=='finalize':
                schema(req,'op nonce bundle'); p=h['pending']; now=self.now()
                if p is None or now<h['clock']: raise Rejected('no matching prepare or clock rollback')
                end=self.check_proposal(h,p['tx'],p['action'],p['approval'],now)
                newraw=canonical(req['bundle']); heads=self.v.replay(newraw); n=h['head']['seq']
                if len(heads)!=n+2: raise Rejected('exactly one transition required')
                same(heads[n],h['head']); event=req['bundle']['events'][-1]; b=event['receipt']['body']; ev=event['evidence']
                same(b['tx'],p['tx']); same(b['action'],p['action']); same(ev['approval'],p['approval'])
                finish=self.now()
                if not p['prepared']<=ev['snapshot']['now']<=b['clock']<=now<=finish<end: raise Rejected('live continuity window')
                env=signed(self.key,EFFECT,dict(context=self.context,seq=n+1,tx=p['tx'],head=heads[-1],previous=h['last'],status='MOCK_EFFECT_RECORDED',authorization=False,committed=finish))
                db.execute('INSERT INTO effects VALUES(?,?,?)',(n+1,p['tx'],canonical(env)))
                h.update(head=heads[-1],pending=None,clock=finish,last=digest('continuity-effect-v1',env),history=digest('continuity-history-v1',req['bundle']))
                self.save(db,h,newraw)
                if self.fault: self.fault('before_commit')
                db.commit()
                if self.fault: self.fault('after_commit')
                result=env
            else: raise Rejected('operation denied')
            return signed(self.key,RESPONSE,dict(nonce=nonce,request=digest('continuity-request-v1',req),result=result))

class Client:
    def __init__(self,endpoint,uid,key): self.endpoint=endpoint; self.uid=uid; self.key=public_key(key)
    def call(self,op,**kw):
        req=dict(op=op,nonce=secrets.token_hex(32),**kw)
        try:
            env=exchange(self.endpoint,self.uid,req)
            if env.get('ok') is not True: raise Rejected('gate rejected')
            b=schema(verified(self.key,RESPONSE,env['result']),'nonce request result'); same(b['nonce'],req['nonce']); same(b['request'],digest('continuity-request-v1',req)); return b['result']
        except Exception as e: raise Rejected('gate unavailable or invalid') from e

def service(cfg):
    identity(cfg['uid']); roles={cfg['controller_uid']:'controller',cfg['operator_uid']:'operator',cfg['supervisor_uid']:'supervisor'}
    ids=[cfg['uid'],*roles]
    if len(roles)!=3 or len(set(ids))!=4 or any(type(x) is not int or x<=0 for x in ids): raise Rejected('domain identities')
    path=Path(cfg['key']); st=path.stat()
    if st.st_uid!=cfg['uid'] or st.st_mode&0o077 or st.st_size!=32: raise Rejected('key ownership')
    key=Ed25519PrivateKey.from_private_bytes(path.read_bytes()); v=Verifier(cfg['config'],cfg['genesis'],cfg['judgment_public'])
    if cfg['bootstrap'] is True: c=Continuity.create(cfg['state'],key,v)
    elif cfg['bootstrap'] is False: c=Continuity(cfg['state'],key,v); c.handle('supervisor',dict(op='status',nonce=secrets.token_hex(32)))
    else: raise Rejected('explicit bootstrap required')
    serve(cfg['socket'],set(roles),lambda uid,r:c.handle(roles[uid],r))

if __name__=='__main__': service(trusted_config(sys.argv[1]))
