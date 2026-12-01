"""R18 pure checkpoint protocol. Atomic component writes are assumptions, not IO."""
from dataclasses import dataclass, replace, asdict
import journal as j
import refinement as f
NAMES=('journal','dependencies','observations','acknowledgments')
MAX_COMPONENT_BYTES=32768
TRACE_TOKENS=frozenset(('BASE','ARRIVE','REPLACE','REVOKE','CONFLICT','UNKNOWN'))
@dataclass(frozen=True)
class Capture:
    context:str
    epoch:int
    sequence:int
    parts:tuple[bytes,...]
    loss:bool=False
    uncertain:bool=False

def capture(s,sequence,context='fixture-A',epoch=7):
    f.invariant(s)
    if s.core.held or s.core.pending or s.core.crashed or s.volatile_ack or s.core.unacked or s.core.watermark!=len(s.core.observations):
        raise ValueError('not a quiescent fixture')
    return Capture(context,epoch,sequence,(
        j.make(context,epoch,s.core.initial,s.media,s.durable_ack),
        j.encode(dict(keys=f.KEYS,evidence=s.evidence,history=[asdict(x) for x in s.history],session=s.core.session)),
        j.encode(dict(watermark=s.core.watermark,trace=s.core.observations,version=s.core.version)),
        j.encode(list(s.durable_ack))),s.core.loss,s.core.uncertain)

def seal(c):
    return j.digest(dict(context=c.context,epoch=c.epoch,sequence=c.sequence,parts=[j.hashlib.sha256(p).hexdigest() for p in c.parts],loss=c.loss,uncertain=c.uncertain))
@dataclass(frozen=True)
class Reference:
    context:str
    epoch:int
    sequence:int
    seal:str

def reference(c):return Reference(c.context,c.epoch,c.sequence,seal(c))
@dataclass(frozen=True)
class Slot:
    context:str
    epoch:int
    sequence:int
    parts:tuple=(None,)*4
    marker:str|None=None
    loss:bool=False
    uncertain:bool=False

def valid_reference(r):
    return (type(r) is Reference and type(r.context) is str and 1<=len(r.context)<=128 and j.integer(r.epoch,0,2**31-1) and j.integer(r.sequence,0,2**31-1) and j.hex64(r.seal))

def valid_slot_shape(s):
    return (type(s) is Slot and type(s.context) is str and 1<=len(s.context)<=128 and j.integer(s.epoch,0,2**31-1) and j.integer(s.sequence,0,2**31-1) and type(s.loss) is bool and type(s.uncertain) is bool and type(s.parts) is tuple and len(s.parts)==4 and all(x is None or (type(x) is bytes and len(x)<=MAX_COMPONENT_BYTES) for x in s.parts) and (s.marker is None or j.hex64(s.marker)))

def complete(c):return Slot(c.context,c.epoch,c.sequence,c.parts,seal(c),c.loss,c.uncertain)
def inspect(slot):
    if not valid_slot_shape(slot) or any(p is None for p in slot.parts) or slot.marker is None:raise ValueError('incomplete or malformed slot')
    c=Capture(slot.context,slot.epoch,slot.sequence,slot.parts,slot.loss,slot.uncertain)
    if not j.integer(c.sequence,0,2**31-1) or seal(c)!=slot.marker:raise ValueError('seal')
    a,b=j.inspect(c.parts[0]); import json
    dep,obs,ack=(json.loads(p) for p in c.parts[1:])
    if any(j.encode(x)!=p for x,p in zip((dep,obs,ack),c.parts[1:])):raise ValueError('canonical')
    if (a.context,a.epoch)!=(c.context,c.epoch) or ack!=json.loads(c.parts[0])['acks']:raise ValueError('binding')
    if set(dep)!= {'keys','evidence','history','session'} or dep['keys']!=list(f.KEYS) or len(dep['evidence'])!=len(f.KEYS):raise ValueError('dependencies')
    if any(type(x) is not list or len(x)!=2 or type(x[0]) is not str or x[0] not in ('SUPPORTED','UNKNOWN','REFUTED','CONFLICT') or not j.integer(x[1],1,2**31-1) for x in dep['evidence']):raise ValueError('evidence fields')
    if not isinstance(dep['history'],list) or any(type(x) is not dict or set(x)!={'session','generations'} or not j.integer(x['session'],1,3) or type(x['generations']) is not list or len(x['generations'])!=len(f.KEYS) or any(not j.integer(g,1,2**31-1) for g in x['generations']) for x in dep['history']):raise ValueError('history fields')
    if not j.integer(dep['session'],1,3):raise ValueError('session')
    if set(obs)!= {'watermark','trace','version'} or not j.integer(obs['watermark'],0,128) or not isinstance(obs['trace'],list) or obs['watermark']!=len(obs['trace']) or not j.integer(obs['version'],0,2**31-1):raise ValueError('observations')
    rows=json.loads(c.parts[0])['rows']; prepared=[x['record']['session'] for x in rows if x['record']['kind']=='PREPARE']; session=rows[-1]['record']['session']+(rows[-1]['record']['kind']=='SUCCESSOR')
    if dep['session']!=session or [x['session'] for x in dep['history']]!=prepared or obs['version']<rows[-1]['record']['version']:raise ValueError('cross-component')
    if any(type(x) is not str or x not in TRACE_TOKENS for x in obs['trace']):raise ValueError('trace domain')
    # A captured fixture is quiescent: no outstanding commitment acknowledgments.
    commits=sorted(x['record']['session'] for x in rows if x['record']['kind']=='COMMIT')
    if ack!=commits:raise ValueError('missing durable commitment acknowledgment')
    if any(x[0] not in ('SUPPORTED','UNKNOWN') for x in dep['evidence']):raise ValueError('non-quiescent evidence')
    generations=[x[1] for x in dep['evidence']]
    if any(any(g>n for g,n in zip(h['generations'],generations)) for h in dep['history']):raise ValueError('future snapshot')
    if dep['history'] and dep['history'][-1]['session']==session:
        if dep['history'][-1]['generations']!=generations or any(x[0]!='SUPPORTED' for x in dep['evidence']):raise ValueError('current snapshot mismatch')
    return reference(c),b
