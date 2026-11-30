import hashlib, json, os, secrets, sqlite3, tempfile, unittest, time, subprocess, shutil, sys
from pathlib import Path
if sys.platform=="linux": import pwd
from dataclasses import asdict
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption
from kernel import Action, Policy, Contract, canonical, digest, Rejected
from isolated import PREDICATES, filehash, WORKER
from sentinel_worker import evaluate
from judgment import Judgment, APPROVAL, REPORT, RECEIPT, RESPONSE, signed, verified
import test_domains as d

def pub(k): return k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def nonce(): return secrets.token_hex(32)
A=asdict(Action('agent','write','sample',3))
def config(admin,keys,capacity=10):
    m=dict(protocol='ac-isolated-v1',worker_sha256=filehash(WORKER),public_keys={p:pub(k) for p,k in keys.items()})
    return dict(deployment=nonce(),principal='agent',policy=asdict(Policy(1,1,(('agent','write','sample'),),(),PREDICATES,5)),contract=asdict(Contract(1,('sample',),('write',),(),True)),capacity=capacity,admin=pub(admin),manifest=m,manifest_pin=hashlib.sha256(canonical(m)).hexdigest())
def request(admin,cfg,h,now,action=A,tx=None):
    tx=tx or nonce(); b=dict(deployment=cfg['deployment'],config=h['config'],head=digest('judgment-head-v1',h),tx=tx,action=digest('action-v1',action),issued=now,expires=now+10_000_000_000)
    return dict(op='execute',nonce=nonce(),tx=tx,action=dict(action),approval=signed(admin,APPROVAL,b))

class JudgmentTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.path=Path(t.name)/'state'; self.key=Ed25519PrivateKey.generate(); self.admin=Ed25519PrivateKey.generate(); self.keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; self.cfg=config(self.admin,self.keys); self.clock=1000; self.calls=[]; self.mode='normal'; self.j=Judgment.create(self.path,self.key,**self.kw())
    def kw(self): return dict(config=self.cfg,evaluator=self.evaluator,clock=lambda:self.clock)
    def evaluator(self,p,r):
        self.calls.append(p)
        b={k:v for k,v in r.items() if k!='snapshot'}; b['outcome']=evaluate(p,r['snapshot'],r['binding'])
        if self.mode=='deny': b['outcome']='FAIL'
        if self.mode=='challenge': b['challenge']=nonce()
        if self.mode=='stale': b['binding']['state']+=1
        if self.mode=='unavailable': raise Rejected('offline')
        if self.mode=='expire': self.clock+=20_000_000_000
        k=self.key if self.mode=='forge' else self.keys[p]
        return signed(k,REPORT,b)
    def call(self,op,role='controller',**kw): return self.send(dict(op=op,nonce=nonce(),**kw),role)
    def send(self,r,role='controller'):
        b=verified(self.key.public_key(),RESPONSE,self.j.handle(role,r)); self.assertEqual(b['nonce'],r['nonce']); self.assertEqual(b['request'],digest('judgment-request-v1',r)); return b['result']
    def req(self,**kw): return request(self.admin,self.cfg,self.call('head'),self.clock,**kw)
    def test_effect(self):
        r=self.req(); e=self.send(r); b=verified(self.key.public_key(),RECEIPT,e); self.assertEqual((b['status'],b['budget'],b['seq']),('EXECUTED_UNVERIFIED',7,1)); self.assertEqual(self.calls,list(PREDICATES)); self.assertEqual(self.call('receipt',tx=r['tx']),e); ev=self.call('evidence',tx=r['tx']); self.assertEqual(b['evidence'],digest('judgment-evidence-v1',ev)); self.assertEqual(len(ev['reports']),4)
    def test_fabricated_fingerprint(self):
        for op in ('prepare','finalize','rebase','reset','commit','update','delete'):
            with self.assertRaises(Rejected): self.call(op,next='f'*64)
    def test_extra_fields(self):
        r=self.req(); r['budget']=999
        with self.assertRaises(Rejected): self.send(r)
    def test_unsigned(self):
        r=self.req(); r['approval']=None
        with self.assertRaises(Rejected): self.send(r)
    def test_forged_operator(self):
        r=self.req(); r['approval']=signed(self.key,APPROVAL,r['approval']['body'])
        with self.assertRaises(Rejected): self.send(r)
    def test_action_substitution(self):
        r=self.req(); r['action']['cost']=1
        with self.assertRaises(Rejected): self.send(r)
    def test_tx_substitution(self):
        r=self.req(); r['tx']=nonce()
        with self.assertRaises(Rejected): self.send(r)
    def test_operator_cannot_override_policy(self):
        for a in (dict(A,resource='other'),dict(A,principal='other'),dict(A,cost=6),dict(A,effect='delete')):
            with self.assertRaises(Rejected): self.send(self.req(action=a))
        self.assertEqual(self.calls,[])
    def test_budget(self):
        for _ in range(3): self.send(self.req())
        with self.assertRaises(Rejected): self.send(self.req())
        self.assertEqual(self.call('head')['budget'],1)
    def test_stale_head(self):
        a,b=self.req(),self.req(); self.send(a)
        with self.assertRaises(Rejected): self.send(b)
    def test_replay(self):
        r=self.req(); self.send(r)
        with self.assertRaises(Rejected): self.send(r)
    def test_roles(self):
        r=self.req()
        for role in ('operator','supervisor','agent'):
            with self.assertRaises(Rejected): self.send(r,role)
    def test_expired(self):
        r=self.req(); self.clock+=10_000_000_000
        with self.assertRaises(Rejected): self.send(r)
    def test_clock_rollback(self):
        r=self.req(); self.clock-=1
        with self.assertRaises(Rejected): self.send(r)
    def test_sentinel_failure_modes(self):
        for mode in ('deny','challenge','stale','unavailable','forge','expire'):
            self.mode=mode
            with self.assertRaises(Rejected): self.send(self.req())
            self.assertEqual(self.call('head')['seq'],0)
    def test_before_commit(self):
        r=self.req(); self.j.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='before_commit' else None
        with self.assertRaises(RuntimeError): self.send(r)
        self.assertEqual(self.call('head')['seq'],0); self.j=Judgment(self.path,self.key,**self.kw()); self.send(r)
    def test_lost_ack(self):
        r=self.req(); self.j.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='after_commit' else None
        with self.assertRaises(RuntimeError): self.send(r)
        self.j=Judgment(self.path,self.key,**self.kw()); self.assertEqual(self.call('receipt',tx=r['tx'])['body']['status'],'EXECUTED_UNVERIFIED')
        with self.assertRaises(Rejected): self.send(r)
    def test_evidence_tamper(self):
        self.send(self.req())
        with sqlite3.connect(self.path) as db: db.execute('UPDATE events SET evidence=?',(b'{}',))
        with self.assertRaises(Rejected): self.call('head')
    def test_head_tamper(self):
        self.send(self.req()); h=self.call('head'); h['budget']=10
        with sqlite3.connect(self.path) as db: db.execute('UPDATE head SET data=?',(canonical(h),))
        with self.assertRaises(Rejected): self.call('head')
    def test_config_substitution(self):
        self.cfg['capacity']=100; self.j=Judgment(self.path,self.key,**self.kw())
        with self.assertRaises(Rejected): self.call('head')
    def test_concurrent_replay(self):
        r=self.req()
        def run(_):
            try: self.send(r); return True
            except Rejected: return False
        with ThreadPoolExecutor(max_workers=8) as ex: self.assertEqual(sum(ex.map(run,range(8))),1)
    def test_missing_sentinel_config(self):
        self.cfg['policy']['required']=('source',)
        with self.assertRaises(Rejected): Judgment(self.path,self.key,**self.kw())
    def test_explicit_no_completion(self):
        self.send(self.req())
        with self.assertRaises(Rejected): self.call('complete')

