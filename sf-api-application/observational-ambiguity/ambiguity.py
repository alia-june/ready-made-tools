"""R21 finite observational ambiguity model. No authority or actual recovery."""
from dataclasses import dataclass, replace
from itertools import product
from types import MappingProxyType
import checkpoint as p
import split_lifecycle as l
FIELDS=('current','ref','ack','head','finalized','intent','staging','previous')
ENVELOPES=('retained_latches','erasable_latches')
MAX_WORLDS=1000
MAX_EDGES=250000
@dataclass(frozen=True)
class Observation:
    media:l.State
    witnesses:tuple
@dataclass(frozen=True)
class Diagnostic:
    status:str
    hypotheses:int=0
    diagnostic_budget:int|None=None
    spendable_budget:None=None
    restart_allowed:bool=False
    admitted:bool=False

def witnesses(s):return s.ref,s.intent if s.intent is not None else s.head,s.finalized

def valid_media(s):
    return (type(s) is l.State and all(type(getattr(s,k)) is bool for k in ('crashed','loss','uncertain')) and all(p.valid_reference(getattr(s,k)) for k in ('ref','ack','head','finalized')) and (s.intent is None or p.valid_reference(s.intent)) and p.valid_slot_shape(s.current) and all(x is None or p.valid_slot_shape(x) for x in (s.staging,s.previous)))

def choices(a,b):return (a,) if a==b else (a,b)

def alternatives(s,old,mode):
    if mode not in ENVELOPES:raise ValueError('fault envelope')
    w=witnesses(s); ow=witnesses(old)
    domains=[choices(getattr(s,k),getattr(old,k)) for k in FIELDS]
    domains += [choices(s.loss,False),choices(s.uncertain,False)] if mode=='erasable_latches' else [(s.loss,),(s.uncertain,)]
    for v in product(*domains):
        m=replace(s,**dict(zip((*FIELDS,'loss','uncertain'),v)),crashed=True)
        for t in product(*(choices(x,y) for x,y in zip(w,ow))):yield Observation(m,t)

class Universe:
    def __init__(self,pairs,mode,*,edge_limit=MAX_EDGES):
        if type(mode) is not str or mode not in ENVELOPES or type(edge_limit) is not int or not 1<=edge_limit<=MAX_EDGES:raise ValueError('bounds')
        self.mode=mode; self.complete=False; self.index={}; self.worlds=[]; self.edges=0
        for s,old in pairs:
            if len(self.worlds)>=MAX_WORLDS:raise ValueError('world cap')
            if not valid_media(s) or not valid_media(old) or not s.crashed or old.crashed or l.phase(old)!='FINALIZED' or l.phase(s)=='MALFORMED':raise ValueError('world shape')
            if s in self.worlds:raise ValueError('duplicate world')
            self.worlds.append(s)
            idx=len(self.worlds)-1
            for o in alternatives(s,old,mode):
                if self.edges>=edge_limit:return
                self.edges+=1
                self.index.setdefault(o,set()).add(idx)
        if not self.worlds:raise ValueError('empty universe')
        self.worlds=tuple(self.worlds)
        self.index=MappingProxyType({k:frozenset(v) for k,v in self.index.items()})
        self.complete=True
    def assess(self,o):
        if not self.complete:return Diagnostic('INCOMPLETE_UNIVERSE')
        if type(o) is not Observation or not valid_media(o.media) or not o.media.crashed or type(o.witnesses) is not tuple or len(o.witnesses)!=3 or not all(p.valid_reference(r) for r in o.witnesses):return Diagnostic('OUTSIDE_MODEL')
        try: ids=self.index.get(o)
        except (TypeError,ValueError,RecursionError):return Diagnostic('OUTSIDE_MODEL')
        if not ids:return Diagnostic('OUTSIDE_MODEL')
        if len(ids)>1:return Diagnostic('AMBIGUOUS',len(ids))
        s=self.worlds[next(iter(ids))]
        if s.loss or s.uncertain:return Diagnostic('UNCERTAIN',1)
        if l.phase(s)!='FINALIZED':return Diagnostic('PENDING',1)
        if replace(s,crashed=True)!=o.media or witnesses(s)!=o.witnesses:return Diagnostic('FAULTED_OBSERVATION',1)
        return Diagnostic('MODEL_CONSISTENT_ONLY',1) # no budget, even in singleton