@dataclass(frozen=True)
class State:
    old:Slot
    target:Capture
    staging:Slot|None
    ref:Reference
    crashed:bool=False
    changed:bool=False
    loss:bool=False
    uncertain:bool=False

def initial(old,target):
    if (old.context,old.epoch,old.sequence+1)!=(target.context,target.epoch,target.sequence):raise ValueError('lineage')
    return State(complete(old),target,None,reference(old))

def step(s,event):
    if event=='CRASH':return replace(s,crashed=True)
    if event=='CHANGE':return replace(s,changed=True,loss=True)
    if event=='UNKNOWN':return replace(s,changed=True,uncertain=True)
    if s.crashed or s.changed:return s
    t=s.staging
    if event=='BEGIN' and t is None:return replace(s,staging=Slot(s.target.context,s.target.epoch,s.target.sequence,loss=s.target.loss,uncertain=s.target.uncertain))
    if t is None:return s
    if event in NAMES and t.marker is None:
        i=NAMES.index(event); parts=list(t.parts);parts[i]=s.target.parts[i];return replace(s,staging=replace(t,parts=tuple(parts)))
    if event=='SEAL' and t.marker is None and t.parts==s.target.parts:
        candidate=replace(t,marker=seal(s.target));inspect(candidate);return replace(s,staging=candidate)
    if event=='ADVANCE' and t.marker is not None:
        ref,_=inspect(t)
        if ref==reference(s.target) and s.ref.sequence+1==ref.sequence:return replace(s,ref=ref)
    return s
@dataclass(frozen=True)
class Assessment:
    status:str
    diagnostic_budget:int|None=None
    @property
    def spendable_budget(self):return None
    @property
    def restart_allowed(self):return False
    @property
    def admitted(self):return False

def assess(s,expected,*,fixture_trusted=False):
    if not s.crashed:return Assessment('NOT_CRASHED')
    if fixture_trusted is not True or type(expected) is not Reference:return Assessment('UNVERIFIED')
    if expected!=s.ref:return Assessment('REFERENCE_MISMATCH')
    if s.changed or s.loss or s.uncertain:return Assessment('UNCERTAIN')
    # Do not fall back to the old checkpoint after any uncompleted newer transaction.
    t=s.staging
    if t is not None and t.marker is None:return Assessment('INCOMPLETE_CHECKPOINT')
    slot=t if t is not None else s.old
    try: actual,b=inspect(slot)
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):return Assessment('MALFORMED')
    if actual!=expected:return Assessment('UNANCHORED_CHECKPOINT' if actual.sequence>expected.sequence else 'REFERENCE_MISMATCH')
    if slot.loss or slot.uncertain:return Assessment('UNCERTAIN')
    if t is None:return Assessment('HISTORICAL_MATCH_ONLY')
    return Assessment('MATCHED_FIXTURE',b)
