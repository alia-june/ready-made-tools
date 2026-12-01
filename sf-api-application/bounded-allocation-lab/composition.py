"""Bounded, inert composition of R24 diagnostic predicates, not SF invocation."""
from dataclasses import dataclass
from enum import Enum
import re
import mechanisms as m

class Kind(Enum):
    PAYLOAD='payload'; REJECTION='rejection'; CESSATION='cessation'
    SUBSTITUTE='substitute'; COMPETENCY='competency'; OVERLAY='overlay'
    COMPLETENESS='completeness'; CREDENTIALS='credentials'
    HALT_UNRESOLVED='halt_unresolved'; CATCH_UNRESOLVED='catch_unresolved'
    RECOVERY_UNRESOLVED='recovery_unresolved'; EFFECT_UNKNOWN='effect_unknown'

@dataclass(frozen=True, slots=True)
class Observation:
    context: str
    source: str
    sequence: int
    kind: Kind
    args: tuple

@dataclass(frozen=True, slots=True)
class Result:
    status: str
    remaining: int
    accepted: int
    duplicates: int
    reasons: tuple
    contradictions: tuple
    diagnostics: tuple
    authority: bool=False
    effects: bool=False
    durable_receipt: bool=False
    actual_containment: bool=False
    actual_completeness: bool=False
    restart_permission: bool=False

CAP=32
INGRESS_CAP=64
TOKEN=re.compile(r'[A-Za-z0-9_-]{1,32}',re.ASCII)
MARKERS=frozenset((Kind.HALT_UNRESOLVED,Kind.CATCH_UNRESOLVED,Kind.RECOVERY_UNRESOLVED,Kind.EFFECT_UNKNOWN))
SCHEMAS={Kind.PAYLOAD:(m.Fact,)*3,Kind.REJECTION:(m.Action,),Kind.CESSATION:(tuple,m.Fact),Kind.SUBSTITUTE:(m.Fact,)*2,Kind.COMPETENCY:(m.Evidence,),Kind.OVERLAY:(m.Fact,m.Destination),Kind.COMPLETENESS:(m.Fact,)*2,Kind.CREDENTIALS:(m.Fact,)*3}
GOOD={Kind.PAYLOAD:'FIXTURE_ELIGIBLE_ONLY',Kind.REJECTION:'REJECT_NONDESTRUCTIVE',Kind.CESSATION:'FIXTURE_CESSATION_CONSISTENT_ONLY',Kind.SUBSTITUTE:'FIXTURE_COMPATIBLE_ONLY',Kind.COMPETENCY:'FIXTURE_VERIFIED_ONLY',Kind.OVERLAY:'FIXTURE_OVERLAY_ONLY',Kind.COMPLETENESS:'FIXTURE_COMPLETENESS_CONSISTENT_ONLY',Kind.CREDENTIALS:'FIXTURE_SCOPE_CONSISTENT_ONLY'}
# Only explicitly shared synthetic propositions are joined. All others are local.
FACT_KEYS={Kind.PAYLOAD:('payload.admissible','payload.restricted','payload.metadata'),Kind.CESSATION:(None,'cessation.inventory'),Kind.SUBSTITUTE:('substitute.compatible','shared.scope_consistent'),Kind.OVERLAY:('overlay.available',None),Kind.COMPLETENESS:('completeness.digest','completeness.source'),Kind.CREDENTIALS:('credentials.restricted','credentials.grant','shared.scope_consistent')}

def token(x): return type(x) is str and TOKEN.fullmatch(x) is not None

def valid(o):
    if type(o) is not Observation or not token(o.context) or not token(o.source) or type(o.sequence) is not int or not 0<=o.sequence<=65535 or type(o.kind) is not Kind or type(o.args) is not tuple: return False
    if o.kind in MARKERS: return o.args==()
    schema=SCHEMAS[o.kind]
    if len(o.args)!=len(schema) or any(type(a) is not t for a,t in zip(o.args,schema)): return False
    return o.kind is not Kind.CESSATION or (len(o.args[0])<=8 and all(type(x) is m.Fact for x in o.args[0]))

def compose(context,budget,events):
    if not token(context) or type(budget) is not int or not 0<=budget<=CAP or type(events) is not tuple or len(events)>INGRESS_CAP:
        return Result('MALFORMED',0,0,0,('INVALID_ROUTE',),(),())
    remaining=budget; seen={}; duplicates=0; reasons=set(); facts={}; diagnostics=[]
    if not events: reasons.add('NO_EVIDENCE')
    for o in events:
        if not valid(o): reasons.add('MALFORMED_OBSERVATION'); continue
        if o.context!=context: reasons.add('CONTEXT_MISMATCH'); continue
        identity=(o.source,o.sequence)
        if identity in seen:
            if seen[identity]==o: duplicates+=1
            else: reasons.add('PROVENANCE_CONFLICT')
            continue
        if remaining==0: reasons.add('BUDGET_EXHAUSTED'); continue
        remaining-=1
        seen[identity]=o
        if o.kind in MARKERS:
            reasons.add(o.kind.value.upper()); continue
        d=getattr(m,o.kind.value)(*o.args)
        # Validate the inherited diagnostic even though it is a local fixture.
        if type(d) is not m.Diagnostic or type(d.status) is not str or type(d.metadata) is not tuple or d.metadata not in ((),('REJECTION_CLASS',)) or any(getattr(d,k) is not False for k in ('authority','effects','durable_receipt','actual_containment','actual_completeness')):
            reasons.add('INVALID_DIAGNOSTIC'); continue
        diagnostics.append((o.source,o.sequence,o.kind.value,d.status))
        if d.status!=GOOD[o.kind]: reasons.add('UNFAVORABLE_DIAGNOSTIC')
        for a in o.args:
            if (type(a) is tuple and any(x is m.U for x in a)) or (type(a) in (m.Fact,m.Action,m.Evidence,m.Destination) and a.value=='UNKNOWN'):
                reasons.add('UNKNOWN_EVIDENCE')
        for k,a in zip(FACT_KEYS.get(o.kind,()),o.args):
            if k is not None and a in (m.Y,m.N): facts.setdefault(k,set()).add(a)
    contradictions=tuple(sorted(k for k,v in facts.items() if len(v)>1))
    if contradictions: reasons.add('CONTRADICTORY_EVIDENCE')
    return Result('HELD' if reasons else 'FIXTURE_CONSISTENT_ONLY',remaining,len(seen),duplicates,tuple(sorted(reasons)),contradictions,tuple(diagnostics))
