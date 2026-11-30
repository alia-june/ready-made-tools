import os, sqlite3, unittest, shutil, sys, tempfile, time, json, subprocess
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, Rejected
from trust_service import signed
from online import OnlineWitness, OnlineGate, WitnessClient, REPAIR, snap_hash, OBS, RPC
from recovery import RecoveryGate
from continuity import RESPONSE
from test_judgment import A, nonce, request, pub, config
import test_recovery as fixtures
import test_domains as d

class OnlineTests(unittest.TestCase):
    def setUp(self):
        fixtures.RecoveryTests.setUp(self); self.local=self.g; self.wkey=Ed25519PrivateKey.generate(); self.w=OnlineWitness.create(self.root/'online',self.wkey,self.gkey.public_key(),self.v,self.snapshot(),clock=lambda:self.clock); self.client=WitnessClient(self.wkey.public_key(),lambda r:self.w.handle('gate',r)); self.g=OnlineGate(self.local,self.client)
    head=fixtures.RecoveryTests.head; call=fixtures.RecoveryTests.call; prep=fixtures.RecoveryTests.prep; stage=fixtures.RecoveryTests.stage; bundle=fixtures.RecoveryTests.bundle; final=fixtures.RecoveryTests.final; req=fixtures.RecoveryTests.req; pending=fixtures.RecoveryTests.pending; expire=fixtures.RecoveryTests.expire
    def snapshot(self): return self.local.handle('supervisor',dict(op='checkpoint',nonce=nonce()))['body']['result']
    def cycle(self): r=self.pending(); self.stage(r); return r,self.final()
    def direct(self,op,**kw): return self.local.handle('controller',dict(op=op,nonce=nonce(),**kw))['body']['result']
    def test_full(self):
        r,e=self.cycle(); self.assertEqual(e['status'],'WITNESSED_MOCK_EFFECT'); self.assertEqual(e,self.call('receipt',tx=r['tx'])); self.assertEqual(e['revision'],3)
    def test_no_witness(self):
        self.client.transport=lambda r: (_ for _ in ()).throw(OSError('unavailable'))
        with self.assertRaises(Rejected): self.req()
        self.assertEqual(self.snapshot()['metadata']['body']['revision'],0)
    def test_legacy_path_no_effect(self):
        t=self.direct('challenge',action=A); r=request(self.admin,self.cfg,self.head(),self.clock,tx=t['tx']); self.direct('prepare',tx=r['tx'],action=r['action'],approval=r['approval']); self.stage(r); self.direct('finalize',bundle=self.bundle())
        with self.assertRaises(Rejected): self.client.call('receipt',tx=r['tx'])
        with self.assertRaises(Rejected): self.call('status')
    def test_rollback(self):
        old=self.local.path.read_bytes(); self.req(); self.local.path.write_bytes(old)
        with self.assertRaises(Rejected): self.req()
    def test_witness_rollback(self):
        old=self.w.path.read_bytes(); self.req(); self.w.path.write_bytes(old)
        with self.assertRaises(Rejected): self.call('status')
    def test_joint_rollback_limit(self):
        a=self.local.path.read_bytes(); b=self.w.path.read_bytes(); self.req(); self.local.path.write_bytes(a); self.w.path.write_bytes(b); self.assertEqual(self.call('status')['head']['seq'],0)
    def test_replayed_response(self):
        old=self.w.handle('gate',dict(op='head',nonce=nonce())); self.client.transport=lambda r:old
        with self.assertRaises(Rejected): self.req()
    def test_wrong_key(self):
        self.client.key=self.jkey.public_key()
        with self.assertRaises(Rejected): self.req()
    def test_untrusted_role(self):
        for role in ('controller','agent','supervisor','operator'):
            with self.assertRaises(Rejected): self.w.handle(role,dict(op='advance',nonce=nonce()))
    def test_no_reset(self):
        with self.assertRaises(Rejected): self.call('reset')
    def test_concurrent(self):
        r=self.pending(); self.stage(r); b=self.bundle()
        def run(_):
            try: self.call('finalize',bundle=b); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=8) as ex: self.assertEqual(sum(ex.map(run,range(8))),1)
    def fail_advance(self,req):
        if req['op']=='advance': raise OSError('lost before witness commit')
        return self.w.handle('gate',req)
    def interrupted(self):
        trans=dict(op='challenge',nonce=nonce(),action=A); self.client.transport=self.fail_advance
        with self.assertRaises(Rejected): self.g.handle('controller',trans)
        self.client.transport=lambda r:self.w.handle('gate',r); return trans
    def repair_command(self,trans,effect=None,**kw):
        h=self.client.call('head'); b=dict(context=self.local.context,before=h['snapshot'],after=snap_hash(self.snapshot()),transition=digest('online-transition-v1',trans),effect=digest('online-effect-v1',effect),issued=self.clock,expires=self.clock+1000); b.update(kw); return signed(self.admin,REPAIR,b)
    def test_interrupted_block(self):
        self.interrupted()
        with self.assertRaises(Rejected): self.call('status')
        self.assertEqual(self.client.call('head')['revision'],0)
    def test_signed_reconcile(self):
        trans=self.interrupted(); cmd=self.repair_command(trans); self.assertEqual(self.call('reconcile','operator',transition=trans,effect=None,command=cmd)['revision'],1); self.call('status')
        with self.assertRaises(Rejected): self.call('reconcile','operator',transition=trans,effect=None,command=cmd)
    def test_reconcile_forged(self):
        t=self.interrupted(); cmd=signed(self.jkey,REPAIR,self.repair_command(t)['body'])
        with self.assertRaises(Rejected): self.call('reconcile','operator',transition=t,effect=None,command=cmd)
    def test_reconcile_role(self):
        t=self.interrupted()
        with self.assertRaises(Rejected): self.call('reconcile',transition=t,effect=None,command=self.repair_command(t))
    def test_reconcile_binding(self):
        t=self.interrupted()
        with self.assertRaises(Rejected): self.call('reconcile','operator',transition=t,effect=None,command=self.repair_command(t,after='0'*64))
    def test_lost_after_witness_commit(self):
        def lose(r):
            e=self.w.handle('gate',r)
            if r['op']=='advance': raise OSError('lost after witness commit')
            return e
        self.client.transport=lose
        with self.assertRaises(Rejected): self.req()
        self.client.transport=lambda r:self.w.handle('gate',r); self.assertEqual(self.client.call('head')['revision'],1); self.call('status')
    def test_fabricated_signed_successor(self):
        old=self.snapshot(); self.direct('challenge',action=A); new=self.snapshot(); from recovery import META,fingerprint; from continuity import STATE
        h=new['state']['body']; h['head']['budget']+=100; new['state']=signed(self.gkey,STATE,h); m=new['metadata']['body']; m['state']=fingerprint(h); new['metadata']=signed(self.gkey,META,m)
        with self.assertRaises(Rejected): self.client.call('advance',before=snap_hash(old),snapshot=new,transition=dict(op='challenge',nonce=nonce(),action=A),effect=None)
    def test_dishonest_gate_finalize(self):
        r=self.pending(); old=self.snapshot(); self.stage(r); b=self.bundle(); effect=self.direct('finalize',bundle=b); new=self.snapshot(); b['events'][0]['evidence']['reports']=[]
        with self.assertRaises(Rejected): self.client.call('advance',before=snap_hash(old),snapshot=new,transition=dict(op='finalize',nonce=nonce(),bundle=b),effect=effect)
    def test_expired_finalization_reconcile(self):
        r=self.pending(); self.stage(r); trans=dict(op='finalize',nonce=nonce(),bundle=self.bundle()); self.client.transport=self.fail_advance
        with self.assertRaises(Rejected): self.g.handle('controller',trans)
        self.client.transport=lambda r:self.w.handle('gate',r); effect=self.direct('receipt',tx=r['tx']); self.expire()
        with self.assertRaises(Rejected): self.call('reconcile','operator',transition=trans,effect=effect,command=self.repair_command(trans,effect))
        with self.assertRaises(Rejected): self.client.call('receipt',tx=r['tx'])
    def test_retirement(self):
        r=self.pending(); self.expire(); s=self.snapshot(); from recovery import RECOVER,fingerprint,meta_hash
        cmd=signed(self.admin,RECOVER,dict(context=self.local.context,state=fingerprint(s['state']['body']),metadata=meta_hash(s['metadata']),tx=r['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=self.clock,expires=self.clock+1000)); self.assertEqual(self.call('recover','operator',command=cmd)['status'],'RETIRED_NO_GATE_EFFECT'); self.assertEqual(self.client.call('head')['operation'],'recover')
    def test_missing_witness_store(self):
        self.w.path.unlink()
        with self.assertRaises(Rejected): self.req()
        self.assertFalse(self.w.path.exists())
    def test_stale_before(self):
        old=self.snapshot(); self.req()
        with self.assertRaises(Rejected): self.client.call('advance',before=snap_hash(old),snapshot=self.snapshot(),transition=dict(op='challenge',nonce=nonce(),action=A),effect=None)
    def test_evidence_tamper(self):
        self.req()
        with closing(sqlite3.connect(self.w.path)) as db: db.execute('UPDATE journal SET evidence=? WHERE revision=1',(b'null',)); db.commit()
        with self.assertRaises(Rejected): self.call('status')
    @unittest.skipUnless(hasattr(os,'fork'),'POSIX fixture')
    def test_process_death_between_commits(self):
        trans=dict(op='challenge',nonce=nonce(),action=A)
        def crash(req):
            if req['op']=='advance': os._exit(73)
            return self.w.handle('gate',req)
        self.client.transport=crash; pid=os.fork()
        if pid==0:
            try: self.g.handle('controller',trans)
            finally: os._exit(99)
        _,status=os.waitpid(pid,0); self.assertEqual(os.waitstatus_to_exitcode(status),73)
        self.client.transport=lambda r:self.w.handle('gate',r)
        self.assertEqual(self.client.call('head')['revision'],0); self.assertEqual(self.snapshot()['metadata']['body']['revision'],1)
        with self.assertRaises(Rejected): self.call('status')
        self.call('reconcile','operator',transition=trans,effect=None,command=self.repair_command(trans)); self.call('status')

@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux host required')
class OnlineDomainTests(unittest.TestCase):
    def test_real_gate_witness(self):
        import pwd
        from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption
        from judgment import Judgment, REPORT
        from verification import Verifier
        from isolated import PREDICATES
        from sentinel_worker import evaluate
        from online import remote
        from continuity import Client
        gu,wu=61012,61013; ids={gu,wu,d.CTRL,d.ADMIN,d.SUP,d.AGENT}
        for i in ids:
            try: pwd.getpwuid(i)
            except KeyError: continue
            self.skipTest('fixture UID assigned')
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&ids: self.skipTest('fixture UID active')
            except (OSError,StopIteration): pass
        with tempfile.TemporaryDirectory(prefix='ac-online-') as tmp:
            root=Path(tmp); root.chmod(0o755); code=root/'code'; code.mkdir(mode=0o755)
            for f in d.ROOT.glob('*.py'): shutil.copyfile(f,code/f.name); (code/f.name).chmod(0o644)
            keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; admin=Ed25519PrivateKey.generate(); jk=Ed25519PrivateKey.generate(); gk=Ed25519PrivateKey.generate(); wk=Ed25519PrivateKey.generate(); cfg=config(admin,keys)
            def evaluator(p,r):
                b={k:v for k,v in r.items() if k!='snapshot'}; b['outcome']=evaluate(p,r['snapshot'],r['binding']); return signed(keys[p],REPORT,b)
            j=Judgment.create(root/'judgment',jk,config=cfg,evaluator=evaluator); genesis=j.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']; v=Verifier(cfg,genesis,pub(jk))
            dirs={}
            for uid,key in ((gu,gk),(wu,wk)):
                private=root/str(uid); private.mkdir(mode=0o700); sockdir=root/('sock'+str(uid)); sockdir.mkdir(mode=0o711); sockdir.chmod(0o711); os.chown(sockdir,uid,uid); kp=private/'key'; kp.write_bytes(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); kp.chmod(0o600); dirs[uid]=(private,kp,sockdir/'rpc')
            g=RecoveryGate.create(dirs[gu][0]/'db',gk,v); snapshot=g.handle('supervisor',dict(op='checkpoint',nonce=nonce()))['body']['result']; OnlineWitness.create(dirs[wu][0]/'db',wk,gk.public_key(),v,snapshot)
            procs=[]
            try:
                for uid,mode,other in ((wu,'witness',gu),(gu,'gate',wu)):
                    private,kp,sock=dirs[uid]; os.chown(private,uid,uid)
                    for f in private.iterdir(): os.chown(f,uid,uid); f.chmod(0o600)
                    conf=dict(uid=uid,key=str(kp),state=str(private/'db'),socket=str(sock),operator_uid=d.ADMIN,supervisor_uid=d.SUP,config=cfg,genesis=genesis,judgment_public=pub(jk))
                    if mode=='witness': conf.update(gate_uid=gu,gate_public=pub(gk))
                    else: conf.update(controller_uid=d.CTRL,witness_uid=wu,witness_socket=str(dirs[wu][2]),witness_public=pub(wk))
                    f=root/(mode+'.json'); f.write_bytes(canonical(conf)); f.chmod(0o644)
                    p=subprocess.Popen(d.argv(uid,str(code/'online.py'),mode,str(f)),cwd=code,env=d.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); procs.append(p)
                    for _ in range(150):
                        if p.poll() is not None: self.fail(p.stderr.read().decode())
                        if sock.exists(): break
                        time.sleep(.03)
                    else: self.fail('startup timeout')
                def run(who,script,*args):
                    p=subprocess.run(d.argv(who,'-c',script,*map(str,args)),cwd=code,env=d.ENV,capture_output=True,timeout=20); self.assertEqual(p.returncode,0,p.stderr.decode()); return p.stdout.decode().strip()
                def rpc(who,uid,op,**kw): return json.loads(run(who,d.CLIENT,dirs[uid][2],uid,json.dumps(dict(op=op,nonce=nonce(),**kw))))
                self.assertEqual(run(gu,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',dirs[wu][1],dirs[wu][0]/'db'),'False False')
                self.assertEqual(run(d.CTRL,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',dirs[gu][1],dirs[gu][0]/'db'),'False False')
                self.assertFalse(rpc(d.CTRL,wu,'head')['ok']); self.assertFalse(rpc(d.SUP,wu,'advance')['ok'])
                t=rpc(d.CTRL,gu,'challenge',action=A); self.assertTrue(t['ok']); tx=t['result']['body']['result']['tx']; r=request(admin,cfg,genesis,time.time_ns(),tx=tx)
                self.assertTrue(rpc(d.CTRL,gu,'prepare',tx=tx,action=r['action'],approval=r['approval'])['ok']); j.handle('controller',r); bundle=json.loads(v.collect([tx],lambda req:j.handle('supervisor',req)))
                e=rpc(d.CTRL,gu,'finalize',bundle=bundle); self.assertTrue(e['ok']); self.assertEqual(e['result']['body']['result']['status'],'WITNESSED_MOCK_EFFECT')
                e=rpc(d.SUP,wu,'receipt',tx=tx); self.assertTrue(e['ok']); from trust_service import verified; b=verified(wk.public_key(),RPC,e['result']); self.assertEqual(verified(wk.public_key(),OBS,b['result'])['tx'],tx)
                procs[0].terminate(); procs[0].wait(3); self.assertFalse(rpc(d.CTRL,gu,'challenge',action=A)['ok'])
            finally:
                for p in procs:
                    if p.poll() is None: p.kill(); p.wait()
                    p.stderr.close()
