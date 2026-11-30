"""v0.19 cutoff: authenticated reference witness; no remote service or real effects.
The witness accepts one pinned authority and one exact extension per transaction.
Trusted provisioning and independently protected witness storage are assumptions.
"""
import os, sqlite3, time
from pathlib import Path
from contextlib import closing
from kernel import canonical, digest, integer, Rejected
from verification import load, schema, same
from trust_service import signed, verified, hexid
from epoch import ZERO, pub

REQUEST=b'ac-cutoff-request-v1\0'
RESPONSE=b'ac-cutoff-response-v1\0'
STATE=b'ac-cutoff-state-v1\0'

class FinalWitness:
    def __init__(self,path,key,verifier,clock=time.time_ns,fault=None):
        self.path=Path(path).resolve(); self.key=key; self.verifier=verifier; self.clock=clock; self.fault=fault
        if pub(key.public_key())==pub(verifier.key.public_key()): raise Rejected('witness key reuse')
        self.identity=digest('cutoff-witness-v1',dict(authority=verifier.identity,source=verifier.pin,key=pub(key.public_key())))
    def now(self): return integer(self.clock(),0,2**63-1)
    def db(self):
        return sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
    @classmethod
    def provision(cls,path,key,verifier,**kw):
        w=cls(path,key,verifier,**kw)
        empty=dict(selection=None,records=[],receipts=[])
        state=verifier.verify_export(empty,ZERO)
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE checkpoint(id INTEGER PRIMARY KEY CHECK(id=1), bundle BLOB NOT NULL, seal BLOB NOT NULL)')
            db.execute('INSERT INTO checkpoint VALUES(1,?,?)',(canonical(empty),canonical(w.seal(empty,state,w.now())))); db.commit()
        return w
    def seal(self,bundle,state,now):
        return signed(self.key,STATE,dict(witness=self.identity,authority=self.verifier.identity,head=state['head'],seq=state['seq'],bundle=digest('cutoff-bundle-v1',bundle),observed=now,authorization=False))
    def read(self,db):
        row=db.execute('SELECT bundle,seal FROM checkpoint WHERE id=1').fetchone()
        if row is None: raise Rejected('missing checkpoint')
        bundle,seal=map(load,row); b=schema(verified(self.key.public_key(),STATE,seal),'witness authority head seq bundle observed authorization')
        same(b['witness'],self.identity); same(b['authority'],self.verifier.identity); same(b['authorization'],False)
        same(b['bundle'],digest('cutoff-bundle-v1',bundle)); integer(b['observed'],0,2**63-1)
        state=self.verifier.verify_export(bundle,b['head']); same(b['seq'],state['seq'])
        return bundle,seal,state
    def request_body(self,bundle,expected,nonce,issued,expires):
        return dict(witness=self.identity,authority=self.verifier.identity,expected=expected,bundle=digest('cutoff-bundle-v1',bundle),nonce=nonce,issued=issued,expires=expires)
    def response(self,nonce,seal):
        hexid(nonce); return signed(self.key,RESPONSE,dict(witness=self.identity,nonce=nonce,seal=seal))
    def observe(self,nonce):
        with closing(self.db()) as db:
            db.execute('BEGIN'); _,seal,_=self.read(db); return self.response(nonce,seal)
    def advance(self,bundle,request):
        bundle=load(canonical(bundle)); req=schema(verified(self.verifier.key.public_key(),REQUEST,request),'witness authority expected bundle nonce issued expires')
        hexid(req['expected']); hexid(req['nonce']); issued=integer(req['issued'],0,2**63-1); expires=integer(req['expires'],0,2**63-1)
        same(req,self.request_body(bundle,req['expected'],req['nonce'],issued,expires))
        if not issued<expires<=issued+60_000_000_000: raise Rejected('request window')
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); old,seal,state=self.read(db)
            same(state['head'],req['expected'])
            schema(bundle,'selection records receipts')
            if type(bundle['records']) is not list or type(bundle['receipts']) is not list or len(bundle['records'])!=len(old['records'])+1 or len(bundle['receipts'])!=len(old['receipts'])+1: raise Rejected('not exact extension')
            same(bundle['records'][:-1],old['records']); same(bundle['receipts'][:-1],old['receipts'])
            if old['selection'] is not None: same(bundle['selection'],old['selection'])
            head=digest('fenced-receipt-v1',bundle['receipts'][-1]); new=self.verifier.verify_export(bundle,head)
            same(new['seq'],state['seq']+1)
            # Historical signature verification is not fresh authorization. Require the
            # original action/selection windows still to hold at witness acceptance.
            record=bundle['records'][-1]['body']; deadline=min(expires,record['command']['body']['expires'])
            if new['seq']==0: deadline=min(deadline,bundle['selection']['command']['body']['expires'])
            else: deadline=min(deadline,record['bundle']['events'][-1]['evidence']['approval']['body']['expires'])
            now=self.now()
            if not max(issued,seal['body']['observed'],new['clock'])<=now<deadline: raise Rejected('witness acceptance expired or clock rollback')
            newseal=self.seal(bundle,new,now); db.execute('UPDATE checkpoint SET bundle=?,seal=? WHERE id=1',(canonical(bundle),canonical(newseal)))
            if self.fault: self.fault('before_commit')
            if not now<=self.now()<deadline: raise Rejected('expired before witness commit')
            db.commit()
            if self.fault: self.fault('after_commit')
            return self.response(req['nonce'],newseal)

def verify_response(key,identity,nonce,reply):
    hexid(nonce); b=schema(verified(key,RESPONSE,reply),'witness nonce seal'); same(b['witness'],identity); same(b['nonce'],nonce)
    s=schema(verified(key,STATE,b['seal']),'witness authority head seq bundle observed authorization'); same(s['witness'],identity); same(s['authorization'],False)
    return s

class WitnessedBoundary:
    """Local orchestration only. Direct authority writes are candidates, not v0.19 effects."""
    def __init__(self,authority,witness,nonce_factory=None):
        import secrets
        self.authority=authority; self.witness=witness; self.nonce_factory=nonce_factory or (lambda:secrets.token_hex(32))
        same(authority.identity,witness.verifier.identity)
        self.key=witness.key.public_key(); self.identity=witness.identity
    def checkpoint(self):
        n=self.nonce_factory(); s=verify_response(self.key,self.identity,n,self.witness.observe(n)); same(s['authority'],self.authority.identity); return s
    def aligned(self):
        s=self.checkpoint(); same(self.authority.head()['head'],s['head']); return s
    def publish_candidate(self,previous):
        # No automatic catch-up: caller must retain exact previous witnessed head.
        same(self.checkpoint()['head'],previous)
        bundle=self.authority.export(); now=self.witness.now(); n=self.nonce_factory()
        req=signed(self.authority.key,REQUEST,self.witness.request_body(bundle,previous,n,now,now+60_000_000_000))
        s=verify_response(self.key,self.identity,n,self.witness.advance(bundle,req)); same(s['head'],self.authority.head()['head']); return s
    def select(self,desc,genesis,cmd):
        s=self.aligned(); self.authority.select(desc,genesis,cmd,s['head']); return self.publish_candidate(s['head'])
    def accept(self,record,fence):
        s=self.aligned(); self.authority.accept(record,fence,s['head']); return self.publish_candidate(s['head'])
