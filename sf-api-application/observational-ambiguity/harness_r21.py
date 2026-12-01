"""Independent schedule and subset oracle for R21; fixed catalog only."""
import argparse, json, itertools, pathlib, sys
from dataclasses import replace
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import ambiguity as a, checkpoint as p, refinement as f, split_lifecycle as l

def fixtures():
    x=f.initial(); y=x
    for e in ('RESERVE','PERSIST','COMMIT','PERSIST','ACK','ACK_FLUSH'):y=f.step(y,e)
    z=y
    for e,k in [('SUCCESSOR',None),('PERSIST',None)]+[('SUPPORT',k) for k in f.KEYS]+[('PREPARE',None),('PERSIST',None),('FLUSH',None)]:z=f.step(z,e,k)
    caps={i:p.capture(s,i) for i,s in enumerate((x,y,z,z))}; slots={i:p.complete(c) for i,c in caps.items()}; refs={i:p.reference(c) for i,c in caps.items()}
    finals={i:l.State(slots[i],refs[i],refs[i],refs[i],refs[i]) for i in caps}
    pairs={finals[0]:finals[0]}
    # Explicit oracle states, not calls to lifecycle.step.
    for g in range(1,4):
        old,new=refs[g-1],refs[g]; base=finals[g-1]
        for order in itertools.permutations(range(4)):
            s=base
            changes=[dict(intent=new),dict(head=new),dict(staging=p.Slot(new.context,new.epoch,new.sequence))]
            for d in changes:s=replace(s,**d);pairs[s]=base
            for i in order:
                parts=list(s.staging.parts);parts[i]=caps[g].parts[i];s=replace(s,staging=replace(s.staging,parts=tuple(parts)));pairs[s]=base
            for d in (dict(staging=slots[g]),dict(ref=new),dict(ack=new),dict(previous=slots[g-1]),dict(current=slots[g]),dict(previous=None),dict(staging=None),dict(intent=None),dict(finalized=new)):
                s=replace(s,**d);pairs[s]=base
    return caps,finals,pairs

def truth_witness(s):return (s.ref,s.head if s.intent is None else s.intent,s.finalized)

def oracle(pairs,erase):
    result={}; edges=0
    for i,(s,old) in enumerate(pairs):
        # Subset enumeration independent of product implementation; only unequal fields.
        names=[k for k in ('current','ref','ack','head','finalized','intent','staging','previous') if getattr(s,k)!=getattr(old,k)]
        if erase:names += [k for k in ('loss','uncertain') if getattr(s,k)]
        w=truth_witness(s); ow=truth_witness(old)
        changed=[j for j in range(3) if w[j]!=ow[j]]
        for bits in range(1<<len(names)):
            updates={k:getattr(old,k) for j,k in enumerate(names) if bits>>j&1};m=replace(s,crashed=True,**updates)
            for mask in range(1<<len(changed)):
                v=list(w)
                for j,k in enumerate(changed):
                    if mask>>j&1:v[k]=ow[k]
                o=a.Observation(m,tuple(v));result.setdefault(o,set()).add(i);edges+=1
    return result,edges

