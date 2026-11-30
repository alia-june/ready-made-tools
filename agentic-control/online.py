"""v0.13 online witness: separate authoritative mock-effect receipts.
Legacy records are not v0.13 effects. No external execution or automatic repair.
"""
import os, secrets, sqlite3, threading, time, sys
from contextlib import closing
from pathlib import Path
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, integer, parse_action, Rejected
from verification import Verifier, schema, same, load
from recovery import RecoveryGate, META, RECOVER, WINDOW, MAX_RETIRED, fingerprint, meta_hash
from continuity import Continuity, STATE, EFFECT, RESPONSE
from trust_service import signed, verified, hexid
from anchored import public_key
from domains import identity, trusted_config, serve, exchange
from isolated import LIMIT

OBS=b'ac-online-witness-v1\0'
RPC=b'ac-online-rpc-v1\0'
REPAIR=b'ac-online-reconcile-v1\0'
MUTATIONS={'challenge','prepare','finalize','recover'}
MAX_REVISIONS=4096

def clone(x): return load(canonical(x))
def snap_hash(s): return digest('online-snapshot-v1',s)

class OnlineWitness:
    def __init__(self,path,key,gate_public,verifier,clock=time.time_ns):
        self.path=Path(path).resolve(); self.key=key; self.gate=gate_public; self.v=verifier; self.clock=clock
        raw=gate_public.public_bytes_raw()
        if key.public_key().public_bytes_raw() in [raw,*[k.public_bytes_raw() for k in [verifier.key,verifier.admin,*verifier.keys.values()]]] or raw in [k.public_bytes_raw() for k in [verifier.key,verifier.admin,*verifier.keys.values()]]: raise Rejected('key reuse')
        self.context=digest('continuity-context-v1',dict(verification=verifier.identity,key=raw.hex()))
    def db(self): return sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
    def inspect(self,s):
        schema(s,'state metadata'); h=schema(verified(self.gate,STATE,s['state']),'context head pending clock last history'); m=schema(verified(self.gate,META,s['metadata']),'context revision previous state ticket retired')
        same(h['context'],self.context); same(m['context'],self.context); same(m['state'],fingerprint(h)); integer(h['clock'],0,2**63-1); integer(m['revision'],0,MAX_REVISIONS); hexid(m['previous']); hexid(h['last']); hexid(h['history'])
        return clone(h),clone(m)
    def receipt(self,s,op,tx=None,evidence=None):
        h,m=self.inspect(s)
        return signed(self.key,OBS,dict(context=self.context,revision=m['revision'],snapshot=snap_hash(s),head=h['head'],operation=op,tx=tx,evidence=digest('online-journal-evidence-v1',evidence),status='WITNESSED_MOCK_EFFECT' if op=='finalize' else 'CHECKPOINT_OBSERVED',authorization=False))
    @classmethod
    def create(cls,path,key,gate_public,verifier,snapshot,**kw):
        w=cls(path,key,gate_public,verifier,**kw); h,m=w.inspect(snapshot)
        same(h,dict(context=w.context,head=verifier.genesis,pending=None,clock=h['clock'],last='0'*64,history=digest('continuity-history-v1',dict(head=verifier.genesis,events=[]))))
        if h['clock']<verifier.genesis['clock']: raise Rejected('genesis clock')
        same(m,dict(context=w.context,revision=0,previous='0'*64,state=fingerprint(h),ticket=None,retired={}))
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('CREATE TABLE journal (revision INTEGER PRIMARY KEY, snapshot BLOB NOT NULL, receipt BLOB NOT NULL, tx TEXT UNIQUE, evidence BLOB NOT NULL)'); db.execute('INSERT INTO journal VALUES(0,?,?,NULL,?)',(canonical(snapshot),canonical(w.receipt(snapshot,'genesis')),canonical(None)))
        return w
    def head(self,db):
        row=db.execute('SELECT revision,snapshot,receipt,evidence FROM journal ORDER BY revision DESC LIMIT 1').fetchone()
        if row is None: raise Rejected('missing witness state')
        s,e=load(row[1]),load(row[2]); h,m=self.inspect(s); b=verified(self.key.public_key(),OBS,e); same(b,self.receipt(s,b['operation'],b['tx'],load(row[3]))['body']); same(row[0],m['revision']); return s,e
    def transition(self,old,new,req,effect):
        h,m=self.inspect(old); nh,nm=self.inspect(new); op=req['op']; hexid(req['nonce']); now=integer(self.clock(),0,2**63-1); t=nh['clock']
        if not h['clock']<=t<=now: raise Rejected('witness clock')
        expected=clone(h); em=clone(m); expected['clock']=t; tx=None
        if op=='challenge':
            schema(req,'op nonce action'); a=parse_action(canonical(req['action'])); same(req['action'],asdict(a)); ticket=schema(nm['ticket'],'tx head action issued expires'); tx=hexid(ticket['tx'])
            if h['pending'] is not None or (m['ticket'] is not None and t<m['ticket']['expires']) or tx in m['retired'] or now>=t+WINDOW: raise Rejected('challenge denied')
            same(ticket,dict(tx=tx,head=digest('judgment-head-v1',h['head']),action=digest('action-v1',req['action']),issued=t,expires=t+WINDOW)); em['ticket']=ticket
        elif op=='prepare':
            schema(req,'op nonce tx action approval'); ticket=m['ticket']; tx=hexid(req['tx'])
            if h['pending'] is not None or ticket is None or tx in m['retired']: raise Rejected('prepare denied')
            end=Continuity.check_proposal(self,h,tx,req['action'],req['approval'],t)
            same(ticket['tx'],tx); same(ticket['action'],digest('action-v1',req['action'])); same(ticket['head'],digest('judgment-head-v1',h['head']))
            if not ticket['issued']<=req['approval']['body']['issued']<=t<=now<end<=ticket['expires']: raise Rejected('prepare window')
            expected['pending']=dict(tx=tx,action=req['action'],approval=req['approval'],prepared=t)
        elif op=='finalize':
            schema(req,'op nonce bundle'); p=h['pending']
            if p is None: raise Rejected('missing witnessed prepare')
            tx=p['tx']; end=Continuity.check_proposal(self,h,tx,p['action'],p['approval'],t)
            heads=self.v.replay(canonical(req['bundle'])); n=h['head']['seq']
            if len(heads)!=n+2: raise Rejected('history extension')
            same(heads[n],h['head']); ev=req['bundle']['events'][-1]; b=ev['receipt']['body']; same(b['tx'],tx); same(b['action'],p['action']); same(ev['evidence']['approval'],p['approval'])
            if not p['prepared']<=ev['evidence']['snapshot']['now']<=b['clock']<=t<=now<end: raise Rejected('witness finalization window')
            same(verified(self.gate,EFFECT,effect),dict(context=self.context,seq=n+1,tx=tx,head=heads[-1],previous=h['last'],status='MOCK_EFFECT_RECORDED',authorization=False,committed=t))
            expected.update(head=heads[-1],pending=None,last=digest('continuity-effect-v1',effect),history=digest('continuity-history-v1',req['bundle'])); em['ticket']=None
        elif op=='recover':
            schema(req,'op nonce command'); p=h['pending']
            if p is None or len(m['retired'])>=MAX_RETIRED: raise Rejected('retirement denied')
            tx=p['tx']; b=schema(verified(self.v.admin,RECOVER,req['command']),'context state metadata tx decision issued expires'); start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
            same(b,dict(context=self.context,state=fingerprint(h),metadata=meta_hash(old['metadata']),tx=tx,decision='RETIRE_NO_GATE_EFFECT',issued=start,expires=end))
            if not start<=t<=now<end or end-start>WINDOW or t<p['approval']['body']['expires']: raise Rejected('retirement window')
            em['retired'][tx]=req['command']; em['ticket']=None; expected['pending']=None
        else: raise Rejected('transition denied')
        if op!='finalize': same(effect,None)
        em.update(revision=m['revision']+1,previous=meta_hash(old['metadata']),state=fingerprint(expected)); same(nh,expected); same(nm,em)
        return tx
    def handle(self,role,req):
        if len(canonical(req))>LIMIT: raise Rejected('IPC limit')
        nonce=hexid(req['nonce']); op=req['op']
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); old,receipt=self.head(db)
            if op=='head' and role in ('gate','supervisor','operator'):
                schema(req,'op nonce'); result=receipt
            elif op=='receipt' and role in ('gate','supervisor','operator'):
                schema(req,'op nonce tx'); row=db.execute('SELECT receipt,evidence FROM journal WHERE tx=?',(hexid(req['tx']),)).fetchone()
                if row is None: raise Rejected('no witnessed effect')
                result=load(row[0]); b=verified(self.key.public_key(),OBS,result); same(b['tx'],req['tx']); same(b['status'],'WITNESSED_MOCK_EFFECT'); same(b['evidence'],digest('online-journal-evidence-v1',load(row[1])))
            elif op in ('advance','reconcile') and role=='gate':
                schema(req,'op nonce before snapshot transition effect'+(' command' if op=='reconcile' else '')); same(req['before'],snap_hash(old)); new=req['snapshot']; trans=req['transition']
                if op=='reconcile':
                    b=schema(verified(self.v.admin,REPAIR,req['command']),'context before after transition effect issued expires'); now=integer(self.clock(),0,2**63-1); start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
                    same(b,dict(context=self.context,before=req['before'],after=snap_hash(new),transition=digest('online-transition-v1',trans),effect=digest('online-effect-v1',req['effect']),issued=start,expires=end))
                    if not start<=now<end or end-start>WINDOW: raise Rejected('repair window')
                tx=self.transition(old,new,trans,req['effect']); _,m=self.inspect(new); result=self.receipt(new,trans['op'],tx,req)
                db.execute('INSERT INTO journal VALUES(?,?,?,?,?)',(m['revision'],canonical(new),canonical(result),tx if trans['op']=='finalize' else None,canonical(req))); db.commit()
            else: raise Rejected('witness operation denied')
        return signed(self.key,RPC,dict(nonce=nonce,request=digest('online-request-v1',req),result=result))

