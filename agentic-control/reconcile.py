"""v0.16 signed, one-entry forward reconciliation. Mock only.
All anchor advances require an additional Operator signature. No reset or truncation.
Reference role arguments are not OS-authenticated; deploy only via a trusted adapter.
"""
import copy, os, secrets, threading
from contextlib import closing
from kernel import canonical, digest, integer, Rejected
from verification import schema, same, load
from trust_service import signed, verified, hexid
from external_anchor import ExternalAnchor, ANCHOR
from witnessed import ENTRY, entry_hash, MAX_ENTRY, MAX_JOURNAL, MAX_REVISIONS
from recovery import WINDOW
from isolated import LIMIT

RECONCILE=b'ac-v16-reconcile-v1\0'
REPLY=b'ac-v16-reply-v1\0'

class ReconciliationAnchor(ExternalAnchor):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.anchor_id=digest('v16-anchor-context-v1',self.anchor_id)
    @classmethod
    def provision(cls,path,anchor_key,journal_public,gate_public,verifier,genesis_pin,genesis_entry,**kw):
        w=cls(path,anchor_key,journal_public,gate_public,verifier,genesis_pin,**kw)
        same(entry_hash(genesis_entry),w.genesis_pin)
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE entries (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)')
            db.execute('CREATE TABLE approvals (seq INTEGER PRIMARY KEY, command BLOB NOT NULL, receipt BLOB NOT NULL)')
            db.execute('INSERT INTO entries VALUES(0,?)',(canonical(genesis_entry),)); w.checked(db); db.commit()
        return w
    def command(self,env,entry,now):
        b=schema(verified(self.v.admin,RECONCILE,env),'anchor previous entry seq issued expires decision')
        e=entry['body']; start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
        same(b,dict(anchor=self.anchor_id,previous=e['previous'],entry=entry_hash(entry),seq=e['seq'],issued=start,expires=end,decision='ANCHOR_EXACT_ENTRY'))
        if not e['clock']<=start<=now<end or end-start>WINDOW: raise Rejected('reconciliation window')
    def checked(self,db):
        state=super().checked(db)
        times={}
        rows=db.execute('SELECT a.seq,a.command,a.receipt,e.envelope FROM approvals a LEFT JOIN entries e ON a.seq=e.seq ORDER BY a.seq')
        last_time=0; count=0
        for seq,cmd,receipt,raw in rows:
            count+=1; same(seq,count)
            if raw is None: raise Rejected('orphan approval')
            entry=load(raw); command=load(cmd); r=schema(verified(self.anchor_key.public_key(),REPLY,load(receipt)),'anchor seq head command accepted authorization')
            t=integer(r['accepted'],0,2**63-1)
            if t<last_time: raise Rejected('receipt clock rollback')
            same(r,dict(anchor=self.anchor_id,seq=seq,head=entry_hash(entry),command=digest('v16-command-v1',command),accepted=t,authorization=False))
            self.command(command,entry,t); last_time=t; times[seq]=t
        same(count,state['seq'])
        # Historical acceptance must itself be valid at the recorded anchor time.
        # Replay actual journal state at its original time, validating a copy at acceptance.
        shadow=copy.copy(self); original=self.apply
        def apply_at_both(prior,op,data,when):
            original(copy.deepcopy(prior),op,data,times[prior['seq']+1])
            original(prior,op,data,when)
        shadow.apply=apply_at_both
        ExternalAnchor.checked(shadow,db)
        state['accepted']=last_time
        return state
    def handle(self,role,req):
        if type(req) is not dict or len(canonical(req))>LIMIT: raise Rejected('request bound')
        req=load(canonical(req)); op=req.get('op')
        schema(req,{'head':'op nonce','advance':'op nonce entry command','receipt':'op nonce seq head'}.get(op,'')); hexid(req['nonce'])
        if role not in ('journal','operator','supervisor') or (op=='advance' and role!='operator'): raise Rejected('role denied')
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state=self.checked(db); receipt=None
            if op=='advance':
                entry=req['entry']; raw=canonical(entry); e=schema(verified(self.key.public_key(),ENTRY,entry),'context seq previous clock op data authorization')
                same(e['context'],self.context); same(e['authorization'],False); same(e['seq'],state['seq']+1); same(e['previous'],state['last'])
                now=integer(self.clock(),0,2**63-1)
                if not max(state['clock'],state['accepted'])<=now or not state['clock']<=e['clock']<=now: raise Rejected('clock')
                self.command(req['command'],entry,now)
                # Revalidate at current time: a recovery command cannot revive expired work.
                self.apply(state,e['op'],e['data'],now)
                total=db.execute('SELECT coalesce(sum(length(envelope)),0) FROM entries').fetchone()[0]
                if len(raw)>MAX_ENTRY or total+len(raw)>MAX_JOURNAL or e['seq']>=MAX_REVISIONS: raise Rejected('capacity')
                receipt=signed(self.anchor_key,REPLY,dict(anchor=self.anchor_id,seq=e['seq'],head=entry_hash(entry),command=digest('v16-command-v1',req['command']),accepted=now,authorization=False))
                db.execute('INSERT INTO entries VALUES(?,?)',(e['seq'],raw)); db.execute('INSERT INTO approvals VALUES(?,?,?)',(e['seq'],canonical(req['command']),canonical(receipt)))
                state=self.checked(db); db.commit()
            elif op=='receipt':
                seq=integer(req['seq'],1,MAX_REVISIONS-1); hexid(req['head']); row=db.execute('SELECT receipt FROM approvals WHERE seq=?',(seq,)).fetchone()
                if row is None: raise Rejected('receipt absent')
                receipt=load(row[0]); same(receipt['body']['head'],req['head'])
            elif op!='head': raise Rejected('operation denied')
            return signed(self.anchor_key,ANCHOR,dict(anchor=self.anchor_id,nonce=req['nonce'],request=digest('v16-request-v1',req),seq=state['seq'],head=state['last'],effects=len(state['effects']),receipt=receipt,authorization=False))

