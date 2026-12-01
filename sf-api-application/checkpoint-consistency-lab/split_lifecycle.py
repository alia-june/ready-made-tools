"""R20 synthetic split writes. No actual storage, effects or restart."""
from dataclasses import dataclass, replace
from functools import lru_cache
import checkpoint as p

EVENTS=('WRITE_INTENT','WRITE_HEAD','ALLOCATE',*p.NAMES,'SEAL','ADVANCE','ACK','PRESERVE_OLD','PROMOTE','DROP_OLD','CLEAR_STAGING','CLEAR_INTENT','PUBLISH_FINAL')
LATCHES=('CRASH','CHANGE','UNKNOWN')
ERRORS=(ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError,IndexError)
@dataclass(frozen=True)
class State:
    current:p.Slot
    ref:p.Reference
    ack:p.Reference
    head:p.Reference
    finalized:p.Reference
    intent:p.Reference|None=None
    staging:p.Slot|None=None
    previous:p.Slot|None=None
    crashed:bool=False
    loss:bool=False
    uncertain:bool=False

@lru_cache(maxsize=128)
def inspected(slot):return p.inspect(slot)

def initial(c):
    slot=p.complete(c); r,_=inspected(slot)
    if c.loss or c.uncertain:raise ValueError('uncertain initial capture')
    return State(slot,r,r,r,r)

def phase(s):
    """Classify the observable durable fields; never infer witness freshness."""
    if type(s) is not State or any(type(x) is not bool for x in (s.crashed,s.loss,s.uncertain)):return 'MALFORMED'
    refs=(s.ref,s.ack,s.head,s.finalized)
    if not all(p.valid_reference(x) for x in refs) or (s.intent is not None and not p.valid_reference(s.intent)):return 'MALFORMED'
    if not p.valid_slot_shape(s.current) or any(x is not None and not p.valid_slot_shape(x) for x in (s.staging,s.previous)):return 'MALFORMED'
    if s.loss or s.uncertain or any(x is not None and (x.loss or x.uncertain) for x in (s.current,s.staging,s.previous)):return 'UNCERTAIN'
    try:
        cur,_=inspected(s.current); old=s.finalized
        if any((x.context,x.epoch)!=(old.context,old.epoch) for x in (*refs,cur) if x is not None):return 'MALFORMED'
        if s.intent is None and s.staging is None and s.previous is None:
            if cur==s.ref==s.ack==s.head==old:return 'FINALIZED'
            if cur==s.ref==s.ack==s.head and cur.sequence==old.sequence+1:return 'FINAL_MARKER_PENDING'
            return 'MALFORMED'
        target=s.intent
        if target is None or (target.context,target.epoch,target.sequence)!=(old.context,old.epoch,old.sequence+1):return 'MALFORMED'
        if cur not in (old,target) or s.head not in (old,target) or s.ref not in (old,target) or s.ack not in (old,target):return 'MALFORMED'
        if not old.sequence<=s.ack.sequence<=s.ref.sequence<=s.head.sequence:return 'MALFORMED'
        if s.previous is not None and inspected(s.previous)[0]!=old:return 'MALFORMED'
        t=s.staging
        if t is not None:
            if (t.context,t.epoch,t.sequence)!=(target.context,target.epoch,target.sequence):return 'MALFORMED'
            if t.marker is not None and inspected(t)[0]!=target:return 'MALFORMED'
        if cur==target:
            if not s.head==s.ref==s.ack==target:return 'MALFORMED'
            if t is None:return 'INTENT_CLEAR_PENDING' if s.previous is None else 'MALFORMED'
            if t!=s.current:return 'MALFORMED'
            return 'DROP_OLD_PENDING' if s.previous is not None else 'STAGING_CLEAR_PENDING'
        if s.head==old:
            return 'HEAD_PENDING' if t is None and s.previous is None else 'MALFORMED'
        if t is None:return 'ALLOCATION_PENDING' if s.ref==s.ack==old and s.previous is None else 'MALFORMED'
        if t.marker is None:return 'COMPONENTS_PENDING' if s.ref==s.ack==old and s.previous is None else 'MALFORMED'
        if s.ref==old:return 'REFERENCE_PENDING' if s.previous is None else 'MALFORMED'
        if s.ack==old:return 'ACK_PENDING' if s.previous is None else 'MALFORMED'
        return 'PROMOTION_PENDING' if s.previous is not None else 'PRESERVATION_PENDING'
    except ERRORS:return 'MALFORMED'