JUID=61009
@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux host required')
class JudgmentDomainTests(unittest.TestCase):
    def test_real_service(self):
        ids={JUID,*d.UIDS}
        for uid in ids:
            try: pwd.getpwuid(uid)
            except KeyError: continue
            self.skipTest('fixture UID assigned')
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&ids: self.skipTest('fixture UID active')
            except (OSError,StopIteration): pass
        with tempfile.TemporaryDirectory(prefix='ac-judgment-') as tmp:
            root=Path(tmp); root.chmod(0o755); code=root/'code'; code.mkdir(mode=0o755)
            for f in d.ROOT.glob('*.py'): shutil.copyfile(f,code/f.name); (code/f.name).chmod(0o644)
            procs=[]
            def directory(name,uid,mode):
                p=root/name; p.mkdir(); p.chmod(mode); os.chown(p,uid,uid); return p
            def keyfile(p,k,uid):
                p.write_bytes(k.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); p.chmod(0o600); os.chown(p,uid,uid)
            def start(uid,program,args,sock):
                p=subprocess.Popen(d.argv(uid,str(code/program),*map(str,args)),cwd=code,env=d.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); procs.append(p)
                for _ in range(150):
                    if p.poll() is not None: raise RuntimeError(p.stderr.read().decode())
                    if sock.exists(): return
                    time.sleep(.03)
                raise RuntimeError('startup timeout')
            def cfgfile(name,value):
                p=root/(name+'.json'); p.write_bytes(canonical(value)); p.chmod(0o644); return p
            def run(uid,script,*args):
                p=subprocess.run(d.argv(uid,'-c',script,*map(str,args)),cwd=code,env=d.ENV,capture_output=True,timeout=30); self.assertEqual(p.returncode,0,p.stderr.decode()); return p.stdout.decode().strip()
            admin=Ed25519PrivateKey.generate(); key=Ed25519PrivateKey.generate(); keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; cfg=config(admin,keys); endpoints={}
            try:
                for p,uid in zip(PREDICATES,d.EVAL):
                    k=directory('key-'+p,uid,0o700)/'key'; keyfile(k,keys[p],uid); sock=directory('sock-'+p,uid,0o711)/'rpc'; endpoints[p]=dict(uid=uid,socket=str(sock)); f=cfgfile(p,dict(uid=uid,predicate=p,controller_uid=JUID,key=str(k),manifest_pin=cfg['manifest_pin'],socket=str(sock))); start(uid,'domains.py',['evaluator',f],sock)
                jdir=directory('private-judgment',JUID,0o700); k=jdir/'key'; keyfile(k,key,JUID); path=jdir/'db'; Judgment.create(path,key,config=cfg,evaluator=None); os.chown(path,JUID,JUID); sock=directory('sock-judgment',JUID,0o711)/'rpc'
                f=cfgfile('judgment',dict(uid=JUID,controller_uid=d.CTRL,operator_uid=d.ADMIN,supervisor_uid=d.SUP,endpoints=endpoints,key=str(k),database=str(path),socket=str(sock),judgment=cfg)); start(JUID,'judgment.py',[f],sock)
                def call(uid,r): return json.loads(run(uid,d.CLIENT,sock,JUID,json.dumps(r)))
                h=verified(key.public_key(),RESPONSE,call(d.ADMIN,dict(op='head',nonce=nonce()))['result'])['result']; r=request(admin,cfg,h,time.time_ns())
                self.assertFalse(call(d.CTRL,dict(op='prepare',nonce=nonce(),next='f'*64))['ok']); self.assertFalse(call(d.SUP,r)['ok']); self.assertTrue(call(d.CTRL,r)['ok']); self.assertFalse(call(d.CTRL,r)['ok'])
                e=verified(key.public_key(),RESPONSE,call(d.SUP,dict(op='receipt',nonce=nonce(),tx=r['tx']))['result'])['result']; self.assertEqual(verified(key.public_key(),RECEIPT,e)['status'],'EXECUTED_UNVERIFIED')
                self.assertEqual(run(d.CTRL,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',k,path),'False False')
                h=verified(key.public_key(),RESPONSE,call(d.ADMIN,dict(op='head',nonce=nonce()))['result'])['result']; r=request(admin,cfg,h,time.time_ns()); procs[0].terminate(); procs[0].wait(3); self.assertFalse(call(d.CTRL,r)['ok'])
            finally:
                for p in procs:
                    if p.poll() is None: p.terminate()
                    try: p.wait(3)
                    except subprocess.TimeoutExpired: p.kill(); p.wait()
                    p.stderr.close()
