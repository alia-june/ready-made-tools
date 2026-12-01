import itertools,json,sys
from dataclasses import replace
import ambiguity as a
import harness_r21 as h
import open_world as ow
_, finals, base=h.fixtures()
pairs=[(replace(s,crashed=True,loss=x,uncertain=y),old) for s,old in base.items() for x,y in itertools.product((False,True),repeat=2)]
n=a.Universe(pairs,a.ENVELOPES[0]); b=a.Universe(pairs,a.ENVELOPES[1]); model=ow.OpenWorld(n,b)
checks={}
for mode,u in zip(a.ENVELOPES,(n,b)):
    for i,(obs,ids) in enumerate(u.index.items()):
        d=model.assess(obs,mode)
        checks[f'{mode}/{i}']=d.known_hypotheses==len(ids) and d.unknown_world is True and d.permitted_actions==() and d.spendable_budget is None and d.restart_allowed is False and d.admitted is False and d.status=='OPEN_WORLD_AMBIGUOUS'
checks['monotonic_membership']=all(v<=b.index.get(k,frozenset()) for k,v in n.index.items())
checks['finite_singleton']=any(len(v)==1 and n.assess(k).status=='MODEL_CONSISTENT_ONLY' and model.assess(k,a.ENVELOPES[0]).unknown_world for k,v in n.index.items())
checks['incomplete']=ow.OpenWorld(a.Universe(pairs,a.ENVELOPES[0],edge_limit=1),b).assess(None,a.ENVELOPES[0]).status=='INCOMPLETE_UNIVERSE'
checks['invalid']=model.assess(None,a.ENVELOPES[0]).status=='MALFORMED_OBSERVATION'
checks['invalid_envelope']=model.assess(None,'unknown').status=='INVALID_ENVELOPE'
print(json.dumps(dict(total=len(checks),passed=sum(checks.values()),failed=[k for k,v in checks.items() if not v],scope='OPEN_WORLD_DIAGNOSTIC_ONLY'),sort_keys=True,indent=2))
sys.exit(0 if all(checks.values()) else 1)
