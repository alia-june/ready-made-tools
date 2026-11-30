import json, os, shutil, sqlite3, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
from kernel import canonical, Rejected
from judgment import Judgment, REPORT, APPROVAL, signed, verified
from sentinel_worker import evaluate
from isolated import PREDICATES
from verification import Verifier
from continuity import Continuity, EFFECT, RESPONSE, Client
from test_judgment import config, request, pub, nonce, A
import test_domains as d

class ContinuityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.jkey=Ed25519PrivateKey.generate(); self.admin=Ed25519PrivateKey.generate(); self.keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; self.gkey=Ed25519PrivateKey.generate(); self.cfg=config(self.admin,self.keys); self.clock=1000
        def evaluator(p,r):
            b={k:v for k,v in r.items() if k!='snapshot'}; b['outcome']=evaluate(p,r['snapshot'],r['binding']); return signed(self.keys[p],REPORT,b)
        self.j=Judgment.create(self.root/'judgment',self.jkey,config=self.cfg,evaluator=evaluator,clock=lambda:self.clock)
        self.v=Verifier(self.cfg,self.head(),pub(self.jkey)); self.g=Continuity.create(self.root/'gate',self.gkey,self.v,clock=lambda:self.clock)
    def head(self): return self.j.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']
    def call(self,op,role='controller',**kw):
        req=dict(op=op,nonce=nonce(),**kw); b=verified(self.gkey.public_key(),RESPONSE,self.g.handle(role,req)); self.assertEqual(b['nonce'],req['nonce']); return b['result']
    def req(self,**kw): return request(self.admin,self.cfg,self.head(),self.clock,**kw)
    def prep(self,r): return self.call('prepare',tx=r['tx'],action=r['action'],approval=r['approval'])
    def stage(self,r): self.clock+=1; self.j.handle('controller',r)
    def bundle(self):
        with closing(sqlite3.connect(self.j.path)) as db: return dict(head=self.head(),events=[dict(receipt=json.loads(r),evidence=json.loads(e)) for r,e in db.execute('SELECT receipt,evidence FROM events ORDER BY seq')])
    def final(self): return self.call('finalize',bundle=self.bundle())
    def cycle(self):
        r=self.req(); self.prep(r); self.stage(r); return r,self.final()
    def test_lifecycle(self):
        r=self.req(); self.assertIs(self.prep(r)['authorization'],False); self.assertEqual(self.call('status')['head']['seq'],0); self.stage(r); self.assertEqual(self.call('status')['head']['seq'],0); e=self.final(); self.assertEqual(verified(self.gkey.public_key(),EFFECT,e)['status'],'MOCK_EFFECT_RECORDED'); self.assertEqual(self.call('receipt',tx=r['tx']),e); self.assertEqual(self.call('status')['head']['budget'],7)
    def test_three_transitions(self):
        for _ in range(3): self.cycle()
        self.assertEqual(self.call('status')['head']['budget'],1)
        with self.assertRaises(Rejected): self.prep(self.req())
    def test_no_prepare(self):
        self.stage(self.req())
        with self.assertRaises(Rejected): self.final()
        self.assertEqual(self.call('status')['head']['seq'],0)
    def test_missing_event(self):
        self.prep(self.req())
        with self.assertRaises(Rejected): self.final()
        self.assertIsNotNone(self.call('status')['pending'])
    def test_wrong_tx(self):
        r=self.req(); self.prep(r); self.stage(self.req())
        with self.assertRaises(Rejected): self.final()
    def test_wrong_approval(self):
        r=self.req(); self.prep(r); self.clock+=1; self.stage(self.req(tx=r['tx']))
        with self.assertRaises(Rejected): self.final()
    def test_skip_two(self):
        r=self.req(); self.prep(r); self.stage(r); self.stage(self.req())
        with self.assertRaises(Rejected): self.final()
    def test_pending_blocks(self):
        self.prep(self.req())
        with self.assertRaises(Rejected): self.prep(self.req())
    def test_forged_approval(self):
        r=self.req(); r['approval']=signed(self.jkey,APPROVAL,r['approval']['body'])
        with self.assertRaises(Rejected): self.prep(r)
    def test_policy_denial(self):
        with self.assertRaises(Rejected): self.prep(self.req(action=dict(A,resource='other')))
    def test_expired_prepare(self):
        r=self.req(); self.clock+=10_000_000_000
        with self.assertRaises(Rejected): self.prep(r)
    def test_expired_finalize(self):
        r=self.req(); self.prep(r); self.stage(r); self.clock+=10_000_000_000
        with self.assertRaises(Rejected): self.final()
        self.assertIsNotNone(self.call('status')['pending'])
    def test_clock_rollback(self):
        self.clock-=1
        with self.assertRaises(Rejected): self.prep(self.req())
    def test_event_before_prepare(self):
        r=self.req(); self.stage(r); self.clock+=1; self.prep(r)
        with self.assertRaises(Rejected): self.final()
    def test_replay(self):
        r,e=self.cycle()
        with self.assertRaises(Rejected): self.final()
        with self.assertRaises(Rejected): self.prep(r)
    def test_roles(self):
        r=self.req()
        for role in ('operator','supervisor','agent'):
            with self.assertRaises(Rejected): self.call('prepare',role,tx=r['tx'],action=r['action'],approval=r['approval'])
    def test_no_reset(self):
        self.prep(self.req())
        for op in ('reset','abort','rebase','complete','dispatch'):
            with self.assertRaises(Rejected): self.call(op)
    def test_reopen_pending(self):
        r=self.req(); self.prep(r); self.g=Continuity(self.g.path,self.gkey,self.v,clock=lambda:self.clock); self.stage(r); self.final()
    def test_fault_before_commit(self):
        r=self.req(); self.prep(r); self.stage(r)
        def fail(p):
            if p=='before_commit': raise RuntimeError('injected')
        self.g.fault=fail
        with self.assertRaises(RuntimeError): self.final()
        self.assertEqual(self.call('status')['head']['seq'],0); self.assertIsNotNone(self.call('status')['pending']); self.g.fault=None; self.final()
    def test_lost_ack(self):
        r=self.req(); self.prep(r); self.stage(r)
        def fail(p):
            if p=='after_commit': raise RuntimeError('injected')
        self.g.fault=fail
        with self.assertRaises(RuntimeError): self.final()
        self.assertEqual(self.call('receipt',tx=r['tx'])['body']['seq'],1)
        with self.assertRaises(Rejected): self.final()
    def test_concurrent_finalize(self):
        r=self.req(); self.prep(r); self.stage(r); b=self.bundle()
        def run(_):
            try: self.call('finalize',bundle=b); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=8) as ex: self.assertEqual(sum(ex.map(run,range(8))),1)
    def test_tamper_history(self):
        self.cycle()
        with closing(sqlite3.connect(self.g.path)) as db: db.execute('UPDATE state SET history=?',(b'{}',)); db.commit()
        with self.assertRaises(Rejected): self.call('status')
    def test_tamper_effect(self):
        self.cycle()
        with closing(sqlite3.connect(self.g.path)) as db: db.execute('DELETE FROM effects'); db.commit()
        with self.assertRaises(Rejected): self.call('status')
    def test_missing_store(self):
        self.g.path.unlink()
        with self.assertRaises(sqlite3.Error): self.call('status')
        self.assertFalse(self.g.path.exists())
    def test_judgment_rollback(self):
        old=self.j.path.read_bytes(); self.cycle(); self.j.path.write_bytes(old)
        with self.assertRaises(Rejected): self.prep(self.req())
    def test_wrong_key(self):
        with self.assertRaises(Rejected): Continuity(self.g.path,self.jkey,self.v)
    def test_joint_rollback_known_limit(self):
        j=self.j.path.read_bytes(); g=self.g.path.read_bytes(); self.cycle(); self.j.path.write_bytes(j); self.g.path.write_bytes(g)
        self.assertEqual(self.call('status')['head']['seq'],0) # limitation, not prevention

