"""Linux UID-separated reference service boundary. Trusted provisioning; mock effects only.
No sandbox for arbitrary agent code; root, controller compromise and host integrity out of scope.
"""
import json, os, socket, struct, sys, time
from pathlib import Path
from dataclasses import asdict
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from anchored import AnchoredKernel
from isolated import PREDICATES, LIMIT
from kernel import canonical, pairs, Rejected, Policy, Contract, parse_action
from sentinel_worker import evaluate

TIMEOUT=3.0

def peer_uid(s):
    return struct.unpack('3i',s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]

def read_exact(s,n,deadline):
    out=bytearray()
    while len(out)<n:
        remaining=deadline-time.monotonic()
        if remaining<=0: raise Rejected('IPC deadline')
        s.settimeout(remaining)
        chunk=s.recv(n-len(out))
        if not chunk: raise Rejected('truncated frame')
        out.extend(chunk)
    return bytes(out)

def receive(s,timeout=TIMEOUT):
    deadline=time.monotonic()+timeout
    n=struct.unpack('!I',read_exact(s,4,deadline))[0]
    if not 0<n<=LIMIT: raise Rejected('frame limit')
    raw=read_exact(s,n,deadline)
    obj=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(Rejected('nonfinite')))
    if type(obj) is not dict: raise Rejected('object required')
    return obj

def send(s,obj,timeout=TIMEOUT):
    raw=canonical(obj)
    if not 0<len(raw)<=LIMIT: raise Rejected('frame limit')
    s.settimeout(timeout); s.sendall(struct.pack('!I',len(raw))+raw)

def exchange(path,uid,obj,timeout=TIMEOUT):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(timeout); s.connect(str(path))
        if peer_uid(s)!=uid: raise Rejected('server identity mismatch')
        send(s,obj,timeout); return receive(s,timeout)

def identity(uid):
    if sys.platform!='linux' or type(uid) is not int or uid<=0 or os.getuid()!=uid or os.geteuid()!=uid or os.getgroups():
        raise Rejected('nonroot service identity and empty supplementary groups required')
    status=Path('/proc/self/status').read_text().splitlines()
    fields=dict(line.split(':',1) for line in status if ':' in line)
    if fields.get('NoNewPrivs','').strip()!='1' or any(int(fields[k].strip(),16) for k in ('CapEff','CapPrm','CapAmb','CapInh')):
        raise Rejected('unexpected process privilege')

def trusted_config(path):
    p=Path(path); st=p.stat()
    if st.st_uid!=0 or st.st_mode&0o022 or st.st_size>LIMIT: raise Rejected('untrusted config')
    return json.loads(p.read_bytes(),object_pairs_hook=pairs)

def serve(path,allowed,handler):
    # Trusted provisioner creates parent directory; never unlink an existing endpoint.
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        listener.bind(str(path)); os.chmod(path,0o666); listener.listen(8)
        while True:
            conn,_=listener.accept()
            with conn:
                try:
                    uid=peer_uid(conn)
                    if uid not in allowed: raise Rejected('peer denied')
                    req=receive(conn); response=handler(uid,req)
                    send(conn,{'ok':True,'result':response})
                except (Exception,):
                    # Never return private state, tracebacks or error details to clients.
                    try: send(conn,{'ok':False,'result':'BLOCKED'})
                    except (OSError,ValueError): pass

def evaluator(cfg):
    identity(cfg['uid']); p=cfg['predicate']; controller=cfg['controller_uid']
    if p not in PREDICATES or controller==cfg['uid'] or controller<=0: raise Rejected('invalid evaluator config')
    keypath=Path(cfg['key']); st=keypath.stat()
    if st.st_uid!=cfg['uid'] or st.st_mode&0o077 or st.st_size!=32: raise Rejected('private key ownership')
    key=Ed25519PrivateKey.from_private_bytes(keypath.read_bytes())
    def handler(uid,req):
        if set(req)!={'kind','predicate','session','manifest','challenge','binding','snapshot'} or req['predicate']!=p or req['manifest']!=cfg['manifest_pin']:
            raise Rejected('invalid evaluator request')
        if req['kind']=='probe' and req['binding'] is None and req['snapshot'] is None: outcome='PASS'
        elif req['kind']=='evaluate': outcome=evaluate(p,req['snapshot'],req['binding'])
        else: raise Rejected('invalid kind')
        body={k:req[k] for k in ('kind','predicate','session','manifest','challenge','binding')}; body['outcome']=outcome
        return {'body':body,'signature':key.sign(b'ac-isolated-report-v1\0'+canonical(body)).hex()}
    serve(cfg['socket'],{controller},handler)