def run(limit=a.MAX_EDGES,mutant=''):
    if not __debug__:raise RuntimeError('optimization prohibited')
    checks={}; metrics={}
    def check(n,v):
        if n in checks:raise RuntimeError('duplicate check')
        checks[n]=v is True
    caps,finals,base=fixtures(); check('schedule_inventory',len(base)==82)
    # Compare true state inventory with R20 graph (no latches).
    seen={finals[0]}; todo=[finals[0]]
    while todo:
        s=todo.pop()
        for e in l.EVENTS:
            t=l.step(s,e,caps)
            if t not in seen:seen.add(t);todo.append(t)
    check('r20_graph_correspondence',seen==set(base))
    pairs=[(replace(s,crashed=True,loss=loss,uncertain=unc),old) for s,old in base.items() for loss,unc in itertools.product((False,True),repeat=2)]
    check('world_inventory',len(pairs)==328)
    final_crashed={replace(v,crashed=True) for v in finals.values()}
    for mode in a.ENVELOPES:
        u=a.Universe(pairs,mode,edge_limit=limit); ref,n=oracle(pairs,mode=='erasable_latches')
        check(mode+':closed',u.complete); check(mode+':edges',u.edges==n); check(mode+':exact_relation',u.index==ref)
        counts={}; errors=0; authority_errors=0
        for o,ids in ref.items():
            d=u.assess(o)
            if mutant=='choose_latest' and len(ids)>1:d=replace(d,status='MODEL_CONSISTENT_ONLY')
            if mutant=='grant_budget' and len(ids)>1:d=replace(d,spendable_budget=1)
            if len(ids)>1:expected='AMBIGUOUS'
            else:
                s,old=pairs[next(iter(ids))]
                if s.loss or s.uncertain:expected='UNCERTAIN'
                elif s not in final_crashed:expected='PENDING'
                elif o.media!=s or o.witnesses!=truth_witness(s):expected='FAULTED_OBSERVATION'
                else:expected='MODEL_CONSISTENT_ONLY'
            errors+=d.status!=expected or d.hypotheses!=len(ids)
            authority_errors+=not(d.diagnostic_budget is None and d.spendable_budget is None and d.restart_allowed is False and d.admitted is False)
            counts[expected]=counts.get(expected,0)+1
        check(mode+':class_oracle',errors==0);check(mode+':no_authority',authority_errors==0)
        for g in range(4):
            s=replace(finals[g],crashed=True);o=a.Observation(s,truth_witness(s));d=u.assess(o)
            check(f'{mode}:historical:{g}',d.status==('AMBIGUOUS' if mode=='erasable_latches' or g<3 else 'MODEL_CONSISTENT_ONLY'))
        check(mode+':outside',u.assess(a.Observation(replace(finals[0],crashed=True),('bad',)*3)).status==('OUTSIDE_MODEL' if u.complete else 'INCOMPLETE_UNIVERSE'))
        # Well-typed yet impossible observation.
        r=replace(finals[0].ref,context='outside');check(mode+':unknown_context',u.assess(a.Observation(replace(finals[0],crashed=True),(r,r,r))).status==('OUTSIDE_MODEL' if u.complete else 'INCOMPLETE_UNIVERSE'))
        good=replace(finals[3],crashed=True); w=truth_witness(good)
        for name, bad in [('flag_alias',replace(good,loss=0)),('reference_alias',replace(good,ref=replace(good.ref,sequence=True))),('uncrashed',replace(good,crashed=False)),('slot_shape',replace(good,current=replace(good.current,parts=[])))]:
            check(mode+':malformed:'+name,u.assess(a.Observation(bad,w)).status==('OUTSIDE_MODEL' if u.complete else 'INCOMPLETE_UNIVERSE'))
        metrics[mode]=dict(edges=u.edges,classes=len(ref),statuses=counts,max_hypotheses=max(map(len,ref.values())),closed=u.complete)
    cap=a.Universe(pairs,'retained_latches',edge_limit=1);check('truncated_denied',not cap.complete and cap.assess(a.Observation(replace(finals[0],crashed=True),truth_witness(finals[0]))).status=='INCOMPLETE_UNIVERSE')
    for name,rows in [('empty',[]),('duplicate',[pairs[0],pairs[0]]),('wrong_flag',[(replace(pairs[0][0],loss=0),pairs[0][1])])]:
        try:a.Universe(rows,'retained_latches');ok=False
        except ValueError:ok=True
        check('universe_reject:'+name,ok)
    return dict(scope='R21_FIXED_CATALOG_FAULT_ENVELOPES_ONLY',production_gate='LOCKED',checks=checks,passed=sum(checks.values()),total=len(checks),worlds=len(pairs),metrics=metrics)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int,default=a.MAX_EDGES);ap.add_argument('--mutant',choices=('','choose_latest','grant_budget'),default='');args=ap.parse_args();r=run(args.limit,args.mutant);print(json.dumps(r,sort_keys=True,indent=2));sys.exit(0 if r['passed']==r['total'] else 1)
