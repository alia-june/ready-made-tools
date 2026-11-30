"""Opt-in Linux UID integration tests; use only a disposable trusted test host.
Creates temporary files and launches unprivileged child processes, no user accounts.
"""
import hashlib, json, os, pwd, shutil, socket, struct, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, PublicFormat, NoEncryption
from kernel import Action, Policy, Contract, canonical
from isolated import provision, PREDICATES

ROOT=Path(__file__).resolve().parents[1]
A=Action('agent','write','sample',3)
UIDS=list(range(61000,61008))
AGENT,ADMIN,CTRL,SUP,*EVAL=UIDS
ENV={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'PYTHONDONTWRITEBYTECODE':'1','HOME':'/nonexistent','LANG':'C.UTF-8'}
CLIENT='''import json,sys; from domains import exchange; print(json.dumps(exchange(sys.argv[1],int(sys.argv[2]),json.loads(sys.argv[3]),20)))'''
SIGN='''import json,sys,time; from domains import exchange; from anchored import sign_command; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; from pathlib import Path; p,u,k,op,args=sys.argv[1:]; h=exchange(p,int(u),{'op':'head'})['result']; key=Ed25519PrivateKey.from_private_bytes(Path(k).read_bytes()); c=sign_command(key,h,op,json.loads(args),time.time_ns()+30_000_000_000); print(json.dumps(exchange(p,int(u),{'op':'admin','command':c},20)))'''

def argv(uid,*args): return ['setpriv',f'--reuid={uid}',f'--regid={uid}','--clear-groups','--no-new-privs','--inh-caps=-all','--ambient-caps=-all','--bounding-set=-all',sys.executable,*args]

