"""v0.17 single successor epoch, bounded reference mock effects only.
Requires trusted exact source pin and source journal/anchor availability. No host-wide
fencing, remote checkpoint service, generic effect execution or automatic reset.
"""
import os, sqlite3, time
from pathlib import Path
from contextlib import closing, contextmanager
from kernel import canonical, digest, integer, Rejected, parse_action
from verification import schema, same, load, Verifier, MAX_BUNDLE
from trust_service import signed, verified, hexid
from recovery import WINDOW
from witnessed import entry_hash
from reconcile import ReconciliationAnchor

TRANSITION=b'ac-epoch-transition-v1\0'
COMMIT=b'ac-epoch-commit-v1\0'
RECORD=b'ac-epoch-record-v1\0'
MAX_IDENTITIES=65536
MAX_HISTORY=32*1024*1024
ZERO='0'*64

def pub(key): return key.public_bytes_raw().hex()

def command_window(body,now,floor):
    issued=integer(body['issued'],0,2**63-1); expires=integer(body['expires'],0,2**63-1)
    if not floor<=issued<=now<expires or expires-issued>WINDOW: raise Rejected('epoch authorization window')

def remember_bundle(bundle,txs,challenges,costs):
    for e in bundle['events']:
        b=e['receipt']['body']; tx=hexid(b['tx']); txs.add(tx)
        cost=parse_action(canonical(b['action'])).cost
        costs[(tx,digest('action-v1',b['action']))]=cost
        for r in e['evidence']['reports']: challenges.add(hexid(r['body']['challenge']))

def source_summary(anchor,journal,pin,now):
    """Trusted host caller, exact externally retained pin, both source stores locked.
    Returns conservative carry-forward for the observed anchored mock-effect history.
    Holds locks until caller exits. Legacy writers can still write afterwards.
    """
    return _source_guard(anchor,journal,pin,now)

@contextmanager
def _source_guard(anchor,journal,pin,now):
    if not isinstance(anchor,ReconciliationAnchor): raise Rejected('v16 anchor required')
    schema(pin,'anchor seq head'); same(pin['anchor'],anchor.anchor_id); hexid(pin['head']); integer(pin['seq'],0,4095)
    with closing(anchor.db()) as adb, closing(journal.db()) as jdb:
        adb.execute('BEGIN IMMEDIATE'); jdb.execute('BEGIN IMMEDIATE')
        st=anchor.checked(adb); loc=journal.replay(jdb)
        same(pin,dict(anchor=anchor.anchor_id,seq=st['seq'],head=st['last']))
        same([loc['seq'],loc['last']],[st['seq'],st['last']]); same(journal.context,anchor.context)
        h,m=anchor.inspect(st['snapshot']); now=integer(now,0,2**63-1)
        if now<max(st['clock'],st['accepted'],h['clock']): raise Rejected('source clock rollback')
        if st['pending'] is not None or h['pending'] is not None or m['ticket'] is not None:
            raise Rejected('unresolved source preparation or ticket')
        txs=set(m['retired']); challenges=set(); costs={}; committed=set(); committed_actions=set(); proof=[]
        staged=None
        for seq,raw in adb.execute('SELECT seq,envelope FROM entries ORDER BY seq'):
            e=load(raw); b=e['body']; data=b['data']; op=b['op']
            row=adb.execute('SELECT command,receipt FROM approvals WHERE seq=?',(seq,)).fetchone()
            proof.append([entry_hash(e),None if row is None else digest('epoch-source-acceptance-v1',[load(row[0]),load(row[1])])])
            if op=='stage':
                staged=data; sh,sm=anchor.inspect(data['snapshot'])
                txs.update(sm['retired'])
                for item in (sh['pending'],sm['ticket']):
                    if item is not None: txs.add(hexid(item['tx']))
                if sh['pending'] is not None:
                    t=sh['pending']['tx']; a=sh['pending']['action']; costs[(t,digest('action-v1',a))]=parse_action(canonical(a)).cost
                tr=data['transition']
                if tr['op']=='finalize': remember_bundle(tr['bundle'],txs,challenges,costs)
            elif op=='commit':
                if staged['transition']['op']=='finalize':
                    b=staged['transition']['bundle']['events'][-1]['receipt']['body']; committed.add(b['tx']); committed_actions.add((b['tx'],digest('action-v1',b['action'])))
                staged=None
            elif op=='abort': staged=None
            elif op=='archive': remember_bundle(data['bundle'],txs,challenges,costs)
        if len(txs)+len(challenges)>MAX_IDENTITIES: raise Rejected('identity capacity')
        # Charge all observed uncommitted candidate judgments conservatively, never refund.
        # This is a budget reserve for ambiguity, not a claim that an effect occurred.
        reserve=sum(costs[t] for t in costs.keys()-committed_actions)
        remaining=max(0,h['head']['budget']-reserve)
        summary=dict(source=pin,source_context=anchor.context,source_verifier=anchor.v.identity,
            source_policy_epoch=anchor.v.config['policy']['epoch'],source_budget=h['head']['budget'],
            conservative_reserve=reserve,remaining=remaining,transactions=sorted(txs),challenges=sorted(challenges),
            committed=sorted(committed),archived=sorted(st['archived']),proof=digest('epoch-source-proof-v1',proof),
            source_clock=max(st['clock'],st['accepted'],h['clock']))
        yield summary

