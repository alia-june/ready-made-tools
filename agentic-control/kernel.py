"""Isolated, in-process reference model. No real tool execution or security sandbox."""
from dataclasses import dataclass, asdict, replace
from enum import Enum
import hashlib, hmac, json, re, threading, secrets, time

MAX_BYTES = 8192
IDENT = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}\Z', re.ASCII)
class Rejected(ValueError): pass
class Outcome(str, Enum):
    PASS='PASS'; FAIL='FAIL'; UNKNOWN='UNKNOWN'; CONFLICT='CONFLICT'
    ERROR='ERROR'; UNAVAILABLE='UNAVAILABLE'; NOT_APPLICABLE='NOT_APPLICABLE'

def ident(s):
    if type(s) is not str or not IDENT.fullmatch(s): raise Rejected('invalid identifier')
    return s

def integer(n, lo=0, hi=1_000_000):
    if type(n) is not int or not lo <= n <= hi: raise Rejected('invalid integer')
    return n

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def digest(domain, value):
    return hashlib.sha256(domain.encode('ascii')+b'\0'+canonical(value)).hexdigest()

def pairs(items):
    result={}
    for k,v in items:
        if k in result: raise Rejected('duplicate key')
        result[k]=v
    return result

def parse_action(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES: raise Rejected('invalid input size/type')
    try:
        d=json.loads(raw.decode('utf-8', errors='strict'), object_pairs_hook=pairs,
                     parse_constant=lambda _: (_ for _ in ()).throw(Rejected('nonfinite')))
        if type(d) is not dict or set(d)!= {'principal','effect','resource','cost'}: raise Rejected('schema mismatch')
        return Action(ident(d['principal']),ident(d['effect']),ident(d['resource']),integer(d['cost'],1))
    except (ValueError, TypeError, RecursionError, OverflowError) as exc: raise Rejected('invalid action') from exc

@dataclass(frozen=True)
class Action:
    principal:str; effect:str; resource:str; cost:int
    def __post_init__(self):
        ident(self.principal); ident(self.effect); ident(self.resource); integer(self.cost,1)
    @property
    def key(self): return (self.principal,self.effect,self.resource)

@dataclass(frozen=True)
class Policy:
    revision:int; epoch:int; permits:tuple; denies:tuple; required:tuple; max_cost:int
    def __post_init__(self):
        integer(self.revision,1); integer(self.epoch,1); integer(self.max_cost)
        for group in (self.permits,self.denies):
            if type(group) is not tuple: raise Rejected('policy tuple required')
            for rule in group:
                if type(rule) is not tuple or len(rule)!=3: raise Rejected('invalid rule')
                for v in rule: ident(v)
        if type(self.required) is not tuple or len(set(self.required))!=len(self.required): raise Rejected('invalid predicates')
        for v in self.required: ident(v)
    def allows(self,a): return a.key in self.permits and a.key not in self.denies and a.cost<=self.max_cost

@dataclass(frozen=True)
class Contract:
    revision:int; scope:tuple; required:tuple; forbidden:tuple; accepted:bool
    def __post_init__(self):
        integer(self.revision,1)
        if type(self.accepted) is not bool: raise Rejected('invalid acceptance')
        for group in (self.scope,self.required,self.forbidden):
            if type(group) is not tuple: raise Rejected('contract tuple required')
            for v in group: ident(v)
    @property
    def consistent(self): return not set(self.required)&set(self.forbidden)

@dataclass(frozen=True)
class Approval:
    action_digest:str; contract_digest:str; deadline:int

@dataclass(frozen=True)
class Binding:
    protocol:str; deployment:str; attempt:str; epoch:int; action:str; contract:str; policy:str
    state:int; evidence:str; issued:int; deadline:int

@dataclass(frozen=True)
class Report:
    predicate:str; binding:Binding; outcome:Outcome; mac:str

@dataclass(frozen=True)
class Decision:
    eligible:bool; reasons:tuple

@dataclass(frozen=True)
class Commitment:
    token:str; attempt:str; action:Action; binding:Binding

class Kernel:
    """Trusted host fixture owns this object; Python object isolation is NOT a security boundary.
    Simulates single-process atomicity; no crash persistence, real principal authentication or I/O.
    """
    def __init__(self, policy, contract, budget, *, principal, clock=None):
        self._lock=threading.RLock(); self._policy=policy; self._contract=contract
        self._principal=ident(principal); self._budget=integer(budget); self._state=0; self._clock=clock or time.monotonic_ns
        self._deployment=secrets.token_hex(16); self._keys={p:secrets.token_bytes(32) for p in ('source','semantic','authority','integrity')}
        self._attempts={}; self._approvals={}; self._commits={}; self._status={}; self._audit=[]; self._effects=[]
        self._healthy=True
    def _now(self):
        n=self._clock()
        if type(n) is not int or n<0: raise Rejected('clock unavailable')
        return n
    def _contract_hash(self): return digest('contract-v1',asdict(self._contract))
    def _policy_hash(self): return digest('policy-v1',asdict(self._policy))
    def _action_hash(self,a): return digest('action-v1',asdict(a))
    def approve(self,a,ttl=1_000_000_000):
        # Trusted fixture administration only, not an agent-facing method.
        with self._lock:
            integer(ttl,1,60_000_000_000); ah=self._action_hash(a)
            self._approvals[ah]=Approval(ah,self._contract_hash(),self._now()+ttl); self._state+=1
    def update_policy(self,p):
        with self._lock:
            if p.revision<=self._policy.revision or p.epoch<self._policy.epoch: raise Rejected('nonmonotonic revision')
            self._policy=p; self._state+=1
    def update_contract(self,c):
        with self._lock:
            if c.revision<=self._contract.revision: raise Rejected('nonmonotonic revision')
            self._contract=c; self._state+=1
    def set_health(self,healthy):
        with self._lock:
            if type(healthy) is not bool: raise Rejected('invalid health')
            self._healthy=healthy; self._state+=1
    def revoke(self,predicate):
        with self._lock:
            self._keys.pop(predicate,None); self._state+=1
    def _checks(self,a,now):
        c,p=self._contract,self._policy; ah=self._action_hash(a); approval=self._approvals.get(ah)
        return {'source':True, 'semantic':c.accepted and c.consistent,
                'authority':a.principal==self._principal and p.allows(a) and a.resource in c.scope and a.effect not in c.forbidden,
                'integrity':self._healthy and bool(p.required) and all(x in self._keys for x in p.required),
                'approval':approval is not None and approval.contract_digest==self._contract_hash() and now<approval.deadline,
                'budget':a.cost<=self._budget}
    def begin(self,raw,ttl=1_000_000_000):
        a=parse_action(raw); integer(ttl,1,60_000_000_000)
        with self._lock:
            now=self._now(); attempt=secrets.token_hex(16)
            evidence=digest('evidence-v1',self._checks(a,now))
            b=Binding('ac-ref-v1',self._deployment,attempt,self._policy.epoch,self._action_hash(a),self._contract_hash(),self._policy_hash(),self._state,evidence,now,now+ttl)
            self._attempts[attempt]=(a,b); return attempt
    def _mac(self,p,b,o):
        return hmac.new(self._keys[p],b'ac-report-v1\0'+canonical([p,asdict(b),o.value]),hashlib.sha256).hexdigest()
    def evaluate(self,attempt):
        with self._lock:
            a,b=self._attempts[attempt]; checks=self._checks(a,self._now()); out=[]
            for p in self._policy.required:
                if p not in self._keys: continue
                o=Outcome.PASS if checks.get(p) is True else Outcome.FAIL
                out.append(Report(p,b,o,self._mac(p,b,o)))
            return tuple(out)
    def _decision(self,attempt,reports):
        if attempt not in self._attempts: return Decision(False,('UNKNOWN_ATTEMPT',))
        if type(reports) not in (tuple,list) or len(reports)>64: return Decision(False,('INVALID_REPORT_SET',))
        a,b=self._attempts[attempt]; reasons=[]; p=self._policy
        try: now=self._now()
        except Exception: return Decision(False,('CLOCK_UNAVAILABLE',))
        checks=self._checks(a,now)
        reasons.extend(k.upper() for k,v in checks.items() if not v)
        if b.state!=self._state or b.epoch!=p.epoch or b.policy!=self._policy_hash() or b.contract!=self._contract_hash(): reasons.append('STALE_BINDING')
        if not b.issued<=now<b.deadline: reasons.append('EXPIRED_BINDING')
        if b.evidence!=digest('evidence-v1',checks): reasons.append('EVIDENCE_CHANGED')
        if attempt in self._status: reasons.append('ATTEMPT_CONSUMED')
        seen=set()
        for r in reports:
            if type(r) is not Report or type(r.predicate) is not str or type(r.outcome) is not Outcome or type(r.mac) is not str or type(r.binding) is not Binding:
                reasons.append('MALFORMED_REPORT'); continue
            if r.predicate in seen: reasons.append('DUPLICATE_REPORT')
            seen.add(r.predicate)
            if r.predicate not in p.required or r.predicate not in self._keys or r.binding!=b:
                reasons.append('INVALID_BINDING'); continue
            if not re.fullmatch(r'[0-9a-f]{64}',r.mac) or not hmac.compare_digest(r.mac,self._mac(r.predicate,b,r.outcome)): reasons.append('INVALID_MAC')
            if r.outcome is not Outcome.PASS: reasons.append('NONPASS:'+r.outcome.value)
        if not p.required or seen!=set(p.required): reasons.append('COVERAGE')
        return Decision(not reasons,tuple(sorted(set(reasons))))
    def decide(self,attempt,reports):
        with self._lock: return self._decision(attempt,reports)
    def commit(self,attempt,reports):
        with self._lock:
            d=self._decision(attempt,reports)
            if not d.eligible: return d,None
            a,b=self._attempts[attempt]; token=secrets.token_hex(16); c=Commitment(token,attempt,a,b)
            self._budget-=a.cost; self._state+=1; self._commits[token]=c; self._status[attempt]='COMMITTED'; self._audit.append(('COMMITTED',attempt))
            return d,c
    def dispatch_mock(self,token,raw):
        # The ONLY modeled effect route; this does not intercept OS or external tools.
        try: a=parse_action(raw)
        except Rejected: return False
        with self._lock:
            if type(token) is not str: return False
            c=self._commits.get(token)
            if not c or self._status[c.attempt]!='COMMITTED' or c.action!=a: return False
            try: now=self._now()
            except Exception: return False
            b=c.binding; checks=self._checks(a,now)
            if (self._state!=b.state+1 or b.epoch!=self._policy.epoch or b.policy!=self._policy_hash() or b.contract!=self._contract_hash() or not b.issued<=now<b.deadline or not all(checks[k] for k in checks if k!='budget')):
                self._status[c.attempt]='STOPPED'; self._audit.append(('STOPPED',c.attempt)); return False
            self._effects.append((c.attempt,a.effect,a.resource)); self._state+=1; self._status[c.attempt]='EXECUTED_UNVERIFIED'; self._audit.append(('EXECUTED_UNVERIFIED',c.attempt)); return True
    def snapshot(self):
        with self._lock: return {'budget':self._budget,'state':self._state,'effects':tuple(self._effects),'status':dict(self._status),'audit':tuple(self._audit)}