def assess(s,expected_ref,expected_latest,expected_final,*,fixture_trusted=False):
    q=phase(s)
    if q in ('MALFORMED','UNCERTAIN'):return p.Assessment(q)
    if not s.crashed:return p.Assessment('NOT_CRASHED')
    if fixture_trusted is not True or not all(p.valid_reference(x) for x in (expected_ref,expected_latest,expected_final)):return p.Assessment('UNVERIFIED')
    latest=s.intent if s.intent is not None else s.head
    if (s.ref,latest,s.finalized)!=(expected_ref,expected_latest,expected_final):return p.Assessment('WITNESS_MISMATCH')
    if q=='FINALIZED':return p.Assessment('MATCHED_FINALIZED_FIXTURE',inspected(s.current)[1])
    return p.Assessment(q)

def step(s,event,catalog):
    if type(s) is not State or type(event) is not str:return s
    if any(type(x) is not bool for x in (s.crashed,s.loss,s.uncertain)):return s
    if event in LATCHES:return replace(s,**{dict(CRASH='crashed',CHANGE='loss',UNKNOWN='uncertain')[event]:True})
    if s.crashed or s.loss or s.uncertain or type(catalog) is not dict:return s
    q=phase(s)
    if q in ('MALFORMED','UNCERTAIN'):return s
    try:
        # Validate catalog bindings before any change, including the retained old reference.
        old=catalog.get(s.finalized.sequence)
        if type(old) is not p.Capture or p.reference(old)!=s.finalized or p.complete(old).loss or p.complete(old).uncertain:return s
        if inspected(p.complete(old))[0]!=s.finalized:return s
        c=catalog.get(s.finalized.sequence+1)
        if type(c) is not p.Capture or c.loss or c.uncertain:return s
        target=inspected(p.complete(c))[0]
        if (target.context,target.epoch,target.sequence)!=(s.finalized.context,s.finalized.epoch,s.finalized.sequence+1):return s
        if s.intent is not None and s.intent!=target:return s
        if q=='FINAL_MARKER_PENDING' and s.head!=target:return s
        if s.staging is not None and any(x is not None and x!=y for x,y in zip(s.staging.parts,c.parts)):return s
        if q=='FINALIZED' and event=='WRITE_INTENT':return replace(s,intent=target)
        if q=='HEAD_PENDING' and event=='WRITE_HEAD':return replace(s,head=target)
        if q=='ALLOCATION_PENDING' and event=='ALLOCATE':return replace(s,staging=p.Slot(c.context,c.epoch,c.sequence))
        if q=='COMPONENTS_PENDING':
            t=s.staging
            if event in p.NAMES:
                i=p.NAMES.index(event);parts=list(t.parts);parts[i]=c.parts[i]
                return replace(s,staging=replace(t,parts=tuple(parts)))
            if event=='SEAL' and t.parts==c.parts:return replace(s,staging=replace(t,marker=target.seal))
        if q=='REFERENCE_PENDING' and event=='ADVANCE':return replace(s,ref=target)
        if q=='ACK_PENDING' and event=='ACK':return replace(s,ack=target)
        if q=='PRESERVATION_PENDING' and event=='PRESERVE_OLD':return replace(s,previous=s.current)
        if q=='PROMOTION_PENDING' and event=='PROMOTE':return replace(s,current=s.staging)
        if q=='DROP_OLD_PENDING' and event=='DROP_OLD':return replace(s,previous=None)
        if q=='STAGING_CLEAR_PENDING' and event=='CLEAR_STAGING':return replace(s,staging=None)
        if q=='INTENT_CLEAR_PENDING' and event=='CLEAR_INTENT':return replace(s,intent=None)
        if q=='FINAL_MARKER_PENDING' and event=='PUBLISH_FINAL':return replace(s,finalized=target)
    except ERRORS:return s
    return s
