"""R17 inert diagnostic journal. No IO, authentication, restart or effects."""
from dataclasses import dataclass, asdict
import json, hashlib
import r15_temporal as r
MAX_BYTES=32768
MAX_RECORDS=12
ZERO='0'*64

def encode(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def digest(x): return hashlib.sha256(encode(x)).hexdigest()
def hex64(x): return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def integer(x,lo,hi): return type(x) is int and lo<=x<=hi
@dataclass(frozen=True)
class Anchor:
    context:str
    epoch:int
    head:str
    count:int
    seal:str
@dataclass(frozen=True)
class Assessment:
    status:str
    diagnostic_budget:int|None=None
    @property
    def spendable_budget(self):return None
    @property
    def restart_allowed(self):return False

def make(context,epoch,initial,records,acks):
    rows=[]; prev=ZERO
    for i,rec in enumerate(records):
        payload={'index':i,'previous':prev,'record':asdict(rec)}
        prev=digest(payload); rows.append(dict(payload,hash=prev))
    return encode(dict(context=context,epoch=epoch,initial=initial,rows=rows,acks=list(acks)))

def inspect(blob):
    if type(blob) is not bytes or len(blob)>MAX_BYTES:raise ValueError('size/type')
    doc=json.loads(blob)
    if type(doc) is not dict or set(doc)!={'context','epoch','initial','rows','acks'} or encode(doc)!=blob:raise ValueError('shape/canonical encoding')
    context,epoch,initial,rows,acks=(doc[k] for k in ('context','epoch','initial','rows','acks'))
    if type(context) is not str or not 1<=len(context)<=128 or not integer(epoch,0,2**31-1) or not integer(initial,11,32):raise ValueError('header')
    if type(rows) is not list or not 1<=len(rows)<=MAX_RECORDS or type(acks) is not list or len(acks)>3:raise ValueError('bounds')
    prev=ZERO; records=[]; session=1; budget=initial; last_version=-1; last_gen=1; kinds=set(); commits=set()
    for i,row in enumerate(rows):
        if type(row) is not dict or set(row)!={'index','previous','record','hash'} or not integer(row['index'],i,i) or row['previous']!=prev:raise ValueError('chain')
        payload={k:row[k] for k in ('index','previous','record')}
        if not hex64(row['hash']) or digest(payload)!=row['hash']:raise ValueError('digest')
        prev=row['hash']; x=row['record']
        if type(x) is not dict or set(x)!={'kind','session','generation','version','charge','prefix'}:raise ValueError('record shape')
        k=x['kind'];g=x['generation'];v=x['version']
        if type(k) is not str or k not in ('PREPARE','RESERVE','COMMIT','SUCCESSOR') or not integer(x['session'],session,session) or not integer(g,last_gen,2**31-1) or not integer(v,last_version+1,2**31-1):raise ValueError('record order')
        charge={'PREPARE':11,'RESERVE':1,'COMMIT':0,'SUCCESSOR':0}[k]
        if not integer(x['charge'],charge,charge) or not integer(x['prefix'],0 if k=='PREPARE' else 7,7) or (k=='PREPARE' and x['prefix'] not in (0,7)) or charge>budget or k in kinds:raise ValueError('record semantics')
        rec=r.Record(**x)
        if i==0 and rec!=r.Record('PREPARE',1,1,0,11,7):raise ValueError('genesis')
        if k!='PREPARE' and 'PREPARE' not in kinds:raise ValueError('missing prepare')
        if k=='COMMIT':
            if not any(p.kind=='RESERVE' and p.session==session and p.generation==g for p in records):raise ValueError('missing reservation')
            commits.add(session)
        if k=='SUCCESSOR' and (session>=3 or budget<11 or ('RESERVE' in kinds and 'COMMIT' not in kinds)):raise ValueError('successor')
        records.append(rec);budget-=charge;last_version=v;last_gen=g;kinds.add(k)
        if k=='SUCCESSOR':session+=1;kinds=set()
    if any(not integer(a,1,3) or a not in commits for a in acks) or acks!=sorted(set(acks)):raise ValueError('ack markers')
    # Bind all bytes, including header and acknowledgments, not just record head.
    return Anchor(context,epoch,prev,len(rows),hashlib.sha256(blob).hexdigest()),budget

def assess(blob,anchor=None,*,fixture_trusted=False,expected_context=None,expected_epoch=None,loss=False,uncertain=False):
    try: actual,budget=inspect(blob)
    except (ValueError,TypeError,OverflowError,RecursionError):return Assessment('MALFORMED')
    if fixture_trusted is not True or type(anchor) is not Anchor:return Assessment('UNVERIFIED')
    if type(expected_context) is not str or not integer(expected_epoch,0,2**31-1):return Assessment('UNVERIFIED')
    if actual.context!=expected_context or anchor.context!=expected_context or actual.epoch!=expected_epoch or anchor.epoch!=expected_epoch:return Assessment('CONTEXT_OR_EPOCH_MISMATCH')
    if actual!=anchor:return Assessment('REFERENCE_MISMATCH')
    if loss is not False or uncertain is not False:return Assessment('MATCH_WITH_UNCERTAINTY')
    return Assessment('MATCHED_FIXTURE',budget)
