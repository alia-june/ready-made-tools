"""Bounded inert R15 transition system. No IO, actual effects, or authority.
All durable transitions are idealized atomic events, not storage guarantees.
Ghost history is test instrumentation, not recoverable storage.
"""
from dataclasses import dataclass, replace

MAX_BUDGET = 32
MAX_SESSIONS = 3
MAX_OBSERVATIONS = 128
COMMANDS = ('RESERVE','COMMIT','PERSIST','ACK','LOSE_ACK','SUCCESSOR','PREPARE')
EVENTS = ('ARRIVE','REPLACE','REVOKE','CONFLICT','UNKNOWN','FLUSH','CRASH','RESTART') + COMMANDS

@dataclass(frozen=True)
class Record:
    kind: str
    session: int
    generation: int
    version: int
    charge: int = 0
    prefix: int = 0

@dataclass(frozen=True)
class State:
    initial: int
    session: int = 1
    version: int = 0
    generation: int = 1
    status: str = 'SUPPORTED'
    prefix: int = 7
    durable: tuple = ()
    pending: Record | None = None
    observations: tuple = ()  # ghost trace, never assumed recoverable
    watermark: int = 0
    held: bool = False
    loss: bool = False
    overflow: bool = False
    uncertain: bool = False
    crashed: bool = False
    restart_assessed: bool = False
    unacked: int = 0
    @property
    def budget(self): return self.initial - sum(r.charge for r in self.durable)
    @property
    def production_locked(self): return True
    @property
    def admitted(self): return False
    @property
    def actual_receipts(self): return 0
    @property
    def actual_effects(self): return 0

@dataclass(frozen=True)
class Event:
    kind: str
    version: int = -1
    session: int = -1


def initial(budget=32, observations=0):
    # Prepared R14 fixture: 11 units spent, seven simulated receipts.
    if type(budget) is not int or not 11 <= budget <= MAX_BUDGET: raise ValueError('budget')
    if type(observations) is not int or not 0 <= observations <= MAX_OBSERVATIONS: raise ValueError('observations')
    return State(budget, durable=(Record('PREPARE',1,1,0,11,7),),
                 observations=('BASE',)*observations, watermark=observations)


def event(s, kind):
    return Event(kind,s.version,s.session) if kind in COMMANDS else Event(kind)


def hold(s, **kwargs):
    return replace(s, held=True, prefix=0, **kwargs)


def recorded(s, kind, session=None):
    return any(r.kind==kind and r.session==(s.session if session is None else session) for r in s.durable)


def candidate(s, kind, charge=0):
    return replace(s, pending=Record(kind,s.session,s.generation,s.version+1,charge,s.prefix),version=s.version+1)


def step(s, e):
    """Pure transition; denied events return the identical state. Trusted test alphabet."""
    k=e.kind
    if k not in EVENTS: return s
    if k in COMMANDS and (type(e.version) is not int or type(e.session) is not int or (e.version,e.session)!=(s.version,s.session)): return s
    if k=='CRASH':
        if s.crashed:return s
        # Pending writes disappear; ghost observation history is NOT storage.
        return hold(s, pending=None, crashed=True, restart_assessed=False,
                    loss=s.loss or s.watermark<len(s.observations),
                    uncertain=s.uncertain or bool(s.unacked) or bool(s.pending and s.pending.kind=='COMMIT'), version=s.version+1)
    if k=='RESTART':
        if not s.crashed:return s
        # Assessment only; no resumed execution or fresh budget.
        return hold(s, crashed=False, restart_assessed=True, version=s.version+1)
    if s.crashed:
        # The test oracle sees attempted offline intake; real detection is unresolved.
        if k in ('ARRIVE','REPLACE','REVOKE','CONFLICT','UNKNOWN'):
            return hold(s,loss=True,uncertain=s.uncertain or k=='UNKNOWN',version=s.version+1)
        return s
    if k in ('ARRIVE','REPLACE','REVOKE','CONFLICT','UNKNOWN'):
        if len(s.observations)>=MAX_OBSERVATIONS:
            return hold(s, loss=True, overflow=True, uncertain=s.uncertain or k=='UNKNOWN',version=s.version+1)
        t=replace(s, observations=s.observations+(k,),version=s.version+1)
        if k=='UNKNOWN':return hold(t,uncertain=True)
        if k in ('REVOKE','CONFLICT'):
            return hold(t,status=k,generation=s.generation+1)
        if k=='REPLACE':
            t=replace(t,generation=s.generation+1,status='SUPPORTED')
            return hold(t) if s.prefix or s.pending else t
        if s.pending:return hold(t)  # pending version is now stale; no implicit retry
        if s.status=='SUPPORTED':return t  # same-status fixture evidence
        return replace(t,status='SUPPORTED',generation=s.generation+1)
    if k=='FLUSH':
        if s.watermark==len(s.observations):return s
        t=replace(s,watermark=len(s.observations),version=s.version+1)
        return hold(t) if s.pending else t
    if s.held:return s
    if k in ('ACK','LOSE_ACK'):
        if not s.unacked:return s
        if k=='LOSE_ACK':return hold(s,uncertain=True,version=s.version+1)
        return replace(s,unacked=0,version=s.version+1)
    if k=='PERSIST':
        p=s.pending
        if not p or p.session!=s.session or p.generation!=s.generation or p.version!=s.version or s.status!='SUPPORTED' or p.charge>s.budget:return s
        if p.kind!='PREPARE' and s.prefix!=7:return s
        if recorded(s,p.kind):return s
        t=replace(s,durable=s.durable+(p,),pending=None,version=s.version+1)
        if p.kind=='COMMIT':return replace(t,unacked=s.session)
        if p.kind=='SUCCESSOR':return replace(t,session=s.session+1,generation=s.generation+1,status='UNKNOWN',prefix=0)
        if p.kind=='PREPARE':return replace(t,prefix=7)
        return t
    if s.pending or s.unacked or s.status!='SUPPORTED':return s
    if k=='PREPARE':
        if s.prefix or s.budget<11 or recorded(s,'PREPARE'):return s
        return candidate(s,k,11)
    if s.prefix!=7:return s
    if k=='RESERVE':
        if s.budget<1 or recorded(s,'RESERVE'):return s
        return candidate(s,k,1)
    if k=='COMMIT':
        if not recorded(s,'RESERVE') or recorded(s,'COMMIT'):return s
        reservation=next(r for r in s.durable if r.kind=='RESERVE' and r.session==s.session)
        if reservation.generation!=s.generation:return s
        return candidate(s,k)
    if k=='SUCCESSOR':
        if s.budget<11 or s.session>=MAX_SESSIONS or recorded(s,'SUCCESSOR'):return s
        # An unused durable reservation must not silently migrate to a successor.
        if recorded(s,'RESERVE') and not recorded(s,'COMMIT'):return s
        return candidate(s,k)
    return s


