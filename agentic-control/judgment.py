"""v0.9 reference: independently owned mock state, not a v0.8 migration.
Only an explicitly provisioned trusted service may instantiate this class.
No external effects, generic state writes, automatic reset, or real completion.
"""
import json, os, secrets, sqlite3, time, hashlib, sys
from pathlib import Path
from contextlib import closing, contextmanager
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, pairs, parse_action, Policy, Contract, Rejected, integer, ident
from trust_service import signed, verified, hexid
from anchored import public_key
from domains import identity, trusted_config, serve, exchange
from isolated import PREDICATES, filehash, WORKER, LIMIT

APPROVAL=b'ac-judgment-approval-v1\0'
REPORT=b'ac-isolated-report-v1\0'
RECEIPT=b'ac-judgment-receipt-v1\0'
RESPONSE=b'ac-judgment-response-v1\0'
MAX_EVENTS=1000

def obj(x, fields):
    if type(x) is not dict or set(x)!=set(fields.split()): raise Rejected('invalid object schema')
    return x

def policy_from(p):
    obj(p,'revision epoch permits denies required max_cost')
    return Policy(p['revision'],p['epoch'],tuple(map(tuple,p['permits'])),tuple(map(tuple,p['denies'])),tuple(p['required']),p['max_cost'])

def contract_from(c):
    obj(c,'revision scope required forbidden accepted')
    return Contract(c['revision'],tuple(c['scope']),tuple(c['required']),tuple(c['forbidden']),c['accepted'])

