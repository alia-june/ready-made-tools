"""v0.14 experimental witness-owned transition journal. No external effects.
Gate proposals are never commitments. Every commit/abort/archive is Operator signed.
No migration, local gate synchronization or judgment branch repair is implied.
"""
import copy, os, sqlite3, time
from contextlib import closing
from pathlib import Path
from online import OnlineWitness, snap_hash, clone, MAX_REVISIONS
from recovery import WINDOW
from verification import schema, same, load
from kernel import canonical, digest, integer, Rejected
from trust_service import signed, verified, hexid

ENTRY=b'ac-witnessed-journal-v1\0'
DECISION=b'ac-witnessed-decision-v1\0'
MAX_ENTRY=2*1024*1024
MAX_JOURNAL=32*1024*1024
ZERO='0'*64

def entry_hash(env): return digest('witnessed-entry-v1',env)
def proposal_hash(p): return digest('witnessed-proposal-v1',p)

class WitnessedJournal(OnlineWitness):
    def __init__(self,path,key,gate_public,verifier,clock=time.time_ns,fault=None):
        super().__init__(path,key,gate_public,verifier,clock); self.fault=fault
    @classmethod
    def create(cls,path,key,gate_public,verifier,snapshot,**kw):
        w=cls(path,key,gate_public,verifier,**kw)
        h,m=w.inspect(snapshot)
        same(h,dict(context=w.context,head=verifier.genesis,pending=None,clock=h['clock'],last=ZERO,history=digest('continuity-history-v1',dict(head=verifier.genesis,events=[]))))
        same(m,dict(context=w.context,revision=0,previous=ZERO,state=m['state'],ticket=None,retired={}))
        now=integer(w.clock(),0,2**63-1)
        if not verifier.genesis['clock']<=h['clock']<=now: raise Rejected('genesis clock')
        fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('CREATE TABLE entries (seq INTEGER PRIMARY KEY, envelope BLOB NOT NULL)')
            env=w.envelope(0,ZERO,now,'genesis',snapshot); db.execute('INSERT INTO entries VALUES(0,?)',(canonical(env),))
        return w
    def envelope(self,seq,previous,now,op,data):
        return signed(self.key,ENTRY,dict(context=self.context,seq=seq,previous=previous,clock=now,op=op,data=data,authorization=False))
    def check_proposed(self,state,p,now):
        schema(p,'id before snapshot transition effect'); hexid(p['id']); same(p['before'],snap_hash(state['snapshot']))
        if p['id'] in state['used']: raise Rejected('proposal replay')
        shadow=copy.copy(self); shadow.clock=lambda:now
        shadow.transition(state['snapshot'],p['snapshot'],p['transition'],p['effect'])
    def decision(self,state,op,subject,env,now):
        b=schema(verified(self.v.admin,DECISION,env),'context head operation subject issued expires')
        start=integer(b['issued'],0,2**63-1); end=integer(b['expires'],0,2**63-1)
        same(b,dict(context=self.context,head=state['last'],operation=op,subject=subject,issued=start,expires=end))
        if not state['clock']<=start<=now<end or end-start>WINDOW: raise Rejected('decision window')
    def apply(self,state,op,data,now):
        if now<state['clock']: raise Rejected('journal clock rollback')
        if op=='stage':
            if state['pending'] is not None: raise Rejected('pending proposal')
            self.check_proposed(state,data,now); state['pending']=clone(data)
        elif op in ('commit','abort'):
            schema(data,'command'); p=state['pending']
            if p is None: raise Rejected('no staged proposal')
            self.decision(state,op,proposal_hash(p),data['command'],now)
            if op=='commit':
                self.check_proposed(state,p,now)
                if p['transition']['op']=='recover':
                    prior=state['snapshot']['state']['body']['pending']; state['retired_pending'][prior['tx']]=clone(prior)
                state['snapshot']=clone(p['snapshot'])
                if p['transition']['op']=='finalize': state['effects'].append(p['snapshot']['state']['body']['head']['last'])
            state['used'].add(p['id']); state['pending']=None
        elif op=='archive':
            schema(data,'bundle command'); bundle=data['bundle']; h,m=self.inspect(state['snapshot']); heads=self.v.replay(canonical(bundle)); n=h['head']['seq']
            if state['pending'] is not None or h['pending'] is not None or len(heads)!=n+2: raise Rejected('branch not eligible')
            same(heads[n],h['head']); ev=bundle['events'][-1]; tx=ev['receipt']['body']['tx']; cmd=m['retired'].get(tx)
            if cmd is None or tx in state['archived'] or tx not in state['retired_pending']: raise Rejected('not a retired branch or already archived')
            prior=state['retired_pending'][tx]; same(ev['receipt']['body']['action'],prior['action']); same(ev['evidence']['approval'],prior['approval'])
            if ev['evidence']['snapshot']['now']<prior['prepared']: raise Rejected('branch predates preparation')
            subject=digest('witnessed-abandoned-branch-v1',bundle); self.decision(state,op,subject,data['command'],now)
            state['archived'][tx]=subject
        else: raise Rejected('unknown journal operation')
    def replay(self,db):
        count,total=db.execute('SELECT count(*),coalesce(sum(length(envelope)),0) FROM entries').fetchone()
        if not 1<=count<=MAX_REVISIONS or total>MAX_JOURNAL: raise Rejected('journal bounds')
        state=None
        for i,(seq,raw) in enumerate(db.execute('SELECT seq,envelope FROM entries ORDER BY seq')):
            if len(raw)>MAX_ENTRY: raise Rejected('entry bound')
            env=load(raw); b=schema(verified(self.key.public_key(),ENTRY,env),'context seq previous clock op data authorization'); same(b['context'],self.context); same(b['seq'],i); same(seq,i); same(b['authorization'],False); now=integer(b['clock'],0,2**63-1)
            if i==0:
                same(b['op'],'genesis'); same(b['previous'],ZERO); h,m=self.inspect(b['data']); same(h,dict(context=self.context,head=self.v.genesis,pending=None,clock=h['clock'],last=ZERO,history=digest('continuity-history-v1',dict(head=self.v.genesis,events=[])))); same(m,dict(context=self.context,revision=0,previous=ZERO,state=m['state'],ticket=None,retired={}));
                if not self.v.genesis['clock']<=h['clock']<=now: raise Rejected('genesis clock')
                state=dict(snapshot=clone(b['data']),pending=None,used=set(),effects=[],archived={},retired_pending={},last=ZERO,clock=now,seq=0)
            else:
                same(b['previous'],state['last']); self.apply(state,b['op'],b['data'],now)
            state.update(last=entry_hash(env),clock=now,seq=i)
        return state
    def audit(self,expected_seq,expected_head):
        """Compare a separately retained exact prefix anchor, without advancing it."""
        integer(expected_seq,0,MAX_REVISIONS-1); hexid(expected_head)
        with closing(self.db()) as db:
            db.execute('BEGIN'); state=self.replay(db)
            row=db.execute('SELECT envelope FROM entries WHERE seq=?',(expected_seq,)).fetchone()
            if row is None: raise Rejected('anchored prefix missing')
            same(entry_hash(load(row[0])),expected_head)
            return dict(seq=state['seq'],head=state['last'],authorization=False)
    def handle(self,role,req):
        if type(req) is not dict or len(canonical(req))>MAX_ENTRY: raise Rejected('request bound')
        req=clone(req); op=req.get('op'); schema(req,'op' if op=='head' else 'op data')
        if role not in ('gate','operator','supervisor') or (op!='head' and not ((role=='gate' and op=='stage') or (role=='operator' and op in ('commit','abort','archive')))): raise Rejected('role denied')
        with closing(self.db()) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('BEGIN IMMEDIATE'); state=self.replay(db)
            if op=='head':
                return dict(head=state['last'],seq=state['seq'],clock=state['clock'],snapshot=state['snapshot'],pending=state['pending'],effects=state['effects'],archived=state['archived'])
            now=integer(self.clock(),0,2**63-1); self.apply(state,op,req['data'],now)
            env=self.envelope(state['seq']+1,state['last'],now,op,req['data']); raw=canonical(env)
            total=db.execute('SELECT coalesce(sum(length(envelope)),0) FROM entries').fetchone()[0]
            if len(raw)>MAX_ENTRY or total+len(raw)>MAX_JOURNAL or state['seq']+1>=MAX_REVISIONS: raise Rejected('journal capacity')
            db.execute('INSERT INTO entries VALUES(?,?)',(state['seq']+1,raw))
            if self.fault: self.fault('before_commit')
            db.commit()
            if self.fault: self.fault('after_commit')
            return env