def invariant(s):
    assert 0<=s.budget<=s.initial<=MAX_BUDGET
    assert 1<=s.session<=MAX_SESSIONS
    assert s.session==1+sum(r.kind=='SUCCESSOR' for r in s.durable)
    assert len({(r.session,r.kind) for r in s.durable})==len(s.durable)
    assert s.durable[0]==Record('PREPARE',1,1,0,11,7)
    assert all(r.charge=={'PREPARE':11,'RESERVE':1,'COMMIT':0,'SUCCESSOR':0}[r.kind] for r in s.durable)
    assert all(r.prefix==7 for r in s.durable if r.kind!='PREPARE')
    assert all(r.session<=s.session and r.generation<=s.generation for r in s.durable)
    for i,r in enumerate(s.durable):
        if r.kind=='COMMIT':assert any(p.kind=='RESERVE' and p.session==r.session and p.generation==r.generation for p in s.durable[:i])
        if r.kind!='PREPARE':assert any(p.kind=='PREPARE' and p.session==r.session for p in s.durable[:i])
        if r.session>1:assert any(p.kind=='SUCCESSOR' and p.session==r.session-1 for p in s.durable[:i])
    assert 0<=s.watermark<=len(s.observations)<=MAX_OBSERVATIONS
    assert not (s.loss or s.overflow or s.uncertain or s.crashed or s.restart_assessed) or s.held
    assert not s.held or s.prefix==0
    assert s.prefix in (0,7)
    assert not s.prefix or (s.status=='SUPPORTED' and recorded(s,'PREPARE'))
    assert not s.unacked or (s.unacked==s.session and recorded(s,'COMMIT'))
    assert s.production_locked and not s.admitted and s.actual_receipts==s.actual_effects==0


def transition_invariant(s,e,t):
    invariant(t)
    assert t.durable[:len(s.durable)]==s.durable
    assert t.observations[:len(s.observations)]==s.observations
    assert t.budget<=s.budget and t.version>=s.version and t.session>=s.session
    assert t.watermark>=s.watermark
    for a in ('held','loss','overflow','uncertain'):
        assert not getattr(s,a) or getattr(t,a)
    if s.held:assert t.durable==s.durable and t.session==s.session
    if t.durable!=s.durable:
        assert e.kind=='PERSIST' and not s.held and not s.crashed and s.pending
        assert t.durable==s.durable+(s.pending,)
        assert s.pending.generation==s.generation and s.pending.version==s.version and s.pending.session==s.session
        assert s.status=='SUPPORTED' and (s.pending.kind=='PREPARE' or s.prefix==7)
        assert t.budget==s.budget-s.pending.charge
    if e.kind in COMMANDS and (type(e.version) is not int or type(e.session) is not int or (e.version,e.session)!=(s.version,s.session)):assert t==s
    if e.kind=='CRASH' and not s.crashed:assert t.held and t.pending is None and t.durable==s.durable and (s.watermark==len(s.observations) or t.loss)
    if e.kind=='RESTART' and s.crashed:assert t.held and t.restart_assessed and t.durable==s.durable and t.budget==s.budget
    if e.kind=='UNKNOWN':assert t.uncertain and t.held
    if s.crashed and e.kind in ('ARRIVE','REPLACE','REVOKE','CONFLICT','UNKNOWN'):assert t.loss and t.held
    if t.session>s.session:assert t.prefix==0 and t.status=='UNKNOWN' and not t.unacked
    if t.pending and not t.held:assert t.pending.version==t.version and t.pending.generation==t.generation
