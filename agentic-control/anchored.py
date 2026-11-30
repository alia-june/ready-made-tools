"""v0.6 trusted-host checkpoint and administrative authentication reference model.
Separate storage is not independent OS ownership. Mock effects only.
Cross-store failures quarantine; there is deliberately no automatic rebaseline.
"""
import hashlib, json, os, sqlite3, subprocess, sys, threading, time
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from kernel import Action, Policy, Contract, Rejected, Decision, canonical, digest, pairs, integer
from durable import DurableKernel, VERSION
from isolated import IsolatedKernel, LIMIT, WORKER

ADMIN_DOMAIN=b'ac-admin-v1\0'
MAX_STATE=8*1024*1024
MAX_COMMAND=65536


def public_key(raw):
    if type(raw) is not str or len(raw)!=64: raise Rejected('invalid admin key')
    try: return Ed25519PublicKey.from_public_bytes(bytes.fromhex(raw))
    except ValueError as e: raise Rejected('invalid admin key') from e


def sign_command(key,head,operation,args,expires):
    """Offline/trusted admin helper. Never pass private key to controller."""
    body=dict(head=head,operation=operation,args=args,expires=expires)
    return dict(body=body,signature=key.sign(ADMIN_DOMAIN+canonical(body)).hex())


def bounded_worker(argv,raw,timeout,limit=LIMIT):
    """Drain both pipes with a hard combined retained-output bound; kill on overflow.
    Does not provide CPU/memory/process-tree quotas or sandboxing.
    """
    if len(raw)>limit: raise Rejected('IPC request limit')
    with subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
        out=bytearray(); total=0; lock=threading.Lock(); bad=threading.Event()
        def stop():
            bad.set()
            try: proc.kill()
            except OSError: pass
        def read(pipe,keep):
            nonlocal total
            try:
                while chunk:=pipe.read1(4096):
                    with lock:
                        total+=len(chunk)
                        if total>limit: stop(); return
                        if keep: out.extend(chunk)
            except (OSError,ValueError): stop()
        def write():
            try: proc.stdin.write(raw); proc.stdin.close()
            except (OSError,ValueError): stop()
        threads=[threading.Thread(target=read,args=(proc.stdout,True),daemon=True),threading.Thread(target=read,args=(proc.stderr,False),daemon=True),threading.Thread(target=write,daemon=True)]
        for t in threads: t.start()
        deadline=time.monotonic()+timeout
        try:
            proc.wait(timeout=max(0,deadline-time.monotonic()))
            for t in threads: t.join(max(0,deadline-time.monotonic()))
            if bad.is_set() or any(t.is_alive() for t in threads) or proc.returncode!=0: raise Rejected('IPC failed or exceeded limit')
            return bytes(out)
        except subprocess.TimeoutExpired as e: raise Rejected('IPC timeout') from e
        finally:
            if proc.poll() is None: proc.kill()
            proc.wait()
            for t in threads: t.join(.1)