class ReconciliationClient:
    def __init__(self,key,anchor_id,transport): self.key=key; self.anchor_id=hexid(anchor_id); self.transport=transport
    def call(self,op,**kw):
        req=dict(op=op,nonce=secrets.token_hex(32),**kw)
        if len(canonical(req))>LIMIT: raise Rejected('IPC bound')
        try:
            b=schema(verified(self.key,ANCHOR,self.transport(req)),'anchor nonce request seq head effects receipt authorization')
            same(b['anchor'],self.anchor_id); same(b['nonce'],req['nonce']); same(b['request'],digest('v16-request-v1',req)); same(b['authorization'],False)
            integer(b['seq'],0,MAX_REVISIONS-1); hexid(b['head']); integer(b['effects'],0,MAX_REVISIONS-1)
            if op in ('advance','receipt'):
                r=schema(verified(self.key,REPLY,b['receipt']),'anchor seq head command accepted authorization'); same(r['anchor'],self.anchor_id); same(r['authorization'],False); hexid(r['command']); integer(r['accepted'],0,2**63-1)
                if op=='advance':
                    same(r['seq'],kw['entry']['body']['seq']); same(r['head'],entry_hash(kw['entry'])); same(r['command'],digest('v16-command-v1',kw['command'])); same(b['head'],r['head']); same(b['seq'],r['seq'])
                else: same(r['seq'],kw['seq']); same(r['head'],kw['head'])
            else: same(b['receipt'],None)
            return b
        except Exception as exc: raise Rejected('invalid or unavailable anchor') from exc

class ReconciliationJournal:
    """One local candidate at a time. Only anchor receipts count as effects."""
    def __init__(self,journal,client): self.journal=journal; self.client=client; self.lock=threading.RLock()
    def status(self):
        local=self.journal.handle('supervisor',dict(op='head')); remote=self.client.call('head')
        if local['seq']==remote['seq'] and local['head']==remote['head']: mode='ALIGNED'
        elif local['seq']==remote['seq']+1:
            with closing(self.journal.db()) as db:
                db.execute('BEGIN'); state=self.journal.replay(db); same(state['last'],local['head']); row=db.execute('SELECT envelope FROM entries WHERE seq=?',(remote['seq'],)).fetchone()
                mode='LOCAL_ONE_AHEAD' if row and entry_hash(load(row[0]))==remote['head'] else 'QUARANTINED'
        else: mode='QUARANTINED'
        return dict(mode=mode,local=local,anchor=remote)
    def propose(self,role,req):
        with self.lock:
            if self.status()['mode']!='ALIGNED': raise Rejected('continuity not established')
            if len(canonical(req))>LIMIT-4096: raise Rejected('candidate bound')
            return self.journal.handle(role,req)
    def candidate(self):
        with self.lock:
            s=self.status()
            if s['mode']!='LOCAL_ONE_AHEAD': raise Rejected('no exact candidate')
            with closing(self.journal.db()) as db:
                db.execute('BEGIN'); state=self.journal.replay(db); same(state['last'],s['local']['head']); row=db.execute('SELECT envelope FROM entries WHERE seq=?',(s['local']['seq'],)).fetchone(); return load(row[0])
