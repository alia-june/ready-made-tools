import json, os, secrets, shutil, sqlite3, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, PublicFormat, NoEncryption
from kernel import canonical, digest, Rejected, Policy, Contract
from anchored import AnchoredKernel, sign_command
from durable import DurableKernel
from isolated import PREDICATES, provision
from trust_service import Journal, TrustClient, EVENT, DOMAIN, verified
import test_domains as d

def pub(k): return k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def keyfile(p,k,uid):
    p.write_bytes(k.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); p.chmod(0o600); os.chown(p,uid,uid)

class JournalTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.path=Path(t.name)/'journal'; self.key=Ed25519PrivateKey.generate(); self.admin=Ed25519PrivateKey.generate()
        self.j=Journal.create(self.path,self.key,fingerprint='1'*64,admin=pub(self.admin),manifest='2'*64)
    def call(self,op,role='controller',**args):
        req=dict(op=op,nonce=secrets.token_hex(32),**args); body=verified(self.key.public_key(),DOMAIN,self.j.handle(role,req)); self.assertEqual(body['nonce'],req['nonce']); self.assertEqual(body['request'],digest('trust-request-v1',req)); return body['result']
    def args(self,**kw):
        h=self.call('head'); a=dict(expected={k:h[k] for k in ('seq','fingerprint','admin','manifest','event')},next='3'*64,tx='4'*64,session='5'*64,command=None); a.update(kw); return a
    def prep(self,**kw): return self.call('prepare',**self.args(**kw))
    def finish(self,e,**kw):
        a=dict(tx='4'*64,prepared_event=digest('trust-event-v1',e),observed='3'*64); a.update(kw); return self.call('finalize',**a)
    def test_genesis(self): self.assertEqual(self.call('head')['events'],1); self.assertEqual(verified(self.key.public_key(),EVENT,self.call('event',index=0))['kind'],'GENESIS')
    def test_lifecycle(self):
        e=self.prep(); self.assertIsNotNone(self.call('head')['pending']); r=self.finish(e); self.assertEqual(verified(self.key.public_key(),EVENT,r)['kind'],'CONTROLLER_REPORTED_COMMIT'); self.assertEqual(self.call('head')['fingerprint'],'3'*64)
    def test_stale_compare_swap(self):
        a=self.args(); self.finish(self.prep()); a['next']='6'*64
        with self.assertRaises(Rejected): self.call('prepare',**a)
    def test_pending_blocks_new_prepare(self):
        self.prep()
        with self.assertRaises(Rejected): self.prep(next='6'*64)
    def test_finalize_binding(self):
        e=self.prep()
        for x in (dict(tx='9'*64),dict(observed='9'*64),dict(prepared_event='9'*64)):
            with self.assertRaises(Rejected): self.finish(e,**x)
        self.assertIsNotNone(self.call('head')['pending']); self.finish(e)
    def test_finalize_replay(self):
        e=self.prep(); self.finish(e)
        with self.assertRaises(Rejected): self.finish(e)
    def test_transaction_id_reuse(self):
        self.finish(self.prep())
        with self.assertRaises(Rejected): self.prep(next='6'*64)
    def test_supervisor_read_only(self):
        self.assertEqual(self.call('head',role='supervisor')['seq'],0)
        with self.assertRaises(Rejected): self.call('prepare',role='supervisor',**self.args())
    def test_no_rebaseline_or_delete(self):
        for op in ('reset','delete','rebase','cancel','replace'):
            with self.assertRaises(Rejected): self.call(op)
    def test_pending_persists(self):
        self.prep(); self.j=Journal(self.path,self.key); self.assertIsNotNone(self.call('head')['pending'])
    def test_forged_admin(self):
        with self.assertRaises(Rejected): self.prep(command={'body':{},'signature':'0'*128})
    def test_admin_rotation(self):
        a=self.args(); h=self.call('head'); head={k:h[k] for k in ('seq','fingerprint','admin','manifest')}; head['target_session']=a['session']; new=pub(Ed25519PrivateKey.generate()); cmd=sign_command(self.admin,head,'rotate_admin',{'public_key':new},time.time_ns()+10**10)
        self.finish(self.prep(command=cmd)); self.assertEqual(self.call('head')['admin'],new)
        with self.assertRaises(Rejected): self.prep(next='6'*64,command=cmd)
    def test_chain_tamper_tail(self):
        self.prep()
        with sqlite3.connect(self.path) as db: db.execute('UPDATE events SET receipt=? WHERE seq=1',(b'{}',))
        with self.assertRaises(Rejected): self.call('head')
    def test_controller_claim_is_not_proof(self):
        # Deliberately document the remaining Byzantine-controller weakness.
        self.finish(self.prep()); e=verified(self.key.public_key(),EVENT,self.call('event',index=2)); self.assertEqual(e['kind'],'CONTROLLER_REPORTED_COMMIT')
    def test_forged_receipt(self):
        e=self.prep(); e['body']['kind']='VERIFIED_COMPLETION'
        with self.assertRaises(Rejected): verified(self.key.public_key(),EVENT,e)
    def test_bad_identifier(self):
        for x in ('',None,'G'*64,'1'*63,True):
            with self.assertRaises(Rejected): self.prep(next=x)

