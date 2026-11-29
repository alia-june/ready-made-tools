"""Bounded abstract root model, independent of SQLite and cryptography.
Two transaction IDs, costs 1 and 2, one namespace, initial budget 2.
Explores all reachable states, not an implementation equivalence proof.
"""
from dataclasses import dataclass
from collections import deque
@dataclass(frozen=True)
class State:
    registration:int=0
    rows:tuple=()
    remaining:int=2

def step(s,op):
    if op[0]=='register':
        return State(op[1],s.rows,s.remaining) if s.registration==0 else s
    if op[0]!='submit' or not s.registration or op[1]!=s.registration: return s
    _,_,tx,permit,expected=op
    if any(row[0]==tx for row in s.rows) or expected!=len(s.rows): return s
    cost=tx+1; accepted=permit and cost<=s.remaining
    return State(s.registration,s.rows+((tx,permit,accepted),),s.remaining-(cost if accepted else 0))

def explore():
    ops=[('register',i) for i in (1,2)]+[('submit',i,tx,permit,seq) for i in (1,2) for tx in (0,1) for permit in (False,True) for seq in range(3)]+[('unavailable',),('read',),('rollback-client',)]
    q=deque([State()]); seen=set(q); edges=0
    while q:
        s=q.popleft()
        for op in ops:
            t=step(s,op); edges+=1
            assert t.remaining>=0 and t.remaining<=s.remaining
            assert t.rows[:len(s.rows)]==s.rows
            assert len({r[0] for r in t.rows})==len(t.rows)
            assert t.remaining==2-sum(r[0]+1 for r in t.rows if r[2])
            assert all(not r[2] or r[1] for r in t.rows)
            assert not s.registration or s.registration==t.registration
            assert step(t,op)==t
            if t not in seen: seen.add(t); q.append(t)
    return dict(states=len(seen),edges=edges,operations=len(ops))
if __name__=='__main__': print(explore())
