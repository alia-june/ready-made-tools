"""R3 synthetic-only custodian. Trusted local host; no real dispatcher or OS isolation.
R2 rows are candidates, not R3 effects. Only this journal defines R3 effects.
"""
import sqlite3, os
from pathlib import Path
from contextlib import closing
import anchored as a
import oracle

class Custodian:
    def __init__(self, root, cfg, pin, candidate):
        root=Path(root)
        a.require(root.is_dir() and not root.is_symlink(),'trusted custody root')
        self.path=root.resolve()/'custody.db'
        a.require(not self.path.is_symlink(),'custody symlink')
        self.cfg=a.parse(a.encode(cfg)); self.keys=a.validate_config(self.cfg)
        a.require(a.digest(self.cfg)==pin,'configuration pin')
        a.require(candidate.pin==pin,'candidate config')
        self.pin=pin; self.candidate=candidate
    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        db.execute('PRAGMA synchronous=FULL'); return db
    @classmethod
    def provision(cls,root,cfg,pin,candidate):
        obj=cls(root,cfg,pin,candidate)
        candidate.snapshot(a.genesis(pin))
        fd=os.open(obj.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(obj._db()) as db:
            db.executescript('BEGIN IMMEDIATE; CREATE TABLE meta(pin TEXT NOT NULL); CREATE TABLE accepted(seq INTEGER PRIMARY KEY,tx TEXT UNIQUE NOT NULL,request BLOB NOT NULL,receipt BLOB NOT NULL); CREATE TABLE pending(slot INTEGER PRIMARY KEY CHECK(slot=1),request BLOB NOT NULL);')
            db.execute('INSERT INTO meta VALUES(?)',(pin,)); db.commit()
        return obj
    def _request(self,raw):
        req=a.exact(a.parse(raw),('approval','reports'))
        b=a.exact(a.verify(self.keys['operator'],'r2-approval',req['approval']),('config','tx','cost','resource','effect','issued','expires'))
        a.require(b['config']==self.pin,'approval configuration'); a.token(b['tx']); a.token(b['resource']); a.token(b['effect']); a.num(b['cost'],1,1000000)
        i=a.num(b['issued']); e=a.num(b['expires']); a.require(0<e-i<=a.MAX_WINDOW,'approval window')
        normalized=a.encode(req); a.require(len(normalized)<=a.MAX_PACKET,'normalized limit')
        return normalized,b['tx']
    def _history(self,db):
        rows=db.execute('SELECT seq,tx,request,receipt FROM accepted ORDER BY seq').fetchall()
        result=oracle.audit(self.cfg,self.pin,db.execute('SELECT pin FROM meta').fetchall(),rows)
        cp=dict(config=self.pin,seq=result['records'],head=result['head'])
        pending=db.execute('SELECT slot,request FROM pending').fetchall()
        a.require(len(pending)<=1,'invalid pending count')
        if pending:
            slot,raw=pending[0]; normalized,tx=self._request(raw)
            a.require(slot==1 and normalized==raw and all(r[1]!=tx for r in rows),'invalid pending record')
            a.require(len(rows)<a.MAX_RECORDS,'capacity')
        return rows,result,cp,pending[0][1] if pending else None
    def snapshot(self):
        """Read-only custody status, not a statement that the candidate store is current."""
        with closing(self._db()) as db:
            db.execute('BEGIN'); _,result,cp,pending=self._history(db)
            return dict(result,checkpoint=cp,pending=a.digest(a.parse(pending)) if pending is not None else None)
    def stage(self,raw):
        """Durably retain exact request before any candidate mutation."""
        raw,tx=self._request(raw)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE'); rows,_,cp,pending=self._history(db)
            a.require(pending is None or pending==raw,'pending conflict')
            if pending is not None: return {'status':'PENDING','request':a.digest(a.parse(raw))}
            self.candidate.snapshot(cp)
            for _,old_tx,saved,receipt in rows:
                if old_tx==tx:
                    a.require(saved==raw,'transaction conflict')
                    return {'status':'HISTORICAL','receipt':a.parse(receipt)}
            a.require(len(rows)<a.MAX_RECORDS,'capacity')
            db.execute('INSERT INTO pending VALUES(1,?)',(raw,)); db.commit()
            return {'status':'PENDING','request':a.digest(a.parse(raw))}
    def _finish(self,raw,allow_submit,hook=None):
        raw,tx=self._request(raw)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE'); rows,_,cp,pending=self._history(db)
            # No caller-controlled pin or alternate fallback on integrity exceptions.
            a.require(pending==raw,'exact pending required')
            if hook: hook('before_candidate')
            if allow_submit:
                # Explicit submission only if the candidate is at the retained head.
                self.candidate.snapshot(cp)
                receipt=self.candidate.submit(raw,cp)
            else:
                # Recovery never submits, even if there is no candidate row.
                receipt=self.candidate.recover(raw,cp)
            if hook: hook('after_candidate')
            rr=a.encode(receipt); a.require(len(rr)<=a.MAX_PACKET,'receipt bound')
            proposed=(cp['seq']+1,tx,raw,rr)
            result=oracle.audit(self.cfg,self.pin,[(self.pin,)],rows+[proposed])
            new_cp=dict(config=self.pin,seq=result['records'],head=result['head'])
            a.require(new_cp['head']==a.digest(receipt),'receipt head')
            self.candidate.snapshot(new_cp)
            db.execute('INSERT INTO accepted VALUES(?,?,?,?)',proposed)
            db.execute('DELETE FROM pending WHERE slot=1')
            self._history(db)
            if hook: hook('before_custody_commit')
            db.commit()
            if hook: hook('after_custody_commit')
            return receipt
    def commit(self,raw): return self._finish(raw,True)
    def recover(self,raw): return self._finish(raw,False)
    def receipt(self,raw):
        """Historical lookup only; does not contact or mutate candidate."""
        raw,tx=self._request(raw)
        with closing(self._db()) as db:
            db.execute('BEGIN'); rows,_,_,_=self._history(db)
            for _,old_tx,saved,rr in rows:
                if old_tx==tx:
                    a.require(saved==raw,'transaction conflict'); return a.parse(rr)
            raise a.Block('receipt absent')
