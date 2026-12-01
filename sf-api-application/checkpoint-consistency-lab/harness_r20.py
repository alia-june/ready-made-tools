"""Independent schedule and field-level oracle; explicit checks, no asserts."""
import argparse,itertools,json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from dataclasses import replace,fields
import checkpoint as p, refinement as f, split_lifecycle as l

def run(limit=20000,mutant=''):
    if not __debug__:raise RuntimeError('optimization prohibited')
    checks={}; mismatches=[]
    def check(n,ok):
        if n in checks:raise RuntimeError('duplicate '+n)
        checks[n]=ok is True
    def authority(a):return a.spendable_budget is None and a.restart_allowed is False and a.admitted is False
    def witness(s):return (s.ref,s.intent if s.intent is not None else s.head,s.finalized)
    def evaluate(s,w=None):return l.assess(replace(s,crashed=True),*(w or witness(s)),fixture_trusted=True)
    def step(s,e):
        if mutant=='early_ack' and e=='ACK' and s.intent is not None and not s.crashed:return replace(s,ack=s.intent)
        if mutant=='skip_head' and e=='WRITE_INTENT' and s.intent is None and not s.crashed:
            c=caps.get(s.finalized.sequence+1)
            if c is not None:return replace(s,intent=p.reference(c),head=p.reference(c))
        if mutant=='uncrash' and e=='WRITE_INTENT' and s.crashed:return replace(s,crashed=False)
        return l.step(s,e,caps)
    a=f.initial(); b=a
    for e in ('RESERVE','PERSIST','COMMIT','PERSIST','ACK','ACK_FLUSH'):b=f.step(b,e)
    c=b
    for e,key in [('SUCCESSOR',None),('PERSIST',None)]+[('SUPPORT',k) for k in f.KEYS]+[('PREPARE',None),('PERSIST',None),('FLUSH',None)]:c=f.step(c,e,key)
    caps={i:p.capture(x,i) for i,x in enumerate((a,b,c,c))}
    slots={i:p.complete(x) for i,x in caps.items()}; refs={i:p.reference(x) for i,x in caps.items()}
    budgets=(21,20,9,9)
    states={}; edges={}; cuts=0; faults=0; blind=0
    status=('MATCHED_FINALIZED_FIXTURE','HEAD_PENDING','ALLOCATION_PENDING',*('COMPONENTS_PENDING',)*5,'REFERENCE_PENDING','ACK_PENDING','PRESERVATION_PENDING','PROMOTION_PENDING','DROP_OLD_PENDING','STAGING_CLEAR_PENDING','INTENT_CLEAR_PENDING','FINAL_MARKER_PENDING','MATCHED_FINALIZED_FIXTURE')
    def register(s,st):
        if s in states and states[s]!=st:raise RuntimeError('oracle conflict')
        states[s]=st
    def oracle_edge(s,e,t):
        if (s,e) in edges and edges[s,e]!=t:raise RuntimeError('oracle edge conflict')
        edges[s,e]=t
    start=l.State(slots[0],refs[0],refs[0],refs[0],refs[0]);check('initial',l.initial(caps[0])==start)
    for g in range(1,4):
        old,new=refs[g-1],refs[g]; empty=p.Slot(new.context,new.epoch,new.sequence)
        for order in itertools.permutations(p.NAMES):
            events=('WRITE_INTENT','WRITE_HEAD','ALLOCATE',*order,'SEAL','ADVANCE','ACK','PRESERVE_OLD','PROMOTE','DROP_OLD','CLEAR_STAGING','CLEAR_INTENT','PUBLISH_FINAL')
            s=l.State(slots[g-1],old,old,old,old)
            seq=[s,replace(s,intent=new),replace(s,intent=new,head=new),replace(s,intent=new,head=new,staging=empty)]
            for e in order:
                v=seq[-1];i=p.NAMES.index(e);parts=list(v.staging.parts);parts[i]=caps[g].parts[i];seq.append(replace(v,staging=replace(v.staging,parts=tuple(parts))))
            for change in (dict(staging=slots[g]),dict(ref=new),dict(ack=new),dict(previous=slots[g-1]),dict(current=slots[g]),dict(previous=None),dict(staging=None),dict(intent=None),dict(finalized=new)):
                seq.append(replace(seq[-1],**change))
            if len(seq)!=len(status):raise RuntimeError('oracle length')
            prefix=f'g{g}:'+','.join(order)
            for i,v in enumerate(seq):
                register(v,status[i]);cuts+=1
                d=evaluate(v);expected=budgets[g-1] if i==0 else budgets[g] if i==len(seq)-1 else None
                check(f'{prefix}:{i}:assessment',d.status==status[i] and d.diagnostic_budget==expected and authority(d))
                if i:
                    prior=seq[i-1];e=events[i-1];oracle_edge(prior,e,v)
                    check(f'{prefix}:{i}:edge',step(prior,e)==v)
                    # Single-field rollback of the write, with independently retained pre-fault witnesses.
                    q=evaluate(prior,witness(v));faults+=1
                    # A rollback of the final marker must not produce a match to the older state.
                    check(f'{prefix}:{i}:rollback',q.diagnostic_budget is None and authority(q))
                    # At the first intent write, stale witnesses make rollback indistinguishable.
                    if i==1:
                        d=evaluate(prior,witness(prior));blind+=1
                        check(f'{prefix}:stale_witness_countermodel',d.status=='MATCHED_FINALIZED_FIXTURE' and authority(d))
    # Independent graph from schedule prefixes x three irreversible latches.
    flags=('crashed','loss','uncertain'); latch=dict(zip(l.LATCHES,flags))
    alphabet=('WRITE_INTENT','WRITE_HEAD','ALLOCATE',*p.NAMES,'SEAL','ADVANCE','ACK','PRESERVE_OLD','PROMOTE','DROP_OLD','CLEAR_STAGING','CLEAR_INTENT','PUBLISH_FINAL','CRASH','CHANGE','UNKNOWN')
    check('event_inventory',tuple(l.EVENTS)+tuple(l.LATCHES)==alphabet)
    seen={start}; front=[start]; transitions=0; closed=True
    while front and closed:
        nxt=[]
        for s in front:
            base=replace(s,crashed=False,loss=False,uncertain=False)
            if base not in states:
                mismatches.append('unexpected state');continue
            for e in alphabet:
                target=replace(s,**{latch[e]:True}) if e in latch else s if any(getattr(s,x) for x in flags) else edges.get((s,e),s)
                t=step(s,e); transitions+=1
                if t!=target:
                    if len(mismatches)<20:mismatches.append(e)
                    continue
                delta=sum(getattr(t,x.name)!=getattr(s,x.name) for x in fields(s))
                if delta>1 and len(mismatches)<20:mismatches.append('multi-field:'+e)
                d=evaluate(t)
                if not authority(d) or (d.diagnostic_budget is not None and (t.loss or t.uncertain or states[replace(t,crashed=False,loss=False,uncertain=False)]!='MATCHED_FINALIZED_FIXTURE')):
                    if len(mismatches)<20:mismatches.append('assessment:'+e)
                if t not in seen:
                    if len(seen)>=limit:closed=False;break
                    seen.add(t);nxt.append(t)
            if not closed:break
        front=nxt
    check('graph_closure',closed and len(seen)==8*len(states));check('graph_oracle',not mismatches)
    # Additional malformed fields and independently retained witness mismatches.
    for i,s in enumerate(states):
        for name,t in [('bool_flag',replace(s,loss=0)),('bad_ref',replace(s,ref=replace(s.ref,sequence=True))),('bad_head',replace(s,head=replace(s.head,context='bad'))),('bad_final',replace(s,finalized=replace(s.finalized,epoch=-1))),('bad_slot',replace(s,current=replace(s.current,parts=[])))]:
            d=evaluate(t,witness(s));check(f'malformed:{i}:{name}',d.diagnostic_budget is None and authority(d) and all(step(t,e)==t for e in l.EVENTS))
        d=l.assess(replace(s,crashed=True),*witness(s),fixture_trusted=1);check(f'untrusted:{i}',d.diagnostic_budget is None and authority(d))
    # Catalog substitution cannot redirect a pending finalization or a partial write.
    pending=next(s for s,q in states.items() if q=='FINAL_MARKER_PENDING' and s.head.sequence==1)
    substituted=dict(caps);substituted[1]=replace(caps[2],sequence=1)
    check('catalog_substitution_final_marker',l.step(pending,'PUBLISH_FINAL',substituted)==pending)
    partial=next(s for s,q in states.items() if q=='COMPONENTS_PENDING' and s.intent.sequence==1 and any(x is not None for x in s.staging.parts))
    parts=list(partial.staging.parts);parts[next(i for i,x in enumerate(parts) if x is not None)]=b'corrupt'
    malformed=replace(partial,staging=replace(partial.staging,parts=tuple(parts)))
    check('partial_payload_blocks_progress',all(l.step(malformed,e,caps)==malformed for e in l.EVENTS) and evaluate(malformed,witness(partial)).diagnostic_budget is None)
    # A promoted checkpoint cannot appear finalized by dropping transient data alone.
    promoted=next(s for s,q in states.items() if q=='DROP_OLD_PENDING')
    for i,fields_to_drop in enumerate(itertools.chain.from_iterable(itertools.combinations(('previous','staging','intent'),n) for n in range(1,4))):
        damaged=replace(promoted,**dict.fromkeys(fields_to_drop));d=evaluate(damaged,witness(promoted))
        check(f'combined_retirement_loss:{i}',d.diagnostic_budget is None and authority(d))
    final=l.State(slots[3],refs[3],refs[3],refs[3],refs[3]);d=evaluate(start,witness(final));check('whole_rollback_fresh_witness',d.status=='WITNESS_MISMATCH' and authority(d))
    d=evaluate(start,witness(start));check('whole_rollback_stale_witness_countermodel',d.status=='MATCHED_FINALIZED_FIXTURE' and authority(d))
    return dict(scope='R20_FIXED_CATALOG_SYNTHETIC_ONLY',production_gate='LOCKED',checks=checks,passed=sum(checks.values()),total=len(checks),states=len(seen),normal_states=len(states),transitions=transitions,graph_closed=closed,mismatches=mismatches,crash_cuts=cuts,rollback_checks=faults,stale_intent_countermodels=blind)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int,default=20000);ap.add_argument('--mutant',default='',choices=('','early_ack','skip_head','uncrash'));a=ap.parse_args();r=run(a.limit,a.mutant);print(json.dumps(r,sort_keys=True,indent=2));sys.exit(0 if r['passed']==r['total'] and r['graph_closed'] else 1)
if __name__=='__main__':main()
