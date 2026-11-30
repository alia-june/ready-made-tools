"""v0.18: one provisioned successor authority, mock records only.
No OS service, global uniqueness across authorities, or actual legacy writer revocation.
"""
import os, sqlite3, time
from pathlib import Path
from contextlib import closing
from types import SimpleNamespace
from kernel import canonical, digest, integer, Rejected
from verification import schema, same, load, Verifier, public_key, MAX_BUNDLE
from trust_service import signed, verified, hexid
from epoch import EpochRegistry, source_summary, pub, command_window, RECORD, ZERO, MAX_HISTORY

SELECT=b'ac-fenced-select-v1\0'
RECEIPT=b'ac-fenced-receipt-v1\0'

class SuccessorAuthority:
    def __init__(self,path,key,anchor,journal,pin,clock=time.time_ns,fault=None):
        self.path=Path(path).resolve(); self.key=key; self.anchor=anchor; self.journal=journal
        self.pin=load(canonical(pin)); self.clock=clock; self.fault=fault
        k=pub(key.public_key())
        if k in [pub(x) for x in (anchor.v.key,anchor.v.admin,anchor.key.public_key(),anchor.gate,anchor.anchor_key.public_key(),*anchor.v.keys.values())]: raise Rejected('authority key reuse')
        self.identity=digest('fenced-authority-v1',dict(source=self.pin,key=k))
    def now(self): return integer(self.clock(),0,2**63-1)
    def db(self): return sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
    @staticmethod
    def tables(db):
        db.execute('CREATE TABLE selection (id INTEGER PRIMARY KEY CHECK(id=1), data BLOB NOT NULL)')
        db.execute('CREATE TABLE records (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)')
        db.execute('CREATE TABLE receipts (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)')
    @classmethod
    def provision(cls,path,key,anchor,journal,pin,**kw):
        s=cls(path,key,anchor,journal,pin,**kw)
        with source_summary(anchor,journal,pin,s.now()):
            fd=os.open(s.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
            with closing(s.db()) as db:
                db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); s.tables(db); db.commit()
        return s
    def descriptor(self,registry):
        return dict(config=registry.v.config,genesis=registry.v.genesis,judgment=pub(registry.v.key),registry=pub(registry.key.public_key()))
    def model(self,desc):
        schema(desc,'config genesis judgment registry'); v=Verifier(desc['config'],desc['genesis'],desc['judgment']); rk=public_key(desc['registry'])
        if pub(self.key.public_key()) in (desc['registry'],desc['judgment']): raise Rejected('authority key reuse')
        return EpochRegistry(self.path,SimpleNamespace(public_key=lambda:rk),self.anchor,self.journal,self.pin,v,clock=self.clock)
    def selection_body(self,desc,genesis,issued,expires):
        return dict(authority=self.identity,source=self.pin,descriptor=digest('fenced-descriptor-v1',desc),genesis=digest('epoch-record-v1',genesis),decision='SELECT_EXCLUSIVE_MOCK_SUCCESSOR',issued=issued,expires=expires)
    def selection_check(self,desc,genesis,cmd,summary,now):
        m=self.model(desc); b=schema(verified(self.anchor.v.admin,SELECT,cmd),'authority source descriptor genesis decision issued expires')
        same(b,self.selection_body(desc,genesis,b['issued'],b['expires'])); command_window(b,now,summary['source_clock'])
        g=schema(verified(m.key.public_key(),RECORD,genesis),'context seq previous clock summary command successor authorization')
        same(g['context'],m.context); same(g['seq'],0); same(g['previous'],ZERO); same(g['summary'],summary); same(g['successor'],m.v.identity); same(g['authorization'],False)
        if not g['clock']<=now: raise Rejected('future genesis')
        m.validate_transition(summary,g['command'],g['clock']); m.validate_transition(summary,g['command'],now)
        return m,digest('fenced-token-v1',cmd)
    def receipt_body(self,fence,record,prev,now):
        return dict(authority=self.identity,fence=fence,seq=record['body']['seq'],record=digest('epoch-record-v1',record),previous=prev,accepted=now,kind='SUCCESSOR_SELECTED' if record['body']['seq']==0 else 'PROTECTED_MOCK_RECORD',authorization=False)
    def replay(self,db,summary):
        counts=[db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('selection','records','receipts')]
        size=sum(db.execute('SELECT coalesce(sum(length('+col+')),0) FROM '+t).fetchone()[0] for t,col in [('selection','data'),('records','envelope'),('receipts','envelope')])
        if size>MAX_HISTORY or counts[1]>1001: raise Rejected('authority capacity')
        if counts==[0,0,0]: return dict(head=ZERO,seq=-1,fence=None,clock=summary['source_clock'],authorization=False),None
        if counts[0]!=1 or not 1<=counts[1]==counts[2]: raise Rejected('authority history shape')
        selection=schema(load(db.execute('SELECT data FROM selection WHERE id=1').fetchone()[0]),'descriptor command')
        records=[]; receipts=[]
        for i,(seq,raw) in enumerate(db.execute('SELECT seq,envelope FROM records ORDER BY seq')):
            same(seq,i); records.append(load(raw))
        for i,(seq,raw) in enumerate(db.execute('SELECT seq,envelope FROM receipts ORDER BY seq')):
            same(seq,i); receipts.append(load(raw))
        first=verified(self.key.public_key(),RECEIPT,receipts[0]); now=integer(first['accepted'],0,2**63-1)
        m,fence=self.selection_check(selection['descriptor'],records[0],selection['command'],summary,now)
        state,_,_=m.replay(db,summary) # reconstruct original registry history
        prev=ZERO; floor=summary['source_clock']; prior=m.v.genesis; tx=set(summary['transactions']); ch=set(summary['challenges'])
        for i,(record,receipt) in enumerate(zip(records,receipts)):
            r=schema(verified(self.key.public_key(),RECEIPT,receipt),'authority fence seq record previous accepted kind authorization')
            now=integer(r['accepted'],0,2**63-1); same(r,self.receipt_body(fence,record,prev,now))
            b=record['body']; same(b['seq'],i)
            if now<max(floor,b['clock']): raise Rejected('authority clock rollback')
            if i:
                # Independently re-evaluate at authority acceptance, not just the registry time.
                prior=m.evaluate(summary,prior,b['previous'],records[i-1]['body'],b['bundle'],b['command'],now,tx,ch)
            prev=digest('fenced-receipt-v1',receipt); floor=now
        same(prior,state['judgment'])
        return dict(head=prev,seq=state['seq'],fence=fence,clock=floor,authorization=False),m
    def head(self):
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(self.db()) as db:
            db.execute('BEGIN'); return self.replay(db,summary)[0]
    def select(self,desc,genesis,cmd,expected_head):
        same(expected_head,ZERO); desc=load(canonical(desc)); genesis=load(canonical(genesis)); cmd=load(canonical(cmd))
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state,_=self.replay(db,summary); same(state['head'],ZERO)
            now=self.now(); _,fence=self.selection_check(desc,genesis,cmd,summary,now)
            end=self.now(); self.selection_check(desc,genesis,cmd,summary,end)
            if end<now: raise Rejected('clock rollback')
            receipt=signed(self.key,RECEIPT,self.receipt_body(fence,genesis,ZERO,end))
            db.execute('INSERT INTO selection VALUES(1,?)',(canonical(dict(descriptor=desc,command=cmd)),)); self.insert(db,genesis,receipt); self.replay(db,summary)
            if not end<=self.now()<min(cmd['body']['expires'],genesis['body']['command']['body']['expires']): raise Rejected('expired during final selection verification')
            self.finish(db); return receipt
    def insert(self,db,record,receipt):
        seq=record['body']['seq']; db.execute('INSERT INTO records VALUES(?,?)',(seq,canonical(record))); db.execute('INSERT INTO receipts VALUES(?,?)',(seq,canonical(receipt)))
    def finish(self,db):
        if self.fault: self.fault('before_commit')
        db.commit()
        if self.fault: self.fault('after_commit')
    def accept(self,record,fence,expected_head):
        record=load(canonical(record)); hexid(fence); hexid(expected_head)
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state,m=self.replay(db,summary)
            if m is None: raise Rejected('no selected successor')
            same(state['head'],expected_head); same(state['fence'],fence)
            b=schema(verified(m.key.public_key(),RECORD,record),'context seq previous clock bundle command authorization'); same(b['context'],m.context); same(b['seq'],state['seq']+1)
            now=self.now(); receipt=signed(self.key,RECEIPT,self.receipt_body(fence,record,state['head'],now)); self.insert(db,record,receipt); self.replay(db,summary)
            end=self.now()
            if not now<=end<min(b['command']['body']['expires'],b['bundle']['events'][-1]['evidence']['approval']['body']['expires']): raise Rejected('expired during verification')
            # retain actual final observed acceptance time and revalidate the resulting history
            receipt=signed(self.key,RECEIPT,self.receipt_body(fence,record,state['head'],end)); db.execute('UPDATE receipts SET envelope=? WHERE seq=?',(canonical(receipt),b['seq'])); self.replay(db,summary)
            if not end<=self.now()<min(b['command']['body']['expires'],b['bundle']['events'][-1]['evidence']['approval']['body']['expires']): raise Rejected('expired during final verification')
            self.finish(db); return receipt
    def export(self):
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(self.db()) as db:
            db.execute('BEGIN'); self.replay(db,summary)
            s=db.execute('SELECT data FROM selection').fetchone()
            return dict(selection=load(s[0]) if s else None,records=[load(x[0]) for x in db.execute('SELECT envelope FROM records ORDER BY seq')],receipts=[load(x[0]) for x in db.execute('SELECT envelope FROM receipts ORDER BY seq')])
    def verify_export(self,export,expected_head):
        """Public-key-only adapter supported; source evidence still needed."""
        hexid(expected_head); export=schema(load(canonical(export)),'selection records receipts')
        if type(export['records']) is not list or type(export['receipts']) is not list or len(export['records'])!=len(export['receipts']): raise Rejected('export shape')
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(sqlite3.connect(':memory:')) as db:
            self.tables(db)
            if export['selection'] is not None: db.execute('INSERT INTO selection VALUES(1,?)',(canonical(export['selection']),))
            for i,(r,t) in enumerate(zip(export['records'],export['receipts'])):
                db.execute('INSERT INTO records VALUES(?,?)',(i,canonical(r))); db.execute('INSERT INTO receipts VALUES(?,?)',(i,canonical(t)))
            state,_=self.replay(db,summary); same(state['head'],expected_head); return state
