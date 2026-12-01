"""Inert shared allocation ledger. Single trusted sequential instance, not enforcement."""
from dataclasses import dataclass
import composition as c

CLAIM_CAP=4
COMMAND_CAP=64

@dataclass(frozen=True, slots=True)
class Command:
    subject: str
    context: str
    revision: int
    kind: str
    actor: str
    payload: object

@dataclass(frozen=True, slots=True)
class View:
    subject: str
    context: str
    revision: int
    initial: int
    unallocated: int
    claims: tuple
    retired: tuple
    observations: tuple
    reasons: tuple
    contradictions: tuple
    overflow: bool
    authority: bool=False
    effects: bool=False
    restart_permission: bool=False

class Ledger:
    def __init__(self,subject,context,budget):
        if not c.token(subject) or not c.token(context) or type(budget) is not int or not 0<=budget<=c.CAP:
            raise ValueError('INVALID_LEDGER')
        self.subject=subject; self.context=context; self.initial=budget
        self.free=budget; self.rev=0; self.claims={}; self.retired=set(); self.seen={}; self.reasons=set(); self.overflow=False

    def view(self):
        diag=c.compose(self.context,self.initial,tuple(self.seen.values()))
        return View(self.subject,self.context,self.rev,self.initial,self.free,tuple(sorted(self.claims.items())),tuple(sorted(self.retired)),tuple(self.seen.values()),tuple(sorted(self.reasons|set(diag.reasons))),diag.contradictions,self.overflow)

    def apply(self,cmd):
        if type(cmd) is not Command or not all(c.token(x) for x in (cmd.subject,cmd.context,cmd.actor)) or type(cmd.revision) is not int or type(cmd.kind) is not str or cmd.kind not in ('allocate','observe','merge'):
            return 'INVALID_COMMAND'
        if (cmd.subject,cmd.context,cmd.revision)!=(self.subject,self.context,self.rev): return 'STALE_OR_FOREIGN'
        if self.overflow: return 'CAPACITY_HELD'
        # Preserve only trusted-envelope, well-formed marker classifications, not rejected payloads.
        if cmd.kind=='observe' and cmd.actor in self.claims and c.valid(cmd.payload) and cmd.payload.context==self.context and cmd.payload.kind in c.MARKERS:
            self.reasons.add(cmd.payload.kind.value.upper())
        if self.rev==COMMAND_CAP:
            self.overflow=True; self.rev+=1; self.reasons.add('COMMAND_CAPACITY'); return 'CAPACITY_HELD'
        self.rev+=1
        a,p=cmd.actor,cmd.payload
        if cmd.kind=='allocate':
            if a in self.claims or a in self.retired or len(self.claims)+len(self.retired)>=CLAIM_CAP or type(p) is not int or not 0<=p<=self.free:
                self.reasons.add('ALLOCATION_REJECTED'); return 'REJECTED'
            self.free-=p; self.claims[a]=p; return 'ALLOCATED_DIAGNOSTIC_ONLY'
        if a not in self.claims:
            self.reasons.add('UNKNOWN_OR_RETIRED_CLAIM'); return 'REJECTED'
        if cmd.kind=='merge':
            if not c.token(p) or p==a or p not in self.claims:
                self.reasons.add('MERGE_REJECTED'); return 'REJECTED'
            self.claims[a]+=self.claims.pop(p); self.retired.add(p); return 'MERGED_DIAGNOSTIC_ONLY'
        if not c.valid(p): self.reasons.add('MALFORMED_OBSERVATION'); return 'REJECTED'
        if p.context!=self.context: self.reasons.add('CONTEXT_MISMATCH'); return 'REJECTED'
        key=(p.source,p.sequence)
        if key in self.seen:
            if self.seen[key]==p: return 'DUPLICATE'
            self.reasons.add('PROVENANCE_CONFLICT'); return 'REJECTED'
        if self.claims[a]==0: self.reasons.add('BUDGET_EXHAUSTED'); return 'REJECTED'
        self.claims[a]-=1; self.seen[key]=p; return 'RECORDED_DIAGNOSTIC_ONLY'

@dataclass(frozen=True, slots=True)
class Comparison:
    status: str
    held: bool=True
    authority: bool=False
    spendable_budget: None=None

def compare(a,b):
    """Compare locally produced views; no import, winner selection or freshness proof."""
    if type(a) is not View or type(b) is not View: return Comparison('INVALID_VIEW')
    if (a.subject,a.context,a.initial)!=(b.subject,b.context,b.initial): return Comparison('DIFFERENT_BINDING')
    if a==b: return Comparison('IDENTICAL_NOT_AUTHENTICATED')
    if a.revision==b.revision: return Comparison('SAME_REVISION_DIVERGENCE')
    return Comparison('ORDER_UNPROVEN')
