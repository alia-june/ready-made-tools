"""Independent checkpoint/journal candidate. Continuity attestation, not semantic authorization.
Trusted provisioning and host; mock effects only. Pending transitions never auto-finalize.
"""
import json, os, re, secrets, sqlite3, sys, time
from contextlib import closing, contextmanager
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from anchored import ADMIN_DOMAIN, public_key, MAX_STATE
from domains import DomainKernel, controller, identity, trusted_config, serve, exchange
from durable import DurableKernel, dump
from kernel import canonical, digest, Rejected, pairs

DOMAIN=b'ac-trust-response-v1\0'
EVENT=b'ac-trust-event-v1\0'
MAX_EVENTS=10000

def hexid(x,n=64):
    if type(x) is not str or not re.fullmatch('[0-9a-f]{%d}'%n,x): raise Rejected('invalid identifier')
    return x

def signed(key,domain,body):
    return {'body':body,'signature':key.sign(domain+canonical(body)).hex()}

def verified(key,domain,env):
    try:
        if type(env) is not dict or set(env)!={'body','signature'} or type(env['body']) is not dict: raise ValueError('envelope')
        key.verify(bytes.fromhex(hexid(env['signature'],128)),domain+canonical(env['body']))
        return env['body']
    except Exception as e: raise Rejected('invalid trust signature') from e

