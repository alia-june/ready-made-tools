"""Inert R16 dependency and media fault refinement. No real storage or effects."""
from dataclasses import dataclass, replace
import r15_temporal as r
DEPS=(('construction','authority','context','policy'),('budget','progress'),('handoff','resources'),('operator_evidence',),('risk','assurance','stability'),('intent',),('release','instrumentation'))
KEYS=tuple(sorted(k for group in DEPS for k in group))
INDEX={k:i for i,k in enumerate(KEYS)}
@dataclass(frozen=True)
class Snapshot:
    session:int
    generations:tuple
@dataclass(frozen=True)
class State:
    core:r.State
    evidence:tuple
    history:tuple
    media:tuple
    durable_ack:tuple=()
    volatile_ack:tuple=()
    media_fault:str='NONE'
    assessment:str='NOT_ASSESSED'
    witness:bool=False
    @property
    def snapshot(self):
        return next((x for x in reversed(self.history) if x.session==self.core.session),None)
    @property
    def evidence_prefix(self):
        if not self.snapshot:return 0
        for i,group in enumerate(DEPS):
            if any(self.evidence[INDEX[k]]!=('SUPPORTED',self.snapshot.generations[INDEX[k]]) for k in group):return i
        return 7
    @property
    def usable_prefix(self):
        return 0 if self.core.held else min(self.core.prefix,self.evidence_prefix)
    @property
    def assessed_budget(self):
        # Diagnostic bound only; untrusted media alone cannot establish available budget.
        if self.assessment!='MATCHED_REFERENCE' or self.core.loss:return None
        return self.core.budget

def initial(budget=32):
    c=r.initial(budget)
    return State(c,(('SUPPORTED',1),)*len(KEYS),(Snapshot(1,(1,)*len(KEYS)),),c.durable)

