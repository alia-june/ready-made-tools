"""v0.15 independent journal anchor. Reference mock effects only.
No automatic repair, branch resumption, real effects or host-wide confinement.
"""
import os, secrets, threading, time
from contextlib import closing
from pathlib import Path
from kernel import canonical, digest, integer, Rejected
from verification import same, schema, load, Verifier
from trust_service import signed, verified, hexid
from witnessed import WitnessedJournal, ENTRY, entry_hash, MAX_ENTRY, MAX_JOURNAL, MAX_REVISIONS
from online import key_for, roles_for
from anchored import public_key
from domains import serve, exchange, trusted_config
from isolated import LIMIT

ANCHOR=b'ac-external-anchor-v1\0'

class PublicOnly:
    def __init__(self,key): self.public=key
    def public_key(self): return self.public

class ExternalAnchor(WitnessedJournal):
    """Uses inherited semantic replay, but possesses only the journal public key.
    Anchor owns a second copy of all accepted entries. No reset endpoint.
    """
    def __init__(self,path,anchor_key,journal_public,gate_public,verifier,genesis_pin,clock=time.time_ns):
        super().__init__(path,PublicOnly(journal_public),gate_public,verifier,clock)
        self.anchor_key=anchor_key; self.genesis_pin=hexid(genesis_pin)
        raw=anchor_key.public_key().public_bytes_raw()
        if raw in [k.public_bytes_raw() for k in (journal_public,gate_public,verifier.key,verifier.admin,*verifier.keys.values())]: raise Rejected('anchor key reuse')
        self.anchor_id=digest('external-anchor-context-v1',dict(context=self.context,genesis=self.genesis_pin,journal=journal_public.public_bytes_raw().hex(),anchor=raw.hex()))
    @classmethod
    def provision(cls,path,anchor_key,journal_public,gate_public,verifier,genesis_pin,genesis_entry,**kw):
        w=cls(path,anchor_key,journal_public,gate_public,verifier,genesis_pin,**kw)
        same(entry_hash(genesis_entry),w.genesis_pin)
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('BEGIN IMMEDIATE'); db.execute('CREATE TABLE entries (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)'); db.execute('INSERT INTO entries VALUES(0,?)',(canonical(genesis_entry),)); w.checked(db); db.commit()
        return w
    def checked(self,db):
        row=db.execute('SELECT envelope FROM entries WHERE seq=0').fetchone()
        if row is None: raise Rejected('missing pinned genesis')
        same(entry_hash(load(row[0])),self.genesis_pin)
        return self.replay(db)
    def handle(self,role,req):
        if type(req) is not dict or len(canonical(req))>LIMIT: raise Rejected('anchor request bound')
        req=load(canonical(req)); op=req.get('op'); schema(req,{'head':'op nonce','append':'op nonce entry','receipt':'op nonce seq head'}.get(op,'')); hexid(req['nonce'])
        if role not in ('journal','supervisor','operator') or (op=='append' and role!='journal'): raise Rejected('anchor role denied')
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state=self.checked(db)
            if op=='append':
                env=req['entry']; raw=canonical(env); b=schema(verified(self.key.public_key(),ENTRY,env),'context seq previous clock op data authorization')
                same(b['context'],self.context); same(b['authorization'],False); same(b['seq'],state['seq']+1); same(b['previous'],state['last'])
                now=integer(self.clock(),0,2**63-1); t=integer(b['clock'],0,2**63-1)
                if not state['clock']<=t<=now: raise Rejected('anchor clock')
                # Check both historical validity and current validity before anchoring.
                self.apply(state,b['op'],b['data'],now)
                total=db.execute('SELECT coalesce(sum(length(envelope)),0) FROM entries').fetchone()[0]
                if len(raw)>MAX_ENTRY or total+len(raw)>MAX_JOURNAL or b['seq']>=MAX_REVISIONS: raise Rejected('anchor capacity')
                db.execute('INSERT INTO entries VALUES(?,?)',(b['seq'],raw)); state=self.checked(db); db.commit()
                selected=state['last']
            elif op=='receipt':
                seq=integer(req['seq'],0,MAX_REVISIONS-1); hexid(req['head']); row=db.execute('SELECT envelope FROM entries WHERE seq=?',(seq,)).fetchone()
                if row is None: raise Rejected('receipt missing')
                selected=entry_hash(load(row[0])); same(selected,req['head'])
            elif op=='head': selected=state['last']
            else: raise Rejected('anchor operation denied')
            return signed(self.anchor_key,ANCHOR,dict(anchor=self.anchor_id,nonce=req['nonce'],request=digest('external-anchor-request-v1',req),seq=state['seq'],head=state['last'],selected=selected,effects=len(state['effects']),authorization=False))