class WitnessClient:
    def __init__(self,key,transport): self.key=key; self.transport=transport
    def call(self,op,**kw):
        req=dict(op=op,nonce=secrets.token_hex(32),**kw)
        if len(canonical(req))>LIMIT: raise Rejected('IPC limit')
        try:
            env=self.transport(req); b=schema(verified(self.key,RPC,env),'nonce request result'); same(b['nonce'],req['nonce']); same(b['request'],digest('online-request-v1',req)); return verified(self.key,OBS,b['result'])
        except Exception as e: raise Rejected('witness unavailable or invalid') from e

def remote(endpoint,uid,key):
    def transport(req):
        e=exchange(endpoint,uid,req)
        if e.get('ok') is not True: raise Rejected('witness rejected')
        return e['result']
    return WitnessClient(key,transport)

class OnlineGate:
    """One service instance owns gate writes. Witness owns v0.13 effect status."""
    def __init__(self,gate,witness): self.g=gate; self.w=witness; self.lock=threading.RLock()
    def snapshot(self): return self.g.handle('supervisor',dict(op='checkpoint',nonce=secrets.token_hex(32)))['body']['result']
    def head(self):
        b=self.w.call('head'); same(b['context'],self.g.context); same(b['authorization'],False); return b
    def handle(self,role,req):
        if role not in ('controller','operator','supervisor'): raise Rejected('peer denied')
        with self.lock:
            op=req['op']; nonce=hexid(req['nonce']); before=self.snapshot(); head=self.head()
            if op=='reconcile':
                if role!='operator': raise Rejected('operator required')
                schema(req,'op nonce transition effect command')
                if head['snapshot']==snap_hash(before): raise Rejected('no outstanding transition')
                result=self.w.call('reconcile',before=head['snapshot'],snapshot=before,transition=req['transition'],effect=req['effect'],command=req['command']); same(result['snapshot'],snap_hash(before))
            elif op=='witness_head': schema(req,'op nonce'); result=head
            elif op=='checkpoint': schema(req,'op nonce'); result=before # inspection for signed reconciliation, not admission
            else:
                same(head['snapshot'],snap_hash(before))
                if op=='receipt':
                    schema(req,'op nonce tx'); result=self.w.call('receipt',tx=req['tx']); same(result['tx'],req['tx']); same(result['status'],'WITNESSED_MOCK_EFFECT')
                elif op=='status': result=self.g.handle(role,req)['body']['result']
                elif op in MUTATIONS:
                    # Preflight bound before touching local state (response size may still exceed cap).
                    if len(canonical(req))>LIMIT: raise Rejected('IPC limit')
                    local=self.g.handle(role,req)['body']['result']; after=self.snapshot(); result=self.w.call('advance',before=head['snapshot'],snapshot=after,transition=req,effect=local if op=='finalize' else None); same(result['snapshot'],snap_hash(after)); same(result['operation'],op)
                    if op!='finalize': result=local
                else: raise Rejected('operation denied')
            return signed(self.g.key,RESPONSE,dict(nonce=nonce,request=digest('continuity-request-v1',req),result=result))

