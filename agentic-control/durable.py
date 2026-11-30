"""Transactional reference adapter. Trusted local host and SQLite file; mock effects only.
No untrusted Python callers, external tool execution, or production security boundary.
"""
from contextlib import contextmanager
from dataclasses import asdict
import os, sqlite3, time, json
from kernel import (Kernel, Action, Policy, Contract, Approval, Binding, Commitment,
                    Rejected, integer, canonical, digest)

VERSION = 1

def dump(k):
    return dict(policy=asdict(k._policy), contract=asdict(k._contract), principal=k._principal,
                budget=k._budget, state=k._state, deployment=k._deployment,
                keys={p:v.hex() for p,v in k._keys.items()},
                attempts={t:[asdict(a),asdict(b)] for t,(a,b) in k._attempts.items()},
                approvals={t:asdict(a) for t,a in k._approvals.items()},
                commits={t:asdict(c) for t,c in k._commits.items()},
                status=k._status, audit=k._audit, effects=k._effects, healthy=k._healthy)

def restore(d, clock):
    p=d['policy']; c=d['contract']
    policy=Policy(p['revision'],p['epoch'],tuple(map(tuple,p['permits'])),tuple(map(tuple,p['denies'])),tuple(p['required']),p['max_cost'])
    contract=Contract(c['revision'],tuple(c['scope']),tuple(c['required']),tuple(c['forbidden']),c['accepted'])
    k=Kernel(policy,contract,d['budget'],principal=d['principal'],clock=clock)
    k._state=d['state']; k._deployment=d['deployment']; k._keys={p:bytes.fromhex(v) for p,v in d['keys'].items()}
    k._attempts={t:(Action(**a),Binding(**b)) for t,(a,b) in d['attempts'].items()}
    k._approvals={t:Approval(**a) for t,a in d['approvals'].items()}
    k._commits={t:Commitment(v['token'],v['attempt'],Action(**v['action']),Binding(**v['binding'])) for t,v in d['commits'].items()}
    k._status=d['status']; k._audit=list(map(tuple,d['audit'])); k._effects=list(map(tuple,d['effects'])); k._healthy=d['healthy']
    return k