@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux host required')
class GateDomainTests(unittest.TestCase):
    def test_real_gate(self):
        import pwd
        uid=61010; ids={uid,d.CTRL,d.ADMIN,d.SUP,d.AGENT}
        for i in ids:
            try: pwd.getpwuid(i)
            except KeyError: continue
            self.skipTest('fixture UID assigned')
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&ids: self.skipTest('fixture UID active')
            except (OSError,StopIteration): pass
        with tempfile.TemporaryDirectory(prefix='ac-continuity-') as tmp:
            root=Path(tmp); root.chmod(0o755); code=root/'code'; code.mkdir(mode=0o755)
            for f in d.ROOT.glob('*.py'): shutil.copyfile(f,code/f.name); (code/f.name).chmod(0o644)
            private=root/'private'; private.mkdir(mode=0o700); os.chown(private,uid,uid); path=private/'db'; kp=private/'key'; sockdir=root/'socket'; sockdir.mkdir(mode=0o711); sockdir.chmod(0o711); os.chown(sockdir,uid,uid); sock=sockdir/'rpc'
            key=Ed25519PrivateKey.generate(); admin=Ed25519PrivateKey.generate(); jkey=Ed25519PrivateKey.generate(); keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; cfg=config(admin,keys)
            kp.write_bytes(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); kp.chmod(0o600); os.chown(kp,uid,uid)
            def evaluator(p,r):
                b={k:v for k,v in r.items() if k!='snapshot'}; b['outcome']=evaluate(p,r['snapshot'],r['binding']); return signed(keys[p],REPORT,b)
            j=Judgment.create(root/'j',jkey,config=cfg,evaluator=evaluator); head=j.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']; v=Verifier(cfg,head,pub(jkey))
            f=root/'config.json'; f.write_bytes(canonical(dict(uid=uid,controller_uid=d.CTRL,operator_uid=d.ADMIN,supervisor_uid=d.SUP,key=str(kp),state=str(path),socket=str(sock),config=cfg,genesis=head,judgment_public=pub(jkey),bootstrap=True))); f.chmod(0o644)
            proc=subprocess.Popen(d.argv(uid,str(code/'continuity.py'),str(f)),cwd=code,env=d.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            try:
                for _ in range(150):
                    if proc.poll() is not None: self.fail(proc.stderr.read().decode())
                    if sock.exists(): break
                    time.sleep(.03)
                else: self.fail('startup timeout')
                def run(who,script,*args):
                    p=subprocess.run(d.argv(who,'-c',script,*map(str,args)),cwd=code,env=d.ENV,capture_output=True,timeout=20); self.assertEqual(p.returncode,0,p.stderr.decode()); return p.stdout.decode().strip()
                def call(who,req): return json.loads(run(who,d.CLIENT,sock,uid,json.dumps(req)))
                def rpc(who,op,**kw): return call(who,dict(op=op,nonce=nonce(),**kw))
                self.assertEqual(run(d.CTRL,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',kp,path),'False False')
                r=request(admin,cfg,head,time.time_ns()); args=dict(tx=r['tx'],action=r['action'],approval=r['approval']); self.assertFalse(rpc(d.SUP,'prepare',**args)['ok']); self.assertTrue(rpc(d.CTRL,'prepare',**args)['ok'])
                j.handle('controller',r); new=j.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']; raw=v.collect([r['tx']],lambda req:j.handle('supervisor',req)); self.assertEqual(json.loads(raw)['head'],new)
                self.assertTrue(rpc(d.CTRL,'finalize',bundle=json.loads(raw))['ok']); self.assertTrue(rpc(d.SUP,'receipt',tx=r['tx'])['ok']); self.assertFalse(rpc(d.CTRL,'finalize',bundle=json.loads(raw))['ok'])
                proc.terminate(); proc.wait(3)
                with self.assertRaises(Rejected): Client(sock,uid,pub(key)).call('status')
            finally:
                if proc.poll() is None: proc.kill(); proc.wait()
                proc.stderr.close()