class Journal:
    """One independently owned SQLite transaction protects head and append-only events.
    Not immutable against trust-service owner or host rollback. No generic write API.
    """
    def __init__(self,path,key,clock=time.time_ns):
        self.path=Path(path).resolve(); self.key=key; self.clock=clock
    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=3)) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); yield db
    @classmethod
    def create(cls,path,key,*,fingerprint,admin,manifest):
        hexid(fingerprint); hexid(manifest); public_key(admin)
        j=cls(path,key); fd=os.open(j.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with j.db() as db:
            db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, receipt BLOB NOT NULL)')
            db.execute('CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), payload BLOB NOT NULL)')
            db.execute('CREATE TABLE transactions (tx TEXT PRIMARY KEY)')
            h=dict(seq=0,fingerprint=fingerprint,admin=admin,manifest=manifest,pending=None,event='0'*64,events=0)
            j.append(db,h,'GENESIS',{'fingerprint':fingerprint,'admin':admin,'manifest':manifest}); db.execute('INSERT INTO head VALUES(1,?)',(canonical(h),)); db.commit()
        return j
    def append(self,db,h,kind,data):
        if h['events']>=MAX_EVENTS: raise Rejected('journal capacity exhausted')
        body=dict(index=h['events'],previous=h['event'],kind=kind,data=data)
        env=signed(self.key,EVENT,body); raw=canonical(env)
        db.execute('INSERT INTO events VALUES(?,?)',(body['index'],raw)); h['event']=digest('trust-event-v1',env); h['events']+=1
        return env
    def load(self,db):
        row=db.execute('SELECT payload FROM head WHERE id=1').fetchone()
        if not row: raise Rejected('trust head missing')
        h=json.loads(row[0],object_pairs_hook=pairs)
        last=db.execute('SELECT seq,receipt FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        if not last or last[0]!=h['events']-1 or digest('trust-event-v1',json.loads(last[1]))!=h['event']: raise Rejected('journal tail mismatch')
        return h
    def handle(self,role,req):
        if type(req) is not dict: raise Rejected('request object required')
        nonce=hexid(req.get('nonce')); op=req.get('op')
        with self.db() as db:
            h=self.load(db)
            if op=='head' and set(req)=={'op','nonce'}:
                result=h
            elif op=='event' and set(req)=={'op','nonce','index'} and type(req['index']) is int and 0<=req['index']<h['events']:
                row=db.execute('SELECT receipt FROM events WHERE seq=?',(req['index'],)).fetchone()
                if not row: raise Rejected('missing event')
                result=json.loads(row[0])
            elif role=='controller' and op=='prepare' and set(req)=={'op','nonce','expected','next','tx','session','command'}:
                if h['pending'] is not None or req['expected']!={k:h[k] for k in ('seq','fingerprint','admin','manifest','event')}: raise Rejected('stale or pending transition')
                new=hexid(req['next']); tx=hexid(req['tx']); session=hexid(req['session']) # session identifier, not authority
                if new==h['fingerprint']: raise Rejected('unchanged fingerprint')
                admin=h['admin']; cmd=req['command']
                if cmd is not None:
                    b=verified(public_key(admin),ADMIN_DOMAIN,cmd)
                    expected={k:h[k] for k in ('seq','fingerprint','admin','manifest')}; expected['target_session']=session
                    if set(b)!={'head','operation','args','expires'} or b['head']!=expected or type(b['expires']) is not int or not self.clock()<b['expires']<=self.clock()+60_000_000_000: raise Rejected('administration binding')
                    if b['operation']=='rotate_admin':
                        if set(b['args'])!={'public_key'}: raise Rejected('rotation arguments')
                        admin=b['args']['public_key']; public_key(admin)
                if db.execute('SELECT 1 FROM transactions WHERE tx=?',(tx,)).fetchone(): raise Rejected('transaction replay')
                db.execute('INSERT INTO transactions VALUES(?)',(tx,))
                # The controller claims the candidate fingerprint; this is NOT proof of correctness.
                h['pending']=dict(tx=tx,old=h['fingerprint'],new=new,admin=admin,session=session,command_digest=None if cmd is None else digest('admin-command-v1',cmd))
                result=self.append(db,h,'PREPARED',h['pending']); db.execute('UPDATE head SET payload=? WHERE id=1',(canonical(h),)); db.commit()
            elif role=='controller' and op=='finalize' and set(req)=={'op','nonce','tx','prepared_event','observed'}:
                p=h['pending']
                if not p or req['tx']!=p['tx'] or req['prepared_event']!=h['event'] or req['observed']!=p['new']: raise Rejected('transition mismatch')
                h['seq']+=1; h['fingerprint']=p['new']; h['admin']=p['admin']; h['pending']=None
                result=self.append(db,h,'CONTROLLER_REPORTED_COMMIT',{'tx':p['tx'],'fingerprint':h['fingerprint'],'seq':h['seq']}); db.execute('UPDATE head SET payload=? WHERE id=1',(canonical(h),)); db.commit()
            else: raise Rejected('operation denied')
            return signed(self.key,DOMAIN,{'nonce':nonce,'request':digest('trust-request-v1',req),'result':result})

class TrustClient:
    def __init__(self,endpoint,uid,key): self.endpoint=endpoint; self.uid=uid; self.key=public_key(key)
    def call(self,op,**args):
        req=dict(op=op,nonce=secrets.token_hex(32),**args)
        try:
            env=exchange(self.endpoint,self.uid,req)
            if env.get('ok') is not True: raise Rejected('trust request blocked')
            body=verified(self.key,DOMAIN,env['result'])
            if body['nonce']!=req['nonce'] or body['request']!=digest('trust-request-v1',req): raise Rejected('trust response binding')
            return body['result']
        except Exception as e: raise Rejected('trust unavailable or rejected') from e
    def audit(self):
        h=self.call('head'); previous='0'*64
        for i in range(h['events']):
            env=self.call('event',index=i); b=verified(self.key,EVENT,env)
            if b['index']!=i or b['previous']!=previous: raise Rejected('journal chain mismatch')
            previous=digest('trust-event-v1',env)
        if previous!=h['event'] or self.call('head')!=h: raise Rejected('journal changed during audit')
        return {'status':'PENDING_RECONCILIATION' if h['pending'] else 'CHAIN_VERIFIED','head':h,'authorization':False}

class RemoteKernel(DomainKernel):
    """Replace local anchor operations with remote compare-and-swap journal.
    No automatic finalize after lost acknowledgement or crash; trusted review required.
    """
    def __init__(self,*args,trust,**kw):
        super().__init__(*args,**kw); self.trust=TrustClient(**trust)
    @classmethod
    def create(cls,*a,**kw): raise Rejected('independent provisioning required')
    def _remote_head(self):
        h=self.trust.call('head')
        if h['pending'] is not None or h['manifest']!=self._pin or h['fingerprint']!=self._fingerprint(): raise Rejected('remote checkpoint mismatch or pending: quarantined')
        return h
    def head(self):
        h=self._remote_head(); return {**{k:h[k] for k in ('seq','fingerprint','admin','manifest')},'target_session':self._session}
    def _transaction(self,operation,*,observe=False,command=None):
        h=self._remote_head(); head={**{k:h[k] for k in ('seq','fingerprint','admin','manifest')},'target_session':self._session}
        if command is not None: self._validate_command(command,head)
        prepared=[]; tx=secrets.token_hex(32)
        def op(k):
            if not any(name=='ANCHOR_REQUIRED' for name,_ in k._audit): raise Rejected('anchor marker missing')
            result=operation(k)
            if command is not None: k._audit.append(('ADMIN_COMMAND',canonical(command).decode('ascii')))
            if len(canonical(dump(k)))>MAX_STATE: raise Rejected('state capacity exhausted')
            return result
        def verify(row):
            if self._row_fingerprint(row)!=h['fingerprint']: raise Rejected('state changed')
        def prepare(row):
            new=self._row_fingerprint(row)
            receipt=self.trust.call('prepare',expected={k:h[k] for k in ('seq','fingerprint','admin','manifest','event')},next=new,tx=tx,session=self._session,command=command)
            b=verified(self.trust.key,EVENT,receipt)
            if b['kind']!='PREPARED' or b['data']['tx']!=tx or b['data']['new']!=new: raise Rejected('invalid prepare receipt')
            prepared.append((new,digest('trust-event-v1',receipt))); self._fault('after_remote_prepare')
        result=DurableKernel._run(self,op,observe=observe,verify_row=verify,record_row=prepare)
        if not observe:
            new,event=prepared[0]; self._fault('before_remote_finalize')
            if self._fingerprint()!=new: raise Rejected('postcommit mismatch')
            receipt=self.trust.call('finalize',tx=tx,prepared_event=event,observed=new)
            b=verified(self.trust.key,EVENT,receipt)
            if b['kind']!='CONTROLLER_REPORTED_COMMIT' or b['data']['tx']!=tx or b['data']['fingerprint']!=new: raise Rejected('invalid finalize receipt')
            self._remote_head()
        else:
            if self._remote_head()!=h: raise Rejected('state changed during observation')
        return result

def service(cfg):
    identity(cfg['uid']); ids=[cfg[k] for k in ('uid','controller_uid','supervisor_uid')]
    if len(set(ids))!=3 or any(type(i) is not int or i<=0 for i in ids): raise Rejected('trust domain collision')
    p=Path(cfg['key']); st=p.stat()
    if st.st_uid!=cfg['uid'] or st.st_mode&0o077 or st.st_size!=32: raise Rejected('trust key ownership')
    key=Ed25519PrivateKey.from_private_bytes(p.read_bytes()); j=Journal(cfg['database'],key)
    def handler(uid,req): return j.handle('controller' if uid==cfg['controller_uid'] else 'supervisor',req)
    serve(cfg['socket'],set(ids[1:]),handler)

def main():
    if len(sys.argv)!=3: raise SystemExit(2)
    cfg=trusted_config(sys.argv[2])
    if sys.argv[1]=='trust': service(cfg)
    elif sys.argv[1]=='controller':
        from functools import partial
        if cfg['bootstrap'] is not False: raise Rejected('independent provisioning required')
        controller(cfg,kernel_class=partial(RemoteKernel,trust=cfg['trust']))
    else: raise SystemExit(2)
if __name__=='__main__': main()