class DurableKernel:
    """Explicit create/open. Each operation locks, loads, evaluates, persists and commits.
    Clock is trusted wall time (or injected fixture); a persisted high-water mark blocks rollback.
    Trusted host must call recover after an uncertain restart before admitting new work.
    A lost response after COMMIT must be reconciled by reading the attempt status.
    """
    def __init__(self,path,*,clock=None,fault=None):
        self.path=os.path.abspath(os.fspath(path)); self.clock=clock or time.time_ns; self.fault=fault
    @classmethod
    def create(cls,path,policy,contract,budget,*,principal,clock=None,fault=None,isolation_required=False,anchor_required=False):
        self=cls(path,clock=clock,fault=fault)
        k=Kernel(policy,contract,budget,principal=principal,clock=self.clock)
        if isolation_required: k._audit.append(('ISOLATION_REQUIRED','v0.5'))
        if anchor_required: k._audit.append(('ANCHOR_REQUIRED','v0.6'))
        now=self._now(); fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL, clock INTEGER NOT NULL, capacity INTEGER NOT NULL, payload BLOB NOT NULL, checksum TEXT NOT NULL)')
            data=dump(k); db.execute('INSERT INTO state VALUES(1,?,?,?,?,?)',(VERSION,now,budget,canonical(data),digest('durable-v1',[VERSION,now,budget,data])))
            db.commit()
        return self
    @contextmanager
    def _connection(self):
        from pathlib import Path
        db=sqlite3.connect(Path(self.path).as_uri()+'?mode=rw',uri=True,timeout=5,isolation_level=None)
        try:
            db.execute('PRAGMA synchronous=FULL'); yield db
        finally: db.close()
    def _now(self):
        n=self.clock()
        if type(n) is not int or not 0<=n<=2**63-1: raise Rejected('invalid durable clock')
        return n
    def _fault(self,phase):
        if self.fault: self.fault(phase)
    @staticmethod
    def _invariants(k,capacity):
        # Each committed attempt has a unique token and exactly one terminal or reserved status.
        attempts=[c.attempt for c in k._commits.values()]
        if len(set(attempts))!=len(attempts) or set(attempts)!=set(k._status): raise Rejected('commit index mismatch')
        if any(t!=c.token or k._attempts.get(c.attempt)!=(c.action,c.binding) for t,c in k._commits.items()): raise Rejected('commit binding mismatch')
        valid={'COMMITTED','STOPPED','CANCELLED','EXECUTED_UNVERIFIED'}
        if not set(k._status.values())<=valid: raise Rejected('unknown state')
        expected={(c.attempt,c.action.effect,c.action.resource) for c in k._commits.values() if k._status[c.attempt]=='EXECUTED_UNVERIFIED'}
        if len(k._effects)!=len(expected) or set(k._effects)!=expected: raise Rejected('effect index mismatch')
        held=sum(c.action.cost for c in k._commits.values() if k._status[c.attempt] in {'COMMITTED','EXECUTED_UNVERIFIED'})
        if k._budget<0 or k._budget+held!=capacity: raise Rejected('budget conservation violated')
    def _run(self,operation,*,observe=False,verify_row=None,record_row=None):
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT version,clock,capacity,payload,checksum FROM state WHERE id=1').fetchone()
            if not row or row[0]!=VERSION: raise Rejected('unsupported or missing store')
            if verify_row is not None: verify_row(row)
            _,last,capacity,payload,checksum=row
            data=json.loads(payload)
            if digest('durable-v1',[VERSION,last,capacity,data])!=checksum: raise Rejected('snapshot checksum mismatch')
            # Read-only reconciliation stays available during clock failure.
            now=last if observe else self._now()
            if now<last: raise Rejected('clock rollback')
            k=restore(data,lambda:now); self._invariants(k,capacity)
            if not observe and not getattr(self,'_anchored_adapter',False) and any(name=='ANCHOR_REQUIRED' for name,_ in k._audit):
                raise Rejected('anchored adapter required')
            if not observe and not getattr(self,'_isolated_adapter',False) and any(name in ('ISOLATION_REQUIRED','ISOLATED_SESSION') for name,_ in k._audit):
                raise Rejected('isolated adapter required')
            result=operation(k)
            self._invariants(k,capacity)
            if not observe:
                self._fault('after_operation')
                data=dump(k); payload=canonical(data); checksum=digest('durable-v1',[VERSION,now,capacity,data])
                db.execute('UPDATE state SET clock=?,payload=?,checksum=? WHERE id=1',(now,payload,checksum))
                if record_row is not None: record_row((VERSION,now,capacity,payload,checksum))
                self._fault('before_commit'); db.commit(); self._fault('after_commit')
            else: db.rollback()
            return result
    def approve(self,a,ttl=1_000_000_000): return self._run(lambda k:k.approve(a,ttl))
    def update_policy(self,p): return self._run(lambda k:k.update_policy(p))
    def update_contract(self,c): return self._run(lambda k:k.update_contract(c))
    def set_health(self,h): return self._run(lambda k:k.set_health(h))
    def revoke(self,p): return self._run(lambda k:k.revoke(p))
    def begin(self,raw,ttl=1_000_000_000): return self._run(lambda k:k.begin(raw,ttl))
    def evaluate(self,t): return self._run(lambda k:k.evaluate(t))
    def decide(self,t,r): return self._run(lambda k:k.decide(t,r))
    def commit(self,t,r): return self._run(lambda k:k.commit(t,r))
    def dispatch_mock(self,token,raw):
        def op(k):
            c=k._commits.get(token) if type(token) is str else None
            before=k._status.get(c.attempt) if c else None
            ok=k.dispatch_mock(token,raw)
            if c and before=='COMMITTED' and k._status[c.attempt]=='STOPPED':
                k._budget+=c.action.cost; k._state+=1; k._audit.append(('REFUNDED',c.attempt))
            return ok
        return self._run(op)
    @staticmethod
    def _cancel(k,c):
        if k._status[c.attempt]!='COMMITTED': return False
        k._status[c.attempt]='CANCELLED'; k._budget+=c.action.cost; k._state+=1
        k._audit.append(('CANCELLED',c.attempt)); k._audit.append(('REFUNDED',c.attempt)); return True
    def cancel(self,token):
        def op(k):
            c=k._commits.get(token) if type(token) is str else None
            return self._cancel(k,c) if c else False
        return self._run(op)
    def recover(self):
        """Trusted recovery: cancel undispatched mock commitments, revoke all approvals,
        invalidate outstanding evaluations. Does not retry or erase recorded effects."""
        def op(k):
            cancelled=[c.attempt for c in k._commits.values() if self._cancel(k,c)]
            k._approvals.clear(); k._state+=1; k._audit.append(('RECOVERED',str(k._state)))
            return tuple(cancelled)
        return self._run(op)
    def snapshot(self): return self._run(lambda k:k.snapshot(),observe=True)
    def reconcile(self,attempt):
        def op(k):
            if attempt not in k._attempts: return 'UNKNOWN_ATTEMPT'
            return k._status.get(attempt,'NOT_COMMITTED')
        return self._run(op,observe=True)