def step(s,kind,key=None):
    c=s.core
    if kind in ('SUPPORT','REPLACE','REVOKE','CONFLICT','DUPLICATE'):
        if key not in INDEX:raise ValueError('fixture key')
        old=s.evidence[INDEX[key]]
        if kind=='DUPLICATE':return s  # exact duplicate fixture, no observation consumed
        if c.crashed or len(c.observations)>=r.MAX_OBSERVATIONS:
            t=r.step(c,r.event(c,'CONFLICT' if kind=='CONFLICT' else 'REVOKE'))
            return replace(s,core=t,assessment='NOT_ASSESSED',witness=False)
        status={'SUPPORT':'SUPPORTED','REPLACE':'SUPPORTED','REVOKE':'REFUTED','CONFLICT':'CONFLICT'}[kind]
        if kind=='SUPPORT' and old[0]=='SUPPORTED':return s
        ev=list(s.evidence);ev[INDEX[key]]=(status,old[1]+1);ev=tuple(ev)
        aggregate='REVOKE' if kind=='REVOKE' else 'CONFLICT' if kind=='CONFLICT' else 'REPLACE' if old[0]=='SUPPORTED' else 'ARRIVE'
        t=r.step(c,r.event(c,aggregate))
        return replace(s,core=t,evidence=ev,assessment='NOT_ASSESSED',witness=False)
    if kind=='ACK_FLUSH':
        if c.held or c.crashed:return s
        return replace(s,durable_ack=tuple(sorted(set(s.durable_ack+s.volatile_ack))),volatile_ack=())
    if kind in ('TORN','ROLLBACK','ACK_LOSS','CRASH'):
        if c.crashed:return s
        if kind=='TORN' and not c.pending:return s
        if kind=='ROLLBACK' and len(s.media)<=1:return s
        if kind=='ACK_LOSS' and not (s.volatile_ack or s.durable_ack):return s
        t=r.step(c,r.event(c,'CRASH'))
        media=s.media[:-1] if kind=='ROLLBACK' else s.media
        ack=() if kind=='ACK_LOSS' else s.durable_ack
        missing=bool(s.volatile_ack) or any(x not in ack for x in s.durable_ack)
        if missing or kind!='CRASH':t=replace(t,uncertain=True)
        if kind in ('TORN','ROLLBACK'):t=replace(t,loss=True)
        return replace(s,core=t,media=media,durable_ack=ack,volatile_ack=(),media_fault='TORN' if kind=='TORN' else 'NONE',assessment='NOT_ASSESSED',witness=False)
    if kind in ('ASSESS','ASSESS_WITNESS'):
        if not c.crashed:return s
        t=r.step(c,r.event(c,'RESTART'))
        # Witness is an oracle fixture, never an authenticated implementation.
        witness=kind=='ASSESS_WITNESS'
        expected_ack=tuple(sorted(x.session for x in c.durable if x.kind=='COMMIT' and x.session!=c.unacked))
        assessment=('MALFORMED' if s.media_fault=='TORN' else 'UNVERIFIED' if not witness else 'MISMATCH' if s.media!=c.durable or s.durable_ack!=expected_ack or c.loss else 'MATCHED_REFERENCE')
        return replace(s,core=t,assessment=assessment,witness=witness)
    if kind not in ('RESERVE','COMMIT','PERSIST','ACK','LOSE_ACK','SUCCESSOR','PREPARE','FLUSH','UNKNOWN'):return s
    if kind in ('RESERVE','COMMIT','SUCCESSOR') and s.usable_prefix!=7:return s
    if kind=='PREPARE' and not all(v=='SUPPORTED' for v,_ in s.evidence):return s
    if kind=='PERSIST' and c.pending:
        if c.pending.kind=='PREPARE':
            if not all(v=='SUPPORTED' for v,_ in s.evidence):return s
        elif s.usable_prefix!=7:return s
    # Do not advance lineage while acknowledgment durability remains unresolved.
    if kind in ('SUCCESSOR','PERSIST') and c.pending and c.pending.kind=='SUCCESSOR' and s.volatile_ack:return s
    if kind=='SUCCESSOR' and s.volatile_ack:return s
    t=r.step(c,r.event(c,kind));u=replace(s,core=t)
    if kind=='UNKNOWN' and t!=c:u=replace(u,assessment='NOT_ASSESSED',witness=False)
    if kind=='ACK' and t!=c and not t.unacked:u=replace(u,volatile_ack=s.volatile_ack+(c.session,))
    if t.durable!=c.durable:
        u=replace(u,media=t.durable)
        if t.durable[-1].kind=='PREPARE':u=replace(u,history=s.history+(Snapshot(t.session,tuple(n for _,n in s.evidence)),))
    if t.session!=c.session:u=replace(u,evidence=tuple(('UNKNOWN',n+1) for _,n in s.evidence))
    return u

def invariant(s):
    r.invariant(s.core)
    assert len(s.evidence)==len(KEYS)
    assert 0<=s.usable_prefix<=s.evidence_prefix<=7
    assert not s.core.held or s.usable_prefix==0
    assert not s.core.prefix or s.evidence_prefix==7
    assert len({x.session for x in s.history})==len(s.history)
    assert tuple(x.session for x in s.history)==tuple(x.session for x in s.core.durable if x.kind=='PREPARE')
    assert s.media==s.core.durable[:len(s.media)]
    assert not set(s.volatile_ack)&set(s.durable_ack)
    assert set(s.volatile_ack+s.durable_ack)<=set(x.session for x in s.core.durable if x.kind=='COMMIT')
    if not s.core.held:assert s.media==s.core.durable and s.media_fault=='NONE'
    if s.assessed_budget is not None:assert s.witness and s.core.held and s.media==s.core.durable
    if s.assessment!='NOT_ASSESSED':assert s.core.held

def transition(s,kind,t):
    invariant(t)
    assert t.history[:len(s.history)]==s.history
    assert t.core.durable[:len(s.core.durable)]==s.core.durable
    assert t.core.budget<=s.core.budget
    assert not s.core.held or t.core.held
    if s.core.held:assert t.core.durable==s.core.durable and t.core.session==s.core.session
    if t.core.durable!=s.core.durable:
        assert kind=='PERSIST' and not s.core.held
        if t.core.durable[-1].kind!='PREPARE':assert s.usable_prefix==7
    if t.core.session!=s.core.session:assert t.usable_prefix==0 and not t.volatile_ack
    if t.assessment!='NOT_ASSESSED':assert t.usable_prefix==0