class AnchoredKernel(IsolatedKernel):
    _anchored_adapter=True
    def __init__(self,path,*,anchor_path,**kw):
        super().__init__(path,**kw)
        self.anchor_path=Path(anchor_path).resolve()
        if self.anchor_path==Path(path).resolve(): raise Rejected('separate anchor required')
    @contextmanager
    def _anchor(self):
        db=None
        try:
            db=sqlite3.connect(self.anchor_path.as_uri()+'?mode=rw',uri=True,timeout=5,isolation_level=None)
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); yield db
        except (sqlite3.Error,OSError) as e: raise Rejected('anchor unavailable') from e
        finally:
            if db is not None: db.close()
    @staticmethod
    def _row_fingerprint(row):
        if not row or row[0]!=VERSION or len(row[3])>MAX_STATE: raise Rejected('invalid state checkpoint')
        return digest('anchor-state-v1',[row[0],row[1],row[2],hashlib.sha256(row[3]).hexdigest(),row[4]])
    def _fingerprint(self):
        try:
            with self._connection() as db:
                row=db.execute('SELECT version,clock,capacity,payload,checksum FROM state WHERE id=1').fetchone()
            return self._row_fingerprint(row)
        except (sqlite3.Error,OSError,TypeError) as e: raise Rejected('state unavailable') from e
    @classmethod
    def create(cls,path,policy,contract,budget,*,principal,anchor_path,admin_public,**kw):
        public_key(admin_public)
        self=cls(path,anchor_path=anchor_path,**kw)
        # Bootstrap is an explicitly trusted provisioning operation; never open existing paths.
        fd=os.open(self.anchor_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        DurableKernel.create(path,policy,contract,budget,principal=principal,clock=self.clock,isolation_required=True,anchor_required=True)
        with self._anchor() as db:
            db.execute('CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), seq INTEGER NOT NULL, fingerprint TEXT NOT NULL, admin TEXT NOT NULL, manifest TEXT NOT NULL)')
            db.execute('INSERT INTO head VALUES(1,0,?,?,?)',(self._fingerprint(),admin_public,self._pin)); db.commit()
        return self
    def _head(self,db):
        row=db.execute('SELECT seq,fingerprint,admin,manifest FROM head WHERE id=1').fetchone()
        if not row or row[3]!=self._pin or row[1]!=self._fingerprint(): raise Rejected('checkpoint mismatch: quarantined')
        return dict(seq=row[0],fingerprint=row[1],admin=row[2],manifest=row[3],target_session=self._session)
    def head(self):
        with self._anchor() as db: return self._head(db)
    def _transaction(self,operation,*,observe=False,command=None):
        with self._anchor() as db:
            head=self._head(db)
            admin=head['admin']
            if command is not None:
                body=self._validate_command(command,head)
                if body['operation']=='rotate_admin': admin=body['args']['public_key']; public_key(admin)
            def op(k):
                if not any(name=='ANCHOR_REQUIRED' for name,_ in k._audit): raise Rejected('anchor marker missing')
                result=operation(k)
                if command is not None: k._audit.append(('ADMIN_COMMAND',canonical(command).decode('ascii')))
                # Reject growth before operational commit (conservative cap, not archival policy).
                from durable import dump
                if len(canonical(dump(k)))>MAX_STATE: raise Rejected('state capacity exhausted')
                return result
            # All compliant writers serialize on anchor. Between stores, a crash may quarantine.
            new=[]
            def verify(row):
                if self._row_fingerprint(row)!=head['fingerprint']: raise Rejected('checkpoint changed before transaction')
            result=DurableKernel._run(self,op,observe=observe,verify_row=verify,record_row=lambda row:new.append(self._row_fingerprint(row)))
            if not observe:
                self._fault('before_anchor_commit')
                db.execute('UPDATE head SET seq=?,fingerprint=?,admin=? WHERE id=1',(head['seq']+1,new[0],admin)); db.commit()
                self._fault('after_anchor_commit')
            return result
    def _run(self,operation,*,observe=False):
        def op(k):
            if not observe: self._gate(k)
            return operation(k)
        return self._transaction(op,observe=observe)
    def _validate_command(self,command,head):
        try:
            if type(command) is not dict or set(command)!={'body','signature'} or len(canonical(command))>MAX_COMMAND: raise ValueError('envelope')
            b=command['body']; sig=command['signature']
            if type(b) is not dict or set(b)!={'head','operation','args','expires'} or b['head']!=head or type(b['args']) is not dict: raise ValueError('binding')
            if type(b['expires']) is not int or not self._now()<b['expires']<=self._now()+60_000_000_000: raise ValueError('expiry')
            if type(sig) is not str or len(sig)!=128: raise ValueError('signature size')
            public_key(head['admin']).verify(bytes.fromhex(sig),ADMIN_DOMAIN+canonical(b)); return b
        except Exception as e: raise Rejected('administrative command rejected') from e
    def admin(self,command):
        # Verify and freeze caller input before using it; no generic callable in command format.
        try:
            raw=canonical(command)
            if len(raw)>MAX_COMMAND: raise ValueError('size')
            command=json.loads(raw,object_pairs_hook=pairs)
        except Exception as e: raise Rejected('invalid administrative command') from e
        def op(k):
            b=command['body']; name=b['operation']; a=b['args']
            if name=='recover' and not a:
                self._check_worker(); cancelled=[c.attempt for c in k._commits.values() if self._cancel(k,c)]
                k._approvals.clear(); k._state+=1; k._audit.append(('RECOVERED',str(k._state))); k._audit.append(('ISOLATED_SESSION',self._session_record())); return tuple(cancelled)
            self._gate(k)
            if name=='approve' and set(a)=={'action','ttl'}: return k.approve(Action(**a['action']),a['ttl'])
            if name=='revoke' and set(a)=={'predicate'} and type(a['predicate']) is str: return k.revoke(a['predicate'])
            if name=='health' and set(a)=={'healthy'}: return k.set_health(a['healthy'])
            if name=='rotate_admin' and set(a)=={'public_key'}:
                public_key(a['public_key']); k._approvals.clear(); k._state+=1; return None
            if name=='restrict_policy' and set(a)=={'policy'}:
                p=dict(a['policy']); p['permits']=tuple(map(tuple,p['permits'])); p['denies']=tuple(map(tuple,p['denies'])); p['required']=tuple(p['required']); p=Policy(**p); old=k._policy
                if not set(p.permits)<=set(old.permits) or not set(old.denies)<=set(p.denies) or not set(old.required)<=set(p.required) or p.max_cost>old.max_cost: raise Rejected('policy expansion')
                return k.update_policy(p)
            raise Rejected('unsupported administrative operation')
        return self._transaction(op,command=command)
    # The trusted-host administration shortcuts from v0.5 are disabled in this adapter.
    def _unsigned(self,*args,**kwargs): raise Rejected('signed administrative command required')
    approve=update_policy=update_contract=set_health=revoke=recover=_unsigned
    def _exchange(self,req):
        self._check_worker(); p=req['predicate']; raw=canonical(req)
        try:
            output=bounded_worker([sys.executable,'-I',str(WORKER),p,str(self._key_directory/(p+'.key'))],raw,self._timeout)
            env=json.loads(output,object_pairs_hook=pairs); body=self._verify(env,p)
            if any(body[k]!=req[k] for k in ('kind','predicate','session','manifest','challenge','binding')): raise Rejected('response binding mismatch')
            self._check_worker(); return env
        except Exception as e: raise Rejected('bounded evaluator exchange failed') from e
    def commit(self,t,r):
        try:
            # Freeze exact signed evidence before evaluation and persistence.
            raw=canonical(r)
            if len(raw)>LIMIT: raise Rejected('report set too large')
            r=json.loads(raw,object_pairs_hook=pairs)
            required=self._live_required(); self._probe(required)
            def op(k):
                if required!=self._required(k): raise Rejected('coverage changed')
                self._check_worker(); decision,commitment=k.commit(t,self._translate(k,t,r))
                if commitment is not None: k._audit.append(('SIGNED_EVIDENCE',canonical(dict(attempt=t,reports=r)).decode('ascii')))
                return decision,commitment
            return self._run(op)
        except (Rejected,KeyError,TypeError,ValueError): return Decision(False,('ANCHORED_GATE_REJECTED',)),None
    def supervise(self):
        """Point-in-time health observation, never admission or authorization."""
        try:
            def inspect(k):
                self._gate(k)
                if not k._healthy: raise Rejected('control plane unhealthy')
                return self._required(k)
            required=self._run(inspect,observe=True)
            self._probe(required)
            return {'status':'OBSERVED_HEALTHY','authorization':False}
        except (Rejected,OSError,ValueError):
            return {'status':'UNAVAILABLE_OR_INVALID','authorization':False}
