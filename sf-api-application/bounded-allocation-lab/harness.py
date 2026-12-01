"""Independent bounded oracle for allocation/merge/replay. Explicit checks under -O."""
import sys,json,hashlib,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import allocation as a, composition as c, mechanisms as m

GOOD=c.Observation('ctx','src',0,c.Kind.SUBSTITUTE,(m.Y,m.Y))
CONFLICT=c.Observation('ctx','src',0,c.Kind.SUBSTITUTE,(m.N,m.N))
OTHER=c.Observation('ctx','src',1,c.Kind.CREDENTIALS,(m.N,m.Y,m.N))
UNKNOWN=c.Observation('ctx','src',2,c.Kind.EFFECT_UNKNOWN,())
EVENTS=(('allocate','A',1),('allocate','B',1),('allocate','A',2),('observe','A',GOOD),('observe','B',GOOD),('observe','B',CONFLICT),('observe','A',OTHER),('observe','B',UNKNOWN),('merge','A','B'),('merge','B','A'))

# Separate transition oracle for the representative alphabet; intentionally does not call allocation or composition.
def oracle(events,budget=2):
    free=budget; claims={}; retired=set(); seen={}; reasons=set(); outcomes=[]
    for kind,actor,p in events:
        if kind=='allocate':
            if actor in claims or actor in retired or p>free:
                reasons.add('ALLOCATION_REJECTED'); outcomes.append('REJECTED')
            else:
                claims[actor]=p; free-=p; outcomes.append('ALLOCATED_DIAGNOSTIC_ONLY')
        elif actor not in claims:
            reasons.add('UNKNOWN_OR_RETIRED_CLAIM'); outcomes.append('REJECTED')
        elif kind=='merge':
            if p not in claims:
                reasons.add('MERGE_REJECTED'); outcomes.append('REJECTED')
            else:
                claims[actor]+=claims.pop(p); retired.add(p); outcomes.append('MERGED_DIAGNOSTIC_ONLY')
        else:
            if p==UNKNOWN: reasons.add('EFFECT_UNKNOWN')
            key=(p.source,p.sequence)
            if key in seen:
                if seen[key]==p: outcomes.append('DUPLICATE')
                else: reasons.add('PROVENANCE_CONFLICT'); outcomes.append('REJECTED')
            elif not claims[actor]: reasons.add('BUDGET_EXHAUSTED'); outcomes.append('REJECTED')
            else:
                claims[actor]-=1; seen[key]=p; outcomes.append('RECORDED_DIAGNOSTIC_ONLY')
    contradictions=()
    if not seen: reasons.add('NO_EVIDENCE')
    if CONFLICT in seen.values() or OTHER in seen.values(): reasons.add('UNFAVORABLE_DIAGNOSTIC')
    if GOOD in seen.values() and OTHER in seen.values():
        reasons.add('CONTRADICTORY_EVIDENCE'); contradictions=('shared.scope_consistent',)
    return (free,tuple(sorted(claims.items())),tuple(sorted(retired)),tuple(seen.values()),tuple(sorted(reasons)),contradictions,tuple(outcomes))

checks=[];failed=[]
def check(name,condition):
    checks.append(name)
    if condition is not True: failed.append(name)
def command(l,kind,actor,p,rev=None,subject='subject',context='ctx'):
    return l.apply(a.Command(subject,context,l.view().revision if rev is None else rev,kind,actor,p))
def good(v):
    return v.unallocated+sum(n for _,n in v.claims)+len(v.observations)==v.initial and all(n>=0 for _,n in v.claims) and v.unallocated>=0 and not set(dict(v.claims))&set(v.retired) and v.authority is False and v.effects is False and v.restart_permission is False
for i,events in enumerate(itertools.product(EVENTS,repeat=4)):
    l=a.Ledger('subject','ctx',2); outcomes=[]; ok=True
    for event in events:
        outcomes.append(command(l,*event)); ok=ok and good(l.view())
    v=l.view(); actual=(v.unallocated,v.claims,v.retired,v.observations,v.reasons,v.contradictions,tuple(outcomes))
    check(f'schedule/{i}',ok and actual==oracle(events) and v.revision==4)
for n in range(33):
    l=a.Ledger('subject','ctx',n); command(l,'allocate','A',n); command(l,'allocate','B',0)
    for i in range(n): command(l,'observe','A',c.Observation('ctx','src',i,c.Kind.SUBSTITUTE,(m.Y,m.Y)))
    command(l,'observe','B',c.Observation('ctx','unknown',0,c.Kind.EFFECT_UNKNOWN,()));v=l.view()
    check(f'budget/{n}',good(v) and len(v.observations)==n and v.unallocated==0 and 'EFFECT_UNKNOWN' in v.reasons and 'BUDGET_EXHAUSTED' in v.reasons)