TRUST=61008
@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux host required')
class TrustDomainTests(unittest.TestCase):
    # Reuse provisioning helpers, but not inherited tests or existing live services.
    private=classmethod(d.DomainTests.private.__func__); endpoint=classmethod(d.DomainTests.endpoint.__func__); config=classmethod(d.DomainTests.config.__func__); stop=classmethod(d.DomainTests.stop.__func__); stop_all=classmethod(d.DomainTests.stop_all.__func__)
    run_as=d.DomainTests.run_as; call=d.DomainTests.call; admin=d.DomainTests.admin; prepare=d.DomainTests.prepare
    @classmethod
    def start(cls,name,role,uid,sock,program='domains.py'):
        proc=subprocess.Popen(d.argv(uid,str(cls.code/program),role,str(cls.configs[name])),cwd=cls.code,env=d.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); cls.processes[name]=proc
        for _ in range(150):
            if proc.poll() is not None: raise RuntimeError(proc.stderr.read().decode())
            if sock.exists(): return
            time.sleep(.03)
        raise RuntimeError('service timeout')
    @classmethod
    def setUpClass(cls):
        import pwd
        uids=set(d.UIDS+[TRUST])
        for uid in uids:
            try: pwd.getpwuid(uid)
            except KeyError: continue
            raise unittest.SkipTest('fixture UID assigned')
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&uids: raise unittest.SkipTest('fixture UID active')
            except (OSError,StopIteration): pass
        t=tempfile.TemporaryDirectory(prefix='ac-trust-'); cls.addClassCleanup(t.cleanup); cls.root=Path(t.name); cls.root.chmod(0o755); cls.processes={}; cls.configs={}; cls.addClassCleanup(cls.stop_all)
        cls.code=cls.root/'code'; cls.code.mkdir(); cls.code.chmod(0o755)
        for p in d.ROOT.glob('*.py'): shutil.copyfile(p,cls.code/p.name); (cls.code/p.name).chmod(0o644)
        keys=cls.root/'provision'; pin=provision(keys); manifest=cls.root/'manifest.json'; shutil.copyfile(keys/'manifest.json',manifest); manifest.chmod(0o644); cls.endpoints={}
        for p,uid in zip(PREDICATES,d.EVAL):
            k=cls.private(p,uid)/'key'; shutil.move(keys/(p+'.key'),k); os.chown(k,uid,uid); k.chmod(0o600); s=cls.endpoint(p,uid); cls.endpoints[p]={'uid':uid,'socket':str(s)}
            cls.configs[p]=cls.config(p,dict(uid=uid,predicate=p,controller_uid=d.CTRL,key=str(k),manifest_pin=pin,socket=str(s))); cls.start(p,'evaluator',uid,s)
        admin=Ed25519PrivateKey.generate(); cls.admin_key=cls.private('operator',d.ADMIN)/'key'; keyfile(cls.admin_key,admin,d.ADMIN)
        cd=cls.private('controller',d.CTRL); cls.state=cd/'state'; cls.sock=cls.endpoint('controller',d.CTRL); policy=Policy(1,1,(d.A.key,),(),PREDICATES,10); contract=Contract(1,('sample',),('write',),(),True)
        DurableKernel.create(cls.state,policy,contract,1000,principal='agent',isolation_required=True,anchor_required=True); os.chown(cls.state,d.CTRL,d.CTRL)
        with sqlite3.connect(cls.state) as db: fp=AnchoredKernel._row_fingerprint(db.execute('SELECT version,clock,capacity,payload,checksum FROM state').fetchone())
        td=cls.private('trust',TRUST); cls.trust_key=td/'key'; cls.journal=td/'journal'; k=Ed25519PrivateKey.generate(); keyfile(cls.trust_key,k,TRUST); Journal.create(cls.journal,k,fingerprint=fp,admin=pub(admin),manifest=pin); os.chown(cls.journal,TRUST,TRUST); cls.trust_sock=cls.endpoint('trust',TRUST)
        cls.trust_cfg=dict(endpoint=str(cls.trust_sock),uid=TRUST,key=pub(k)); cls.configs['trust']=cls.config('trust',dict(uid=TRUST,controller_uid=d.CTRL,supervisor_uid=d.SUP,key=str(cls.trust_key),database=str(cls.journal),socket=str(cls.trust_sock))); cls.start('trust','trust',TRUST,cls.trust_sock,'trust_service.py')
        cfg=dict(uid=d.CTRL,agent_uid=d.AGENT,admin_uid=d.ADMIN,supervisor_uid=d.SUP,endpoints=cls.endpoints,anchor=str(cd/'unused-anchor'),state=str(cls.state),manifest=str(manifest),manifest_pin=pin,unused_keys=str(cd/'none'),socket=str(cls.sock),bootstrap=False,principal='agent',admin_public=pub(admin),policy=asdict(policy),contract=asdict(contract),budget=1000,trust=cls.trust_cfg)
        cls.configs['controller']=cls.config('controller',cfg); cls.start('controller','controller',d.CTRL,cls.sock,'trust_service.py')
    def trust(self,uid,op,**args):
        code='''import json,sys; from trust_service import TrustClient; c=TrustClient(**json.loads(sys.argv[1])); op=sys.argv[2]; print(json.dumps(c.audit() if op=='audit' else c.call(op,**json.loads(sys.argv[3]))))'''
        return json.loads(self.run_as(uid,code,json.dumps(self.trust_cfg),op,json.dumps(args)))
    def test_01_lifecycle_and_audit(self):
        self.assertFalse(self.call(d.AGENT,{'op':'submit','action':asdict(d.A)})['ok']); self.prepare(); r=self.call(d.AGENT,{'op':'submit','action':asdict(d.A)}); self.assertTrue(r['ok'],r); self.assertEqual(r['result']['status'],'EXECUTED_UNVERIFIED'); a=self.trust(d.SUP,'audit'); self.assertEqual(a['status'],'CHAIN_VERIFIED'); self.assertFalse(a['authorization']); self.assertGreater(a['head']['seq'],1)
    def test_02_controller_cannot_read_or_write_trust(self):
        code='''import sys
for p in sys.argv[1:]:
 for mode in ('rb','r+b'):
  try: open(p,mode).close()
  except PermissionError: continue
  raise AssertionError('trust resource exposed')
print('denied')'''
        self.assertEqual(self.run_as(d.CTRL,code,self.trust_key,self.journal),'denied')
    def test_03_agent_cannot_contact_trust(self):
        code='''import socket,sys; from domains import receive
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
 s.connect(sys.argv[1]); assert receive(s)['ok'] is False
print('denied')'''
        self.assertEqual(self.run_as(d.AGENT,code,self.trust_sock),'denied')
    def test_04_supervisor_cannot_mutate(self):
        code='''import sys,json; from domains import exchange; print(json.dumps(exchange(sys.argv[1],int(sys.argv[2]),{'op':'prepare','nonce':'1'*64})))'''
        self.assertFalse(json.loads(self.run_as(d.SUP,code,self.trust_sock,TRUST))['ok'])
    def test_05_rollback_detected(self):
        old=self.state.read_bytes(); self.prepare(); new=self.state.read_bytes(); self.assertNotEqual(old,new)
        try:
            self.state.write_bytes(old); self.assertFalse(self.call(d.ADMIN,{'op':'head'})['ok']); self.assertFalse(self.call(d.AGENT,{'op':'submit','action':asdict(d.A)})['ok'])
        finally: self.state.write_bytes(new)
        self.assertTrue(self.call(d.ADMIN,{'op':'head'})['ok'])
    def test_06_trust_unavailable(self):
        self.stop('trust')
        try: self.assertFalse(self.call(d.ADMIN,{'op':'head'})['ok']); self.assertFalse(self.call(d.AGENT,{'op':'submit','action':asdict(d.A)})['ok'])
        finally: self.trust_sock.unlink(); self.start('trust','trust',TRUST,self.trust_sock,'trust_service.py')
    def test_07_crash_after_remote_prepare(self):
        # Real process exit after trust commit but before local SQLite commit.
        h=self.trust(d.SUP,'head')
        code="""import json,os,sys
from trust_service import RemoteKernel
c=json.load(open(sys.argv[1]))
def fault(phase):
 if phase=='after_remote_prepare': os._exit(77)
k=RemoteKernel(c['state'],anchor_path=c['anchor'],manifest_path=c['manifest'],manifest_pin=c['manifest_pin'],key_directory=c['unused_keys'],endpoints=c['endpoints'],trust=c['trust'],fault=fault)
k._transaction(lambda x:x._audit.append(('TEST_CRASH','before_local_commit')))
"""
        p=subprocess.run(d.argv(d.CTRL,'-c',code,str(self.configs['controller'])),cwd=self.code,env=d.ENV,capture_output=True,timeout=20)
        self.assertEqual(p.returncode,77,p.stderr.decode())
        with sqlite3.connect(self.state) as db: fp=AnchoredKernel._row_fingerprint(db.execute('SELECT version,clock,capacity,payload,checksum FROM state').fetchone())
        self.assertEqual(fp,h['fingerprint']); self.assertFalse(self.call(d.ADMIN,{'op':'head'})['ok']); self.assertFalse(self.call(d.AGENT,{'op':'submit','action':asdict(d.A)})['ok']); self.assertEqual(self.trust(d.SUP,'audit')['status'],'PENDING_RECONCILIATION')