class AnchorClient:
    def __init__(self,key,anchor_id,transport): self.key=key; self.anchor_id=hexid(anchor_id); self.transport=transport
    def call(self,op,**kw):
        req=dict(op=op,nonce=secrets.token_hex(32),**kw)
        if len(canonical(req))>LIMIT: raise Rejected('anchor IPC bound')
        try:
            env=self.transport(req); b=schema(verified(self.key,ANCHOR,env),'anchor nonce request seq head selected effects authorization'); same(b['anchor'],self.anchor_id); same(b['nonce'],req['nonce']); same(b['request'],digest('external-anchor-request-v1',req)); same(b['authorization'],False); integer(b['seq'],0,MAX_REVISIONS-1); integer(b['effects'],0,MAX_REVISIONS-1); hexid(b['head']); hexid(b['selected'])
            if op=='append': same(b['selected'],entry_hash(kw['entry'])); same(b['head'],b['selected']); same(b['seq'],kw['entry']['body']['seq'])
            elif op=='receipt': same(b['selected'],kw['head'])
            else: same(b['selected'],b['head'])
            return env
        except Exception as e: raise Rejected('anchor unavailable or invalid') from e

def remote(path,uid,key,anchor_id):
    def transport(req):
        env=exchange(path,uid,req)
        if env.get('ok') is not True: raise Rejected('anchor rejected')
        return env['result']
    return AnchorClient(key,anchor_id,transport)

class AnchoredJournal:
    """Single service instance coordinates local journal and anchor.
    Local writes are candidates; only anchored history establishes v0.15 mock effects.
    Interrupted local/anchor transitions quarantine; no automatic catch-up.
    """
    def __init__(self,journal,anchor): self.journal=journal; self.anchor=anchor; self.lock=threading.RLock()
    def handle(self,role,req):
        with self.lock:
            if role not in ('gate','operator','supervisor'): raise Rejected('journal role denied')
            if type(req) is not dict or len(canonical(req))>LIMIT: raise Rejected('request bound')
            # Require exact equality, not merely a valid retained prefix.
            local=self.journal.handle('supervisor',dict(op='head')); remote_head=self.anchor.call('head')['body']; same(local['seq'],remote_head['seq']); same(local['head'],remote_head['head'])
            if req.get('op')=='head': schema(req,'op'); return dict(local=local,anchor=remote_head)
            # Check a conservative envelope overhead before writing. Exact response bounds are checked after commit.
            if len(canonical(req))>LIMIT-2048: raise Rejected('candidate IPC preflight')
            entry=self.journal.handle(role,req); receipt=self.anchor.call('append',entry=entry); return dict(entry=entry,anchor=receipt)

def service(mode,cfg):
    key=key_for(cfg); v=Verifier(cfg['config'],cfg['genesis'],cfg['judgment_public']); gate=public_key(cfg['gate_public'])
    if mode=='anchor':
        roles=roles_for(cfg,('journal','operator','supervisor')); obj=ExternalAnchor(cfg['state'],key,public_key(cfg['journal_public']),gate,v,cfg['genesis_pin'])
        with closing(obj.db()) as db: obj.checked(db)
    elif mode=='journal':
        roles=roles_for(cfg,('gate','operator','supervisor','anchor')); roles.pop(cfg['anchor_uid']); j=WitnessedJournal(cfg['state'],key,gate,v)
        obj=AnchoredJournal(j,remote(cfg['anchor_socket'],cfg['anchor_uid'],public_key(cfg['anchor_public']),cfg['anchor_id']))
    else: raise Rejected('service mode')
    serve(cfg['socket'],set(roles),lambda uid,req:obj.handle(roles[uid],req))

if __name__=='__main__':
    import sys
    service(sys.argv[1],trusted_config(sys.argv[2]))