l=a.Ledger('subject','ctx',2); command(l,'allocate','A',1); before=l.view()
for i,cmd in enumerate([a.Command('subject','ctx',True,'allocate','B',1),a.Command('foreign','ctx',1,'allocate','B',1),a.Command('subject','ctx',0,'allocate','B',1),a.Command('subject','ctx',1,'bad','B',1),None]):
    check(f'ingress/{i}',l.apply(cmd) in ('INVALID_COMMAND','STALE_OR_FOREIGN') and l.view()==before)
check('ingress/bool_budget',command(l,'allocate','B',True)=='REJECTED' and good(l.view()))
l=a.Ledger('subject','ctx',2); command(l,'allocate','A',0)
for i in range(63): command(l,'observe','A',GOOD)
check('capacity/boundary',l.view().revision==64 and not l.view().overflow)
check('capacity/marker',command(l,'observe','A',UNKNOWN)=='CAPACITY_HELD' and 'EFFECT_UNKNOWN' in l.view().reasons and l.view().overflow)
v=l.view();check('capacity/frozen',command(l,'observe','A',c.Observation('ctx','src',3,c.Kind.HALT_UNRESOLVED,()))=='CAPACITY_HELD' and l.view()==v)
# Independent ledger counterexample: same binding, incompatible claims, no common arbitration.
x=a.Ledger('subject','ctx',1);y=a.Ledger('subject','ctx',1)
check('fork/identical',a.compare(x.view(),y.view()).status=='IDENTICAL_NOT_AUTHENTICATED')
command(x,'allocate','A',1);command(y,'allocate','B',1)
check('fork/divergence',a.compare(x.view(),y.view()).status=='SAME_REVISION_DIVERGENCE')
command(x,'observe','A',GOOD)
check('fork/order',a.compare(x.view(),y.view()).status=='ORDER_UNPROVEN')
command(y,'observe','B',GOOD)
check('fork/double_claim_counterexample',len(x.view().observations)+len(y.view().observations)==2 and x.view().initial==y.view().initial==1)
check('fork/no_budget',all(a.compare(v,w).held is True and a.compare(v,w).authority is False and a.compare(v,w).spendable_budget is None for v,w in [(x.view(),y.view()),(x.view(),x.view()),(None,y.view())]))
# Directed lifecycle tests beyond four-event schedules.
l=a.Ledger('subject','ctx',4)
for actor in ('A','B','C','D'): command(l,'allocate',actor,1)
check('claims/cap',command(l,'allocate','E',0)=='REJECTED' and good(l.view()))
command(l,'observe','A',GOOD);command(l,'observe','B',OTHER);command(l,'merge','A','B')
check('claims/merge',l.view().contradictions==('shared.scope_consistent',) and dict(l.view().claims)['A']==0 and 'B' in l.view().retired and good(l.view()))
check('claims/no_resurrection',command(l,'allocate','B',0)=='REJECTED' and 'B' not in dict(l.view().claims))
check('claims/retired_observe',command(l,'observe','B',UNKNOWN)=='REJECTED' and 'EFFECT_UNKNOWN' not in l.view().reasons)
l=a.Ledger('subject','ctx',2);command(l,'allocate','A',1);command(l,'allocate','B',1);command(l,'merge','A','B')
check('claims/resurrection_below_cap',command(l,'allocate','B',0)=='REJECTED' and good(l.view()))
l=a.Ledger('subject','ctx',1);command(l,'allocate','A',1);command(l,'observe','A',GOOD)
marker=c.Observation('ctx','src',0,c.Kind.EFFECT_UNKNOWN,())
check('marker/conflict',command(l,'observe','A',marker)=='REJECTED' and {'EFFECT_UNKNOWN','PROVENANCE_CONFLICT'}<=set(l.view().reasons) and len(l.view().observations)==1)
v=l.view();check('marker/stale',command(l,'observe','A',c.Observation('ctx','src',3,c.Kind.HALT_UNRESOLVED,()),rev=0)=='STALE_OR_FOREIGN' and l.view()==v)
report=dict(total=len(checks),passed=len(checks)-len(failed),failed=failed,inventory_sha256=hashlib.sha256('\n'.join(checks).encode()).hexdigest(),schedules=10000,depth=4,alphabet=10,scope='SINGLE_SHARED_LEDGER_SYNTHETIC_ONLY')
print(json.dumps(report,indent=2,sort_keys=True));sys.exit(bool(failed))