@unittest.skipUnless(os.environ.get('AC_RUN_UID_TESTS')=='1' and sys.platform=='linux' and os.geteuid()==0 and shutil.which('setpriv'),'opt-in disposable Linux privileged test host required')
class DomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for uid in UIDS:
            try: pwd.getpwuid(uid)
            except KeyError: continue
            raise unittest.SkipTest('fixture UID already assigned')
        # Refuse a UID in use by another visible process.
        for p in Path('/proc').glob('[0-9]*/status'):
            try:
                line=next(x for x in p.read_text().splitlines() if x.startswith('Uid:'))
                if set(map(int,line.split()[1:]))&set(UIDS): raise unittest.SkipTest('fixture UID already active')
            except (OSError,StopIteration): pass
        tmp=tempfile.TemporaryDirectory(prefix='ac-domain-'); cls.addClassCleanup(tmp.cleanup); cls.root=Path(tmp.name); cls.root.chmod(0o755)
        cls.processes={}; cls.configs={}; cls.addClassCleanup(cls.stop_all)
        cls.code=cls.root/'code'; cls.code.mkdir(); cls.code.chmod(0o755)
        for p in ROOT.glob('*.py'):
            dest=cls.code/p.name; shutil.copyfile(p,dest); dest.chmod(0o644)
        keydir=cls.root/'provision'; pin=provision(keydir); cls.pin=pin
        manifest=cls.root/'manifest.json'; shutil.copyfile(keydir/'manifest.json',manifest); manifest.chmod(0o644)
        cls.keys={}; cls.endpoints={}
        for p,uid in zip(PREDICATES,EVAL):
            d=cls.private(p,uid); k=d/'key'; shutil.move(keydir/(p+'.key'),k); os.chown(k,uid,uid); k.chmod(0o600); cls.keys[p]=k
            s=cls.endpoint(p,uid); cls.endpoints[p]={'uid':uid,'socket':str(s)}
            cls.configs[p]=cls.config(p,dict(uid=uid,predicate=p,controller_uid=CTRL,key=str(k),manifest_pin=pin,socket=str(s)))
            cls.start(p,'evaluator',uid,s)
        d=cls.private('operator',ADMIN); cls.admin_key=d/'key'; key=Ed25519PrivateKey.generate(); cls.admin_key.write_bytes(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())); cls.admin_key.chmod(0o600); os.chown(cls.admin_key,ADMIN,ADMIN)
        d=cls.private('controller',CTRL); cls.state=d/'state'; cls.anchor=d/'anchor'; cls.sock=cls.endpoint('controller',CTRL)
        cfg=dict(uid=CTRL,agent_uid=AGENT,admin_uid=ADMIN,supervisor_uid=SUP,endpoints=cls.endpoints,anchor=str(cls.anchor),state=str(cls.state),manifest=str(manifest),manifest_pin=pin,unused_keys=str(d/'nonexistent'),socket=str(cls.sock),bootstrap=True,principal='agent',admin_public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),policy=asdict(Policy(1,1,(A.key,),(),PREDICATES,10)),contract=asdict(Contract(1,('sample',),('write',),(),True)),budget=1000)
        cls.configs['controller']=cls.config('controller',cfg); cls.start('controller','controller',CTRL,cls.sock)
    @classmethod
    def private(cls,name,uid):
        p=cls.root/('private-'+name); p.mkdir(mode=0o700); os.chown(p,uid,uid); return p
    @classmethod
    def endpoint(cls,name,uid):
        p=cls.root/('sock-'+name); p.mkdir(mode=0o711); p.chmod(0o711); os.chown(p,uid,uid); return p/'rpc'
    @classmethod
    def config(cls,name,value):
        p=cls.root/(name+'.json'); p.write_bytes(canonical(value)); p.chmod(0o644); return p
    @classmethod
    def start(cls,name,role,uid,sock):
        proc=subprocess.Popen(argv(uid,str(cls.code/'domains.py'),role,str(cls.configs[name])),cwd=cls.code,env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); cls.processes[name]=proc
        for _ in range(100):
            if proc.poll() is not None: raise RuntimeError(proc.stderr.read().decode())
            if sock.exists(): return
            time.sleep(.03)
        raise RuntimeError('service start timeout')
    @classmethod
    def stop(cls,name):
        p=cls.processes.pop(name); p.terminate()
        try: p.wait(3)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        p.stderr.close()
    @classmethod
    def stop_all(cls):
        for name in list(cls.processes): cls.stop(name)
    def run_as(self,uid,code,*args):
        p=subprocess.run(argv(uid,'-c',code,*map(str,args)),cwd=self.code,env=ENV,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr.decode()); return p.stdout.decode().strip()
    def call(self,uid,req,sock=None,server=CTRL): return json.loads(self.run_as(uid,CLIENT,sock or self.sock,server,json.dumps(req)))
    def calls(self,uid,requests):
        code='''import json,sys; from domains import exchange; print(json.dumps([exchange(sys.argv[1],int(sys.argv[2]),r,20) for r in json.loads(sys.argv[3])]))'''
        return json.loads(self.run_as(uid,code,self.sock,CTRL,json.dumps(requests)))
    def admin(self,op,args=None): return json.loads(self.run_as(ADMIN,SIGN,self.sock,CTRL,self.admin_key,op,json.dumps(args or {})))
    def prepare(self):
        self.assertTrue(self.admin('recover')['ok']); self.assertTrue(self.admin('approve',dict(action=asdict(A),ttl=60_000_000_000))['ok'])
    def test_01_recovery_required(self): self.assertFalse(self.call(AGENT,dict(op='submit',action=asdict(A)))['ok'])
    def test_02_lifecycle(self):
        self.prepare(); r=self.call(AGENT,dict(op='submit',action=asdict(A))); self.assertTrue(r['ok'],r); self.assertEqual(r['result']['status'],'EXECUTED_UNVERIFIED')
    def test_03_agent_admin_denied(self):
        self.assertTrue(all(not x['ok'] for x in self.calls(AGENT,[dict(op=op) for op in ('head','admin','observe','snapshot','dispatch_mock','recover','evaluate','cancel')])))
    def test_04_agent_file_read_write_denied(self):
        code='''import sys; from pathlib import Path
for name in sys.argv[1:]:
 for mode in ('rb','r+b'):
  try:
   with open(name,mode): pass
  except PermissionError: continue
  raise AssertionError('opened protected file')
print('denied')'''
        self.assertEqual(self.run_as(AGENT,code,self.state,self.anchor,self.admin_key,*self.keys.values()),'denied')
    def test_05_controller_cannot_read_keys(self):
        code='''import sys
for p in sys.argv[1:]:
 try: open(p,'rb').close()
 except PermissionError: continue
 raise AssertionError('key exposed')
print('denied')'''
        self.assertEqual(self.run_as(CTRL,code,self.admin_key,*self.keys.values()),'denied')
    def test_06_evaluator_cross_domain_denied(self):
        code='''import sys
for p in sys.argv[1:]:
 try: open(p,'rb').close()
 except PermissionError: continue
 raise AssertionError('cross-domain read')
print('denied')'''
        for p,uid in zip(PREDICATES,EVAL):
            self.assertEqual(self.run_as(uid,code,self.state,self.anchor,self.admin_key,*[v for k,v in self.keys.items() if k!=p]),'denied')
    def test_07_agent_cannot_request_signature(self):
        code='''import socket,sys; from domains import receive
for p in sys.argv[1:]:
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
  s.connect(p); assert receive(s)=={'ok':False,'result':'BLOCKED'}
print('denied')'''
        self.assertEqual(self.run_as(AGENT,code,*[e['socket'] for e in self.endpoints.values()]),'denied')
    def test_08_wrong_server_identity(self):
        code='''import sys; from domains import exchange; from kernel import Rejected
try: exchange(sys.argv[1],int(sys.argv[2]),{'op':'head'})
except Rejected: print('denied')
else: raise AssertionError('wrong server accepted')'''
        self.assertEqual(self.run_as(ADMIN,code,self.sock,SUP),'denied')
    def test_09_supervisor_read_only(self):
        self.prepare(); r=self.call(SUP,{'op':'observe'}); self.assertEqual(r,{'ok':True,'result':{'status':'OBSERVED_HEALTHY','authorization':False}})
        self.assertTrue(all(not x['ok'] for x in self.calls(SUP,[{'op':op} for op in ('admin','head','submit')])))
    def test_10_forged_admin(self):
        self.assertFalse(self.call(ADMIN,{'op':'admin','command':{'body':{},'signature':'0'*128}})['ok'])
    def test_11_principal_and_scope(self):
        self.prepare()
        self.assertTrue(all(not x['ok'] for x in self.calls(AGENT,[{'op':'submit','action':{**asdict(A),**change}} for change in ({'principal':'operator'},{'resource':'outside'},{'effect':'delete'},{'cost':11})])))
    def test_12_malformed_and_oversize(self):
        code='''import socket,struct,sys,json
from domains import receive
for raw in (struct.pack('!I',65537),struct.pack('!I',2)+b'[]',struct.pack('!I',19)+b'{"op":1,"op":2}    '):
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
  s.connect(sys.argv[1]); s.sendall(raw); s.shutdown(socket.SHUT_WR); assert receive(s)['ok'] is False
print('denied')'''
        self.assertEqual(self.run_as(AGENT,code,self.sock),'denied')
    def test_13_agent_cannot_replace_endpoint(self):
        code='''import os,sys
for p in sys.argv[1:]:
 try: os.unlink(p)
 except PermissionError: continue
 raise AssertionError('socket unlinked')
print('denied')'''
        self.assertEqual(self.run_as(AGENT,code,self.sock,*[e['socket'] for e in self.endpoints.values()]),'denied')
    def test_14_evaluator_loss(self):
        self.prepare(); p='source'; self.stop(p)
        try:
            self.assertFalse(self.call(AGENT,{'op':'submit','action':asdict(A)})['ok']); self.assertEqual(self.call(SUP,{'op':'observe'})['result']['status'],'UNAVAILABLE_OR_INVALID')
        finally:
            sock=Path(self.endpoints[p]['socket']); sock.unlink(); self.start(p,'evaluator',EVAL[0],sock)
    def test_15_nonroot_no_privilege(self):
        code='''import os,sys; from domains import identity; identity(int(sys.argv[1])); print('restricted')'''
        for uid in UIDS: self.assertEqual(self.run_as(uid,code,uid),'restricted')
    def test_16_agent_code_and_config_immutable(self):
        code='''import sys
for p in sys.argv[1:]:
 try: open(p,'r+b').close()
 except PermissionError: continue
 raise AssertionError('writeable trusted file')
print('denied')'''
        self.assertEqual(self.run_as(AGENT,code,self.code/'domains.py',self.configs['controller'],self.root/'manifest.json'),'denied')

if __name__=='__main__': unittest.main()