class DomainKernel(AnchoredKernel):
    def __init__(self,*args,endpoints,**kw):
        super().__init__(*args,**kw)
        if set(endpoints)!=set(PREDICATES) or len({x['uid'] for x in endpoints.values()})!=len(PREDICATES): raise Rejected('distinct evaluator domains required')
        if any(type(x['uid']) is not int or x['uid']<=0 or x['uid']==os.geteuid() for x in endpoints.values()): raise Rejected('invalid evaluator UID')
        self.endpoints=endpoints
    def _exchange(self,req):
        self._check_worker(); p=req['predicate']; ep=self.endpoints[p]
        try:
            envelope=exchange(ep['socket'],ep['uid'],req,self._timeout)
            if envelope.get('ok') is not True: raise Rejected('evaluator rejected')
            env=envelope['result']; body=self._verify(env,p)
            if any(body[k]!=req[k] for k in ('kind','predicate','session','manifest','challenge','binding')): raise Rejected('response binding mismatch')
            self._check_worker(); return env
        except Exception as exc: raise Rejected('domain evaluator unavailable or invalid') from exc

def controller(cfg,kernel_class=DomainKernel):
    identity(cfg['uid']); agent=cfg['agent_uid']; admin=cfg['admin_uid']; supervisor=cfg['supervisor_uid']
    ids=[cfg['uid'],agent,admin,supervisor,*[e['uid'] for e in cfg['endpoints'].values()]]
    if any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids): raise Rejected('domain UID collision')
    kw=dict(anchor_path=cfg['anchor'],manifest_path=cfg['manifest'],manifest_pin=cfg['manifest_pin'],key_directory=cfg['unused_keys'],endpoints=cfg['endpoints'],timeout=2.0)
    p=dict(cfg['policy']); p['permits']=tuple(map(tuple,p['permits'])); p['denies']=tuple(map(tuple,p['denies'])); p['required']=tuple(p['required'])
    c=dict(cfg['contract']); c.update({k:tuple(c[k]) for k in ('scope','required','forbidden')})
    # Explicit trusted bootstrap only. Restart never silently creates a missing store.
    if cfg['bootstrap'] is True:
        k=kernel_class.create(cfg['state'],Policy(**p),Contract(**c),cfg['budget'],principal=cfg['principal'],admin_public=cfg['admin_public'],**kw)
    elif cfg['bootstrap'] is False: k=kernel_class(cfg['state'],**kw); k.head()
    else: raise Rejected('invalid bootstrap')
    def handler(uid,r):
        op=r.get('op')
        if uid==admin:
            if op=='head' and set(r)=={'op'}: return k.head()
            if op=='admin' and set(r)=={'op','command'}: k.admin(r['command']); return 'ACCEPTED'
        if uid==supervisor and op=='observe' and set(r)=={'op'}: return k.supervise()
        if uid==agent and op=='submit' and set(r)=={'op','action'}:
            raw=canonical(r['action']); a=parse_action(raw)
            if a.principal!=cfg['principal']: raise Rejected('principal mismatch')
            t=k.begin(raw,ttl=30_000_000_000); d,commitment=k.commit(t,k.evaluate(t))
            if not d.eligible or commitment is None: raise Rejected('not admitted')
            if not k.dispatch_mock(commitment.token,raw): raise Rejected('dispatch blocked')
            return {'status':k.reconcile(t),'attempt':t}
        raise Rejected('operation not permitted for peer')
    serve(cfg['socket'],{admin,agent,supervisor},handler)

def main():
    if len(sys.argv)!=3 or sys.argv[1] not in ('controller','evaluator'): raise SystemExit(2)
    cfg=trusted_config(sys.argv[2]); {'controller':controller,'evaluator':evaluator}[sys.argv[1]](cfg)

if __name__=='__main__': main()