def key_for(cfg):
    identity(cfg['uid']); p=Path(cfg['key']); st=p.stat()
    if st.st_uid!=cfg['uid'] or st.st_mode&0o077 or st.st_size!=32: raise Rejected('key ownership')
    return Ed25519PrivateKey.from_private_bytes(p.read_bytes())
def roles_for(cfg,names):
    roles={cfg[n+'_uid']:n for n in names}; ids=[cfg['uid'],*roles]
    if len(roles)!=len(names) or len(set(ids))!=len(ids) or any(type(i) is not int or i<=0 for i in ids): raise Rejected('distinct identities required')
    return roles
def service(mode,cfg):
    key=key_for(cfg); v=Verifier(cfg['config'],cfg['genesis'],cfg['judgment_public'])
    if mode=='witness':
        roles=roles_for(cfg,('gate','supervisor','operator')); w=OnlineWitness(cfg['state'],key,public_key(cfg['gate_public']),v)
        # Explicit offline provisioning only; service never creates missing witness state.
        with closing(w.db()) as db: w.head(db)
        handler=w.handle
    elif mode=='gate':
        roles=roles_for(cfg,('controller','operator','supervisor','witness')); roles.pop(cfg['witness_uid'])
        g=RecoveryGate(cfg['state'],key,v); w=remote(cfg['witness_socket'],cfg['witness_uid'],public_key(cfg['witness_public'])); handler=OnlineGate(g,w).handle
    else: raise Rejected('service mode')
    serve(cfg['socket'],set(roles),lambda uid,req:handler(roles[uid],req))
if __name__=='__main__': service(sys.argv[1],trusted_config(sys.argv[2]))
