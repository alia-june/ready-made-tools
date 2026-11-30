import unittest, sqlite3, os, sys, shutil, subprocess, time, json
from pathlib import Path
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption
from kernel import canonical, Rejected
from trust_service import signed
from witnessed import ENTRY, entry_hash, proposal_hash, DECISION
from verification import load
from external_anchor import ExternalAnchor, AnchorClient, AnchoredJournal, ANCHOR
from test_judgment import A, nonce, pub
import test_witnessed as fixtures
import test_domains as d

class AnchorTests(unittest.TestCase):
    def setUp(self):
        fixtures.WitnessedTests.setUp(self)
        self.ak=Ed25519PrivateKey.generate()
        with closing(self.w.db()) as db: self.gen=load(db.execute('SELECT envelope FROM entries WHERE seq=0').fetchone()[0])
        self.a=ExternalAnchor.provision(self.root/'external',self.ak,self.wkey.public_key(),self.gkey.public_key(),self.v,entry_hash(self.gen),self.gen,clock=lambda:self.clock)
        self.client=AnchorClient(self.ak.public_key(),self.a.anchor_id,lambda req:self.a.handle('journal',req)); self.wrapper=AnchoredJournal(self.w,self.client)
    head=fixtures.WitnessedTests.head; call=fixtures.WitnessedTests.call; prep=fixtures.WitnessedTests.prep; stage=fixtures.WitnessedTests.stage; bundle=fixtures.WitnessedTests.bundle; final=fixtures.WitnessedTests.final; req=fixtures.WitnessedTests.req; pending=fixtures.WitnessedTests.pending; expire=fixtures.WitnessedTests.expire; snapshot=fixtures.WitnessedTests.snapshot; propose=fixtures.WitnessedTests.propose; state=fixtures.WitnessedTests.state; cmd=fixtures.WitnessedTests.cmd
    def submit(self,p): return self.wrapper.handle('gate',dict(op='stage',data=p))
    def decide(self,op,p,cmd=None): return self.wrapper.handle('operator',dict(op=op,data=dict(command=cmd or self.cmd(op,proposal_hash(p)))))
    transition=fixtures.WitnessedTests.transition; prepared=fixtures.WitnessedTests.prepared
    def test_full_effect(self):
        r=self.prepared(); self.stage(r); p,_=self.propose('finalize',bundle=self.bundle()); self.submit(p); self.assertEqual(self.client.call('head')['body']['effects'],0); out=self.decide('commit',p); self.assertEqual(out['anchor']['body']['effects'],1); self.assertEqual(self.client.call('receipt',seq=out['entry']['body']['seq'],head=entry_hash(out['entry']))['body']['selected'],entry_hash(out['entry']))
    def test_stage_abort(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.decide('abort',p); self.assertEqual(self.client.call('head')['body']['seq'],2); self.assertEqual(self.client.call('head')['body']['effects'],0)
    def test_unavailable_before_write(self):
        p,_=self.propose('challenge',action=A); self.client.transport=lambda _: (_ for _ in ()).throw(OSError())
        with self.assertRaises(Rejected): self.submit(p)
        self.assertEqual(self.state()['seq'],0)
    def test_interruption_quarantine(self):
        p,_=self.propose('challenge',action=A); self.client.transport=lambda req: self.a.handle('journal',req) if req['op']=='head' else (_ for _ in ()).throw(OSError())
        with self.assertRaises(Rejected): self.submit(p)
        self.assertEqual(self.state()['seq'],1); self.client.transport=lambda r:self.a.handle('journal',r)
        with self.assertRaises(Rejected): self.decide('commit',p)
        self.assertEqual(self.client.call('head')['body']['seq'],0)
    def test_lost_ack(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        def transport(req):
            e=self.a.handle('journal',req)
            if req['op']=='append': raise OSError()
            return e
        self.client.transport=transport
        with self.assertRaises(Rejected): self.decide('commit',p)
        self.client.transport=lambda r:self.a.handle('journal',r); h=self.wrapper.handle('supervisor',dict(op='head')); self.assertEqual(h['anchor']['seq'],2); self.assertEqual(self.client.call('receipt',seq=2,head=h['local']['head'])['body']['seq'],2)
    def test_local_rollback(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.decide('commit',p)
        with closing(self.w.db()) as db: db.execute('DELETE FROM entries WHERE seq=2')
        with self.assertRaises(Rejected): self.wrapper.handle('supervisor',dict(op='head'))
    def test_anchor_rollback(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with closing(self.a.db()) as db: db.execute('DELETE FROM entries WHERE seq=1')
        with self.assertRaises(Rejected): self.wrapper.handle('supervisor',dict(op='head'))
    def test_joint_rollback_known_limit(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        for obj in (self.a,self.w):
            with closing(obj.db()) as db: db.execute('DELETE FROM entries WHERE seq=1')
        self.assertEqual(self.wrapper.handle('supervisor',dict(op='head'))['anchor']['seq'],0)
    def test_direct_legacy_not_anchored(self):
        p,_=self.propose('challenge',action=A); self.w.handle('gate',dict(op='stage',data=p)); self.assertEqual(self.client.call('head')['body']['seq'],0)
        with self.assertRaises(Rejected): self.wrapper.handle('supervisor',dict(op='head'))
    def test_forged_journal_signature(self):
        p,_=self.propose('challenge',action=A); e=self.w.handle('gate',dict(op='stage',data=p))
        with self.assertRaises(Rejected): self.client.call('append',entry=signed(self.gkey,ENTRY,e['body']))
    def test_signed_invalid_transition(self):
        p,_=self.propose('challenge',action=A); e=self.w.handle('gate',dict(op='stage',data=p)); e['body']['data']['before']=nonce()
        with self.assertRaises(Rejected): self.client.call('append',entry=signed(self.wkey,ENTRY,e['body']))
    def test_forged_operator_decision(self):
        p,_=self.propose('challenge',action=A); self.submit(p); e=self.w.handle('operator',dict(op='commit',data=dict(command=self.cmd('commit',proposal_hash(p))))); b=e['body']; b['data']['command']=signed(self.gkey,DECISION,b['data']['command']['body'])
        with self.assertRaises(Rejected): self.client.call('append',entry=signed(self.wkey,ENTRY,b))
    def test_stale_signed_decision(self):
        p,_=self.propose('challenge',action=A); self.submit(p); e=self.w.handle('operator',dict(op='commit',data=dict(command=self.cmd('commit',proposal_hash(p))))); self.clock+=1001
        with self.assertRaises(Rejected): self.client.call('append',entry=e)
    def test_replayed_entry(self):
        p,_=self.propose('challenge',action=A); e=self.submit(p)['entry']
        with self.assertRaises(Rejected): self.client.call('append',entry=e)
    def test_replayed_response(self):
        old=self.a.handle('journal',dict(op='head',nonce=nonce())); self.client.transport=lambda _:old
        with self.assertRaises(Rejected): self.client.call('head')
    def test_wrong_anchor_key(self):
        self.client.key=self.gkey.public_key()
        with self.assertRaises(Rejected): self.client.call('head')
    def test_wrong_anchor_id(self):
        self.client.anchor_id=nonce()
        with self.assertRaises(Rejected): self.client.call('head')
    def test_missing_anchor(self):
        self.a.path.unlink()
        with self.assertRaises(Rejected): self.client.call('head')
        self.assertFalse(self.a.path.exists())
    def test_genesis_pin(self):
        self.a.genesis_pin=nonce()
        with self.assertRaises(Rejected): self.client.call('head')
    def test_anchor_key_reuse(self):
        with self.assertRaises(Rejected): ExternalAnchor(self.root/'other',self.wkey,self.wkey.public_key(),self.gkey.public_key(),self.v,entry_hash(self.gen))
    def test_wrong_receipt(self):
        with self.assertRaises(Rejected): self.client.call('receipt',seq=0,head=nonce())
    def test_role(self):
        p,_=self.propose('challenge',action=A); e=self.w.handle('gate',dict(op='stage',data=p))
        for role in ('gate','operator','supervisor'):
            with self.assertRaises(Rejected): self.a.handle(role,dict(op='append',nonce=nonce(),entry=e))
    def test_concurrent_append(self):
        from concurrent.futures import ThreadPoolExecutor
        p,_=self.propose('challenge',action=A); e=self.w.handle('gate',dict(op='stage',data=p))
        def run(_):
            try: self.client.call('append',entry=e); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=6) as pool: self.assertEqual(sum(pool.map(run,range(6))),1)
    def test_bound_preflight(self):
        with self.assertRaises(Rejected): self.wrapper.handle('gate',dict(op='stage',data='x'*65000))
        self.assertEqual(self.state()['seq'],0)


@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux host required')
class AnchorDomainTests(unittest.TestCase):
    head=AnchorTests.head; call=AnchorTests.call; snapshot=AnchorTests.snapshot
    def test_uid_services(self):
        import pwd, tempfile
        from recovery import RecoveryGate
        from witnessed import WitnessedJournal
        from online import snap_hash
        fixtures.WitnessedTests.setUp(self)
        ju,au=61014,61015; ids={ju,au,d.CTRL,d.ADMIN,d.SUP}
        for uid in ids:
            try: pwd.getpwuid(uid)
            except KeyError: continue
            self.skipTest('fixture UID assigned')
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&ids: self.skipTest('fixture UID active')
            except (OSError,StopIteration): pass
        with tempfile.TemporaryDirectory(prefix='ac-anchor-') as tmp:
            root=Path(tmp); root.chmod(0o755); code=root/'code'; code.mkdir(mode=0o755)
            for f in d.ROOT.glob('*.py'): shutil.copyfile(f,code/f.name); (code/f.name).chmod(0o644)
            g=RecoveryGate.create(root/'candidate',self.gkey,self.v); snapshot=lambda:g.handle('supervisor',dict(op='checkpoint',nonce=nonce()))['body']['result']
            ak=Ed25519PrivateKey.generate(); dirs={}
            for uid,key in ((ju,self.wkey),(au,ak)):
                private=root/str(uid); private.mkdir(mode=0o700); sockdir=root/('sock'+str(uid)); sockdir.mkdir(mode=0o711); sockdir.chmod(0o711); os.chown(sockdir,uid,uid); kp=private/'key'; kp.write_bytes(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); kp.chmod(0o600); dirs[uid]=(private,kp,sockdir/'rpc')
            w=WitnessedJournal.create(dirs[ju][0]/'db',self.wkey,self.gkey.public_key(),self.v,snapshot())
            with closing(w.db()) as db: gen=load(db.execute('SELECT envelope FROM entries WHERE seq=0').fetchone()[0])
            a=ExternalAnchor.provision(dirs[au][0]/'db',ak,self.wkey.public_key(),self.gkey.public_key(),self.v,entry_hash(gen),gen)
            procs=[]
            try:
                for uid,mode in ((au,'anchor'),(ju,'journal')):
                    private,kp,sock=dirs[uid]; os.chown(private,uid,uid)
                    for f in private.iterdir(): os.chown(f,uid,uid); f.chmod(0o600)
                    conf=dict(uid=uid,key=str(kp),state=str(private/'db'),socket=str(sock),operator_uid=d.ADMIN,supervisor_uid=d.SUP,config=self.cfg,genesis=self.v.genesis,judgment_public=pub(self.jkey),gate_public=pub(self.gkey))
                    if mode=='anchor': conf.update(journal_uid=ju,journal_public=pub(self.wkey),genesis_pin=entry_hash(gen))
                    else: conf.update(gate_uid=d.CTRL,anchor_uid=au,anchor_socket=str(dirs[au][2]),anchor_public=pub(ak),anchor_id=a.anchor_id)
                    f=root/(mode+'.json'); f.write_bytes(canonical(conf)); f.chmod(0o644)
                    p=subprocess.Popen(d.argv(uid,str(code/'external_anchor.py'),mode,str(f)),cwd=code,env=d.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); procs.append(p)
                    for _ in range(150):
                        if p.poll() is not None: self.fail(p.stderr.read().decode())
                        if sock.exists(): break
                        time.sleep(.03)
                    else: self.fail('startup timeout')
                def run(who,script,*args):
                    p=subprocess.run(d.argv(who,'-c',script,*map(str,args)),cwd=code,env=d.ENV,capture_output=True,timeout=20); self.assertEqual(p.returncode,0,p.stderr.decode()); return p.stdout.decode().strip()
                def rpc(who,uid,req): return json.loads(run(who,d.CLIENT,dirs[uid][2],uid,json.dumps(req)))
                self.assertEqual(run(ju,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',dirs[au][1],dirs[au][0]/'db'),'False False')
                self.assertEqual(run(au,'import os,sys; print(os.access(sys.argv[1],os.R_OK),os.access(sys.argv[2],os.W_OK))',dirs[ju][1],dirs[ju][0]/'db'),'False False')
                self.assertEqual(run(d.CTRL,"import socket,sys; from domains import receive,peer_uid; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); assert peer_uid(s)==int(sys.argv[2]); print(receive(s)['ok']); s.close()",dirs[au][2],au),'False'); self.assertFalse(rpc(d.SUP,au,dict(op='append',nonce=nonce(),entry=gen))['ok'])
                before=snapshot(); trans=dict(op='challenge',nonce=nonce(),action=A); g.handle('controller',trans); prop=dict(id=nonce(),before=snap_hash(before),snapshot=snapshot(),transition=trans,effect=None)
                r=rpc(d.CTRL,ju,dict(op='stage',data=prop)); self.assertTrue(r['ok'],r); h=r['result']['anchor']['body']['head']; now=time.time_ns(); cmd=signed(self.admin,DECISION,dict(context=w.context,head=h,operation='commit',subject=proposal_hash(prop),issued=now,expires=now+10_000_000_000)); req=dict(op='commit',data=dict(command=cmd))
                self.assertFalse(rpc(d.CTRL,ju,req)['ok']); r=rpc(d.ADMIN,ju,req); self.assertTrue(r['ok'],r); self.assertEqual(r['result']['anchor']['body']['seq'],2)
                independent=rpc(d.SUP,au,dict(op='receipt',nonce=nonce(),seq=2,head=entry_hash(r['result']['entry']))); self.assertTrue(independent['ok']); self.assertEqual(independent['result']['body']['selected'],entry_hash(r['result']['entry']))
                procs[0].terminate(); procs[0].wait(3); self.assertFalse(rpc(d.CTRL,ju,dict(op='head'))['ok'])
            finally:
                for p in procs:
                    if p.poll() is None: p.kill(); p.wait()
                    p.stderr.close()

if __name__=='__main__': unittest.main()