def validate_successor(anchor,v,summary):
    old=anchor.v.config; new=v.config; p=old['policy']; q=new['policy']
    # Freeze identity, contract, sentinel manifest and operator. Only restrict policy.
    for k in ('principal','contract','admin','manifest','manifest_pin'): same(new[k],old[k])
    if new['deployment']==old['deployment']: raise Rejected('deployment reuse')
    same(q['epoch'],p['epoch']+1)
    if q['revision']<=p['revision'] or q['max_cost']>p['max_cost']: raise Rejected('policy expansion')
    if not set(map(tuple,q['permits']))<=set(map(tuple,p['permits'])) or not set(map(tuple,p['denies']))<=set(map(tuple,q['denies'])): raise Rejected('policy expansion')
    same(q['required'],p['required'])
    if new['capacity']>summary['remaining'] or v.genesis['clock']<summary['source_clock']: raise Rejected('carry-forward violation')
    if pub(v.key) in [pub(k) for k in (anchor.v.key,anchor.key.public_key(),anchor.gate,anchor.anchor_key.public_key())]: raise Rejected('previous key reuse')

class EpochRegistry:
    """One independently provisioned reference registry. All effects are records only.
    Pin supplied by trusted provisioner, not by requesting agent. No OS identity binding.
    """
    def __init__(self,path,key,anchor,journal,pin,successor,clock=time.time_ns,fault=None):
        self.path=Path(path).resolve(); self.key=key; self.anchor=anchor; self.journal=journal
        self.pin=load(canonical(pin)); self.v=successor; self.clock=clock; self.fault=fault
        if pub(key.public_key()) in [pub(k) for k in (anchor.v.key,anchor.key.public_key(),anchor.gate,anchor.anchor_key.public_key(),successor.key,successor.admin,*successor.keys.values())]: raise Rejected('registry key reuse')
        self.context=digest('epoch-registry-v1',dict(pin=self.pin,successor=successor.identity,key=pub(key.public_key())))
    def now(self): return integer(self.clock(),0,2**63-1)
    def db(self):
        return sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
    def transition_body(self,summary,issued,expires):
        return dict(context=self.context,source=self.pin,summary=digest('epoch-carry-forward-v1',summary),successor=self.v.identity,epoch=self.v.config['policy']['epoch'],decision='CONTINUE_MOCK_ONLY',issued=issued,expires=expires)
    def validate_transition(self,summary,cmd,now):
        validate_successor(self.anchor,self.v,summary)
        b=schema(verified(self.v.admin,TRANSITION,cmd),'context source summary successor epoch decision issued expires')
        same(b,self.transition_body(summary,b['issued'],b['expires']))
        command_window(b,now,max(summary['source_clock'],self.v.genesis['clock']))
    @classmethod
    def provision(cls,path,key,anchor,journal,pin,successor,command,**kw):
        s=cls(path,key,anchor,journal,pin,successor,**kw); now=s.now()
        with source_summary(anchor,journal,pin,now) as summary:
            now=s.now(); s.validate_transition(summary,command,now)
            fd=os.open(s.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
            with closing(s.db()) as db:
                db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE')
                db.execute('CREATE TABLE records (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)')
                env=signed(key,RECORD,dict(context=s.context,seq=0,previous=ZERO,clock=now,summary=summary,command=command,successor=successor.identity,authorization=False))
                db.execute('INSERT INTO records VALUES(0,?)',(canonical(env),)); db.commit()
        return s
    def commit_body(self,head,bundle,issued,expires):
        return dict(context=self.context,previous=head,history=digest('epoch-candidate-v1',bundle),decision='RECORD_MOCK_EFFECT',issued=issued,expires=expires)
    def evaluate(self,summary,prior,env,body,bundle,command,now,seen_tx,seen_ch):
        heads=self.v.replay(canonical(bundle)); n=prior['seq']
        if len(heads)!=n+2: raise Rejected('exact history extension required')
        same(heads[n],prior)
        e=bundle['events'][-1]; tx=hexid(e['receipt']['body']['tx']); cs={hexid(r['body']['challenge']) for r in e['evidence']['reports']}
        if tx in seen_tx or cs&seen_ch: raise Rejected('cross-epoch identity replay')
        if len(seen_tx)+len(seen_ch)+1+len(cs)>MAX_IDENTITIES: raise Rejected('identity capacity')
        b=schema(verified(self.v.admin,COMMIT,command),'context previous history decision issued expires')
        same(b,self.commit_body(env,bundle,b['issued'],b['expires'])); command_window(b,now,max(prior['clock'],body['clock']))
        if not body['clock']<=e['evidence']['snapshot']['now']<=heads[-1]['clock']<=now<e['evidence']['approval']['body']['expires']: raise Rejected('candidate acceptance window')
        seen_tx.add(tx); seen_ch.update(cs)
        return heads[-1]
    def replay(self,db,summary):
        count,size=db.execute('SELECT count(*),coalesce(sum(length(envelope)),0) FROM records').fetchone()
        if not 1<=count<=1001 or size>MAX_HISTORY: raise Rejected('registry capacity')
        prior=self.v.genesis; prev=ZERO; last=None; tx=set(summary['transactions']); ch=set(summary['challenges'])
        for i,(seq,raw) in enumerate(db.execute('SELECT seq,envelope FROM records ORDER BY seq')):
            env=load(raw); b=verified(self.key.public_key(),RECORD,env); same(b['context'],self.context); same(b['seq'],i); same(seq,i); same(b['previous'],prev); same(b['authorization'],False)
            now=integer(b['clock'],0,2**63-1)
            if i==0:
                schema(b,'context seq previous clock summary command successor authorization'); same(b['summary'],summary); same(b['successor'],self.v.identity); self.validate_transition(summary,b['command'],now)
            else:
                schema(b,'context seq previous clock bundle command authorization'); prior=self.evaluate(summary,prior,prev,last,b['bundle'],b['command'],now,tx,ch)
            prev=digest('epoch-record-v1',env); last=b
        return dict(seq=count-1,head=prev,judgment=prior,clock=last['clock'],authorization=False),tx,ch
    def head(self):
        with source_summary(self.anchor,self.journal,self.pin,self.now()) as summary, closing(self.db()) as db:
            db.execute('BEGIN'); return self.replay(db,summary)[0]
    def accept(self,bundle,command,expected_head):
        # Caller must obtain expected_head from independent retention, not this registry alone.
        hexid(expected_head); bundle=load(canonical(bundle)); command=load(canonical(command)); now=self.now()
        with source_summary(self.anchor,self.journal,self.pin,now) as summary, closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state,tx,ch=self.replay(db,summary); same(state['head'],expected_head)
            now=self.now()
            if now<state['clock']: raise Rejected('registry clock rollback')
            self.evaluate(summary,state['judgment'],state['head'],state,bundle,command,now,tx,ch)
            accepted=self.now()
            if not now<=accepted<min(command['body']['expires'],bundle['events'][-1]['evidence']['approval']['body']['expires']): raise Rejected('expired during verification')
            now=accepted
            env=signed(self.key,RECORD,dict(context=self.context,seq=state['seq']+1,previous=state['head'],clock=now,bundle=bundle,command=command,authorization=False)); raw=canonical(env)
            total=db.execute('SELECT coalesce(sum(length(envelope)),0) FROM records').fetchone()[0]
            if len(raw)>MAX_BUNDLE or total+len(raw)>MAX_HISTORY or state['seq']>=1000: raise Rejected('registry capacity')
            db.execute('INSERT INTO records VALUES(?,?)',(state['seq']+1,raw))
            if self.fault: self.fault('before_commit')
            db.commit()
            if self.fault: self.fault('after_commit')
            return env
