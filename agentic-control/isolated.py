"""v0.5 reference boundary: trusted host, subprocess separation, signed evaluator output.
Not OS privilege isolation. The legacy DurableKernel is trusted-host-only, not an agent API.
"""
from dataclasses import asdict
import hashlib, json, os, secrets, subprocess, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, PublicFormat, NoEncryption
from kernel import canonical, digest, pairs, Rejected, Decision, Report, Outcome
from durable import DurableKernel

PREDICATES=('source','semantic','authority','integrity')
WORKER=Path(__file__).with_name('sentinel_worker.py').resolve()
LIMIT=65536

def filehash(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def provision(directory):
    """Development fixture only. Separate deployment admin must provision and pin independently."""
    directory=Path(directory); directory.mkdir(mode=0o700,exist_ok=False)
    manifest={'protocol':'ac-isolated-v1','worker_sha256':filehash(WORKER),'public_keys':{}}
    for p in PREDICATES:
        key=Ed25519PrivateKey.generate()
        fd=os.open(directory/(p+'.key'),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f: f.write(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()))
        manifest['public_keys'][p]=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    raw=canonical(manifest); (directory/'manifest.json').write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()

class IsolatedKernel(DurableKernel):
    _isolated_adapter=True
    def __init__(self,path,*,manifest_path,manifest_pin,key_directory,clock=None,fault=None,timeout=2.0):
        super().__init__(path,clock=clock,fault=fault)
        self._session=secrets.token_hex(32); self._pin=manifest_pin; self._key_directory=Path(key_directory).resolve(); self._timeout=timeout
        raw=Path(manifest_path).read_bytes()
        if len(raw)>LIMIT or hashlib.sha256(raw).hexdigest()!=manifest_pin: raise Rejected('manifest pin mismatch')
        try:
            m=json.loads(raw,object_pairs_hook=pairs)
            if set(m)!={'protocol','worker_sha256','public_keys'} or m['protocol']!='ac-isolated-v1' or set(m['public_keys'])!=set(PREDICATES): raise ValueError('manifest schema')
            self._public={p:Ed25519PublicKey.from_public_bytes(bytes.fromhex(v)) for p,v in m['public_keys'].items()}
            if len(set(m['public_keys'].values()))!=len(PREDICATES): raise ValueError('duplicate evaluator keys')
            self._worker_hash=m['worker_sha256']
        except Exception as e: raise Rejected('invalid manifest') from e
        self._check_worker()
    @classmethod
    def create(cls,path,policy,contract,budget,*,principal,manifest_path,manifest_pin,key_directory,clock=None,fault=None,timeout=2.0):
        self=cls(path,manifest_path=manifest_path,manifest_pin=manifest_pin,key_directory=key_directory,clock=clock,fault=fault,timeout=timeout)
        DurableKernel.create(path,policy,contract,budget,principal=principal,clock=clock,isolation_required=True)
        return self
    def _check_worker(self):
        try:
            if filehash(WORKER)!=self._worker_hash: raise Rejected('evaluator build mismatch')
        except OSError as e: raise Rejected('evaluator unavailable') from e
    def _session_record(self): return self._session+':'+self._pin
    def _gate(self,k):
        latest=next((v for name,v in reversed(k._audit) if name=='ISOLATED_SESSION'),None)
        if latest!=self._session_record(): raise Rejected('recovery required or session superseded')
    def _run(self,operation,*,observe=False):
        # Observation/reconciliation remains possible without recovery or live evaluators.
        def op(k):
            if not observe: self._gate(k)
            return operation(k)
        return super()._run(op,observe=observe)
    def recover(self):
        # A trusted administrative takeover, serialized with all other state transitions.
        self._check_worker()
        def op(k):
            cancelled=[c.attempt for c in k._commits.values() if self._cancel(k,c)]
            k._approvals.clear(); k._state+=1; k._audit.append(('RECOVERED',str(k._state)))
            k._audit.append(('ISOLATED_SESSION',self._session_record())); return tuple(cancelled)
        return super()._run(op)
    def _request(self,p,kind,*,binding=None,snapshot=None):
        return dict(kind=kind,predicate=p,session=self._session,manifest=self._pin,challenge=secrets.token_hex(32),binding=binding,snapshot=snapshot)
    def _verify(self,envelope,p):
        try:
            if type(envelope) is not dict or set(envelope)!={'body','signature'}: raise ValueError('envelope')
            body=envelope['body']; sig=envelope['signature']
            if type(body) is not dict or set(body)!={'kind','predicate','session','manifest','challenge','binding','outcome'}: raise ValueError('body')
            if body['predicate']!=p or body['session']!=self._session or body['manifest']!=self._pin: raise ValueError('identity')
            if type(sig) is not str or len(sig)!=128 or len(canonical(body))>LIMIT: raise ValueError('size')
            self._public[p].verify(bytes.fromhex(sig),b'ac-isolated-report-v1\0'+canonical(body))
            Outcome(body['outcome']); return body
        except Exception as e: raise Rejected('invalid evaluator signature or envelope') from e
    def _exchange(self,req):
        self._check_worker(); p=req['predicate']; raw=canonical(req)
        if len(raw)>LIMIT: raise Rejected('request too large')
        try:
            proc=subprocess.run([sys.executable,'-I',str(WORKER),p,str(self._key_directory/(p+'.key'))],input=raw,capture_output=True,timeout=self._timeout,check=True)
            if len(proc.stdout)>LIMIT: raise Rejected('response too large')
            env=json.loads(proc.stdout,object_pairs_hook=pairs); body=self._verify(env,p)
            if any(body[k]!=req[k] for k in ('kind','predicate','session','manifest','challenge','binding')): raise Rejected('response binding mismatch')
            self._check_worker(); return env
        except Exception as e: raise Rejected('evaluator unavailable or invalid response') from e
    def _required(self,k):
        required=k._policy.required
        if not required or any(p not in self._public or p not in k._keys for p in required): raise Rejected('sentinel coverage unavailable')
        return required
    def _probe(self,required):
        for p in required:
            if self._exchange(self._request(p,'probe'))['body']['outcome']!='PASS': raise Rejected('sentinel unavailable')
    def evaluate(self,t):
        def op(k):
            required=self._required(k); a,b=k._attempts[t]; approval=k._approvals.get(b.action)
            s=dict(action=asdict(a),contract=asdict(k._contract),policy=asdict(k._policy),principal=k._principal,approval=asdict(approval) if approval else None,budget=k._budget,healthy=k._healthy,registered=list(k._keys),deployment=k._deployment,state=k._state,now=k._now())
            return required,asdict(b),s
        required,b,s=self._run(op)
        return tuple(self._exchange(self._request(p,'evaluate',binding=b,snapshot=s)) for p in required)
    def _translate(self,k,t,envelopes):
        if type(envelopes) not in (tuple,list) or len(envelopes)>len(PREDICATES): raise Rejected('invalid report set')
        required=self._required(k); _,b=k._attempts[t]; reports=[]; seen=set()
        for env in envelopes:
            try: p=env['body']['predicate']
            except Exception as e: raise Rejected('invalid report') from e
            if type(p) is not str or p not in required or p in seen: raise Rejected('invalid coverage')
            seen.add(p); body=self._verify(env,p)
            if body['kind']!='evaluate' or body['binding']!=asdict(b): raise Rejected('invalid evaluation binding')
            o=Outcome(body['outcome']); reports.append(Report(p,b,o,k._mac(p,b,o)))
        if seen!=set(required): raise Rejected('missing coverage')
        return tuple(reports)
    def decide(self,t,r):
        def op(k): return k.decide(t,self._translate(k,t,r))
        try: return self._run(op)
        except (Rejected,KeyError): return Decision(False,('ISOLATED_GATE_REJECTED',))
    def _live_required(self): return self._run(lambda k:self._required(k))
    def commit(self,t,r):
        try:
            required=self._live_required(); self._probe(required)
            def op(k):
                if required!=self._required(k): raise Rejected('coverage changed')
                self._check_worker(); decision, commitment=k.commit(t,self._translate(k,t,r))
                if commitment is not None: k._audit.append(('ISOLATED_REPORTS',digest('signed-reports-v1',sorted(r,key=lambda e:e['body']['predicate']))))
                return decision,commitment
            return self._run(op)
        except (Rejected,KeyError): return Decision(False,('ISOLATED_GATE_REJECTED',)),None
    def dispatch_mock(self,token,raw):
        # Probe is an observation, not a guarantee of continuous availability.
        try:
            required=self._live_required(); self._probe(required)
            # Enforce identical coverage in the same transaction as the effect.
            def op(k):
                if required!=self._required(k): raise Rejected('coverage changed')
                self._check_worker(); c=k._commits.get(token) if type(token) is str else None
                before=k._status.get(c.attempt) if c else None
                ok=k.dispatch_mock(token,raw)
                if c and before=='COMMITTED' and k._status[c.attempt]=='STOPPED':
                    k._budget+=c.action.cost; k._state+=1; k._audit.append(('REFUNDED',c.attempt))
                return ok
            return self._run(op)
        except Rejected: return False