class Judgment:
    def __init__(self,path,key,*,config,evaluator,clock=time.time_ns,fault=None):
        self.path=Path(path).resolve(); self.key=key; self.clock=clock; self.evaluator=evaluator; self.fault=fault
        self.config=json.loads(canonical(config)); cfg=self.config
        obj(cfg,'deployment principal policy contract capacity admin manifest manifest_pin')
        hexid(cfg['deployment']); ident(cfg['principal']); integer(cfg['capacity']); public_key(cfg['admin'])
        self.p=policy_from(cfg['policy']); self.c=contract_from(cfg['contract'])
        if set(self.p.required)!=set(PREDICATES): raise Rejected('all four sentinels required')
        m=obj(cfg['manifest'],'protocol worker_sha256 public_keys'); hexid(m['worker_sha256']); hexid(cfg['manifest_pin'])
        if m['protocol']!='ac-isolated-v1' or hashlib.sha256(canonical(m)).hexdigest()!=cfg['manifest_pin'] or set(m['public_keys'])!=set(PREDICATES) or len(set(m['public_keys'].values()))!=4: raise Rejected('manifest mismatch')
        self.keys={p:public_key(v) for p,v in m['public_keys'].items()}
        self.pin=digest('judgment-config-v1',cfg)
    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); yield db
    @classmethod
    def create(cls,path,key,**kw):
        self=cls(path,key,**kw); fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with self.db() as db:
            db.execute('CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), data BLOB NOT NULL)')
            db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, tx TEXT UNIQUE NOT NULL, receipt BLOB NOT NULL, evidence BLOB NOT NULL)')
            h=dict(config=self.pin,seq=0,budget=self.config['capacity'],last='0'*64,clock=self.now())
            db.execute('INSERT INTO head VALUES(1,?)',(canonical(h),)); db.commit()
        return self
    def now(self): return integer(self.clock(),0,2**63-1)
    def head(self,db):
        row=db.execute('SELECT data FROM head WHERE id=1').fetchone()
        if not row: raise Rejected('missing head')
        h=obj(json.loads(row[0],object_pairs_hook=pairs),'config seq budget last clock')
        if h['config']!=self.pin: raise Rejected('configuration mismatch')
        integer(h['seq'],0,MAX_EVENTS); integer(h['budget'],0,self.config['capacity']); integer(h['clock'],0,2**63-1); hexid(h['last'])
        # Verify full signed chain and retained evidence, not just tail. Bounded by MAX_EVENTS.
        prev='0'*64; budget=self.config['capacity']; seq=0; last_clock=0
        for i,tx,raw,evidence in db.execute('SELECT seq,tx,receipt,evidence FROM events ORDER BY seq'):
            seq+=1; env=json.loads(raw,object_pairs_hook=pairs); b=verified(self.key.public_key(),RECEIPT,env)
            ev=json.loads(evidence,object_pairs_hook=pairs)
            if i!=seq or b['seq']!=i or b['tx']!=tx or b['previous']!=prev or b['config']!=self.pin or b['evidence']!=digest('judgment-evidence-v1',ev): raise Rejected('journal integrity')
            budget-=parse_action(canonical(b['action'])).cost
            if budget<0 or b['budget']!=budget or b['status']!='EXECUTED_UNVERIFIED': raise Rejected('journal conservation')
            if type(b['clock']) is not int or b['clock']<last_clock: raise Rejected('journal clock')
            last_clock=b['clock']; prev=digest('judgment-receipt-v1',env)
        if seq and h['clock']!=last_clock: raise Rejected('clock mismatch')
        if (seq,budget,prev)!=(h['seq'],h['budget'],h['last']): raise Rejected('head mismatch')
        return h
    def execute(self,db,h,req):
        obj(req,'op nonce tx action approval'); tx=hexid(req['tx']); a=parse_action(canonical(req['action'])); now=self.now()
        if now<h['clock'] or h['seq']>=MAX_EVENTS: raise Rejected('clock or capacity')
        if db.execute('SELECT 1 FROM events WHERE tx=?',(tx,)).fetchone(): raise Rejected('transaction consumed; query receipt')
        cfg=self.config; b=verified(public_key(cfg['admin']),APPROVAL,req['approval'])
        obj(b,'deployment config head tx action issued expires')
        if b['deployment']!=cfg['deployment'] or b['config']!=self.pin or b['head']!=digest('judgment-head-v1',h) or b['tx']!=tx or b['action']!=digest('action-v1',asdict(a)): raise Rejected('approval binding')
        issued=integer(b['issued'],0,2**63-1); expires=integer(b['expires'],0,2**63-1)
        if not issued<=now<expires or expires-issued>60_000_000_000: raise Rejected('approval window')
        checks=dict(source=True,semantic=self.c.accepted and self.c.consistent,authority=a.principal==cfg['principal'] and self.p.allows(a) and a.resource in self.c.scope and a.effect not in self.c.forbidden,integrity=True,approval=True,budget=a.cost<=h['budget'])
        if not all(checks.values()): raise Rejected('independent admission denied')
        ch=digest('contract-v1',cfg['contract']); ah=digest('action-v1',asdict(a))
        binding=dict(protocol='ac-ref-v1',deployment=cfg['deployment'],attempt=tx,epoch=self.p.epoch,action=ah,contract=ch,policy=digest('policy-v1',cfg['policy']),state=h['seq'],evidence=digest('evidence-v1',checks),issued=now,deadline=expires)
        snapshot=dict(action=asdict(a),contract=cfg['contract'],policy=cfg['policy'],principal=cfg['principal'],approval=dict(action_digest=ah,contract_digest=ch,deadline=expires),budget=h['budget'],healthy=True,registered=list(PREDICATES),deployment=cfg['deployment'],state=h['seq'],now=now)
        reports=[]
        for p in PREDICATES:
            r=dict(kind='evaluate',predicate=p,session=cfg['deployment'],manifest=cfg['manifest_pin'],challenge=secrets.token_hex(32),binding=binding,snapshot=snapshot)
            env=self.evaluator(p,json.loads(canonical(r)))
            expected={k:v for k,v in r.items() if k!='snapshot'}; expected['outcome']='PASS'
            if verified(self.keys[p],REPORT,env)!=expected: raise Rejected('sentinel denied or binding mismatch')
            reports.append(env)
        end=self.now()
        if not now<=end<expires: raise Rejected('approval expired during evaluation')
        evidence=dict(approval=req['approval'],snapshot=snapshot,reports=reports)
        body=dict(config=self.pin,seq=h['seq']+1,previous=h['last'],tx=tx,action=asdict(a),budget=h['budget']-a.cost,status='EXECUTED_UNVERIFIED',evidence=digest('judgment-evidence-v1',evidence),clock=end)
        env=signed(self.key,RECEIPT,body)
        db.execute('INSERT INTO events VALUES(?,?,?,?)',(body['seq'],tx,canonical(env),canonical(evidence)))
        new=dict(config=self.pin,seq=body['seq'],budget=body['budget'],last=digest('judgment-receipt-v1',env),clock=end)
        db.execute('UPDATE head SET data=? WHERE id=1',(canonical(new),))
        if self.fault: self.fault('before_commit')
        db.commit()
        if self.fault: self.fault('after_commit')
        return env
    def handle(self,role,req):
        if role not in ('controller','operator','supervisor') or type(req) is not dict: raise Rejected('peer denied')
        nonce=hexid(req.get('nonce')); op=req.get('op')
        if len(canonical(req))>LIMIT: raise Rejected('request limit')
        with self.db() as db:
            h=self.head(db)
            if op=='head': obj(req,'op nonce'); result=h
            elif op in ('receipt','evidence'):
                obj(req,'op nonce tx'); tx=hexid(req['tx']); row=db.execute('SELECT receipt,evidence FROM events WHERE tx=?',(tx,)).fetchone()
                if not row: raise Rejected('unknown transaction')
                result=json.loads(row[0 if op=='receipt' else 1])
            elif op=='execute' and role=='controller': result=self.execute(db,h,req)
            else: raise Rejected('operation denied')
            return signed(self.key,RESPONSE,dict(nonce=nonce,request=digest('judgment-request-v1',req),result=result))

def service(cfg):
    identity(cfg['uid']); roles={cfg['controller_uid']:'controller',cfg['operator_uid']:'operator',cfg['supervisor_uid']:'supervisor'}
    endpoints=cfg['endpoints']; ids=[cfg['uid'],*roles,*[x['uid'] for x in endpoints.values()]]
    if len(roles)!=3 or set(endpoints)!=set(PREDICATES) or len(set(ids))!=8 or any(type(i) is not int or i<=0 for i in ids): raise Rejected('domain identities')
    path=Path(cfg['key']); st=path.stat()
    if st.st_uid!=cfg['uid'] or st.st_mode&0o077 or st.st_size!=32: raise Rejected('key ownership')
    key=Ed25519PrivateKey.from_private_bytes(path.read_bytes()); conf=cfg['judgment']
    def evaluate(p,r):
        if filehash(WORKER)!=conf['manifest']['worker_sha256']: raise Rejected('worker build changed')
        ep=endpoints[p]; response=exchange(ep['socket'],ep['uid'],r)
        if response.get('ok') is not True: raise Rejected('sentinel unavailable')
        return response['result']
    j=Judgment(cfg['database'],key,config=conf,evaluator=evaluate)
    serve(cfg['socket'],set(roles),lambda uid,r:j.handle(roles[uid],r))

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit(2)
    service(trusted_config(sys.argv[1]))
