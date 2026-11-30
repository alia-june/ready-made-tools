"""v0.10 offline historical verifier and independently retained witness.
No judgment private key, external effects, authorization or automatic reset.
The witness must be provisioned and protected outside the judgment domain.
"""
import json, hashlib, os, sqlite3, secrets
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from kernel import canonical, digest, pairs, parse_action, integer, ident, Rejected
from anchored import public_key
from trust_service import signed, verified, hexid
from judgment import policy_from, contract_from, APPROVAL, REPORT, RECEIPT, RESPONSE, MAX_EVENTS
from isolated import PREDICATES

MAX_BUNDLE=32*1024*1024
CHECKPOINT=b'ac-verification-checkpoint-v1\0'

def schema(x, names):
    if type(x) is not dict or set(x)!=set(names.split()): raise Rejected('verification schema')
    return x

def same(a,b):
    # Python equality treats True as 1; canonical encoding does not.
    if canonical(a)!=canonical(b): raise Rejected('verification binding mismatch')

def load(raw):
    if type(raw) is not bytes or len(raw)>MAX_BUNDLE: raise Rejected('bundle size/type')
    try:
        return json.loads(raw.decode('utf-8',errors='strict'),object_pairs_hook=pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(Rejected('nonfinite')))
    except (ValueError,TypeError,RecursionError,OverflowError) as e: raise Rejected('bundle parse') from e

class Verifier:
    def __init__(self, config, genesis, judgment_public):
        # All three inputs must come from independent trusted provisioning.
        self.config=load(canonical(config)); c=self.config
        schema(c,'deployment principal policy contract capacity admin manifest manifest_pin')
        hexid(c['deployment']); ident(c['principal']); integer(c['capacity']); self.admin=public_key(c['admin'])
        self.policy=policy_from(c['policy']); self.contract=contract_from(c['contract'])
        m=schema(c['manifest'],'protocol worker_sha256 public_keys'); hexid(m['worker_sha256'])
        if m['protocol']!='ac-isolated-v1' or hashlib.sha256(canonical(m)).hexdigest()!=c['manifest_pin'] or set(m['public_keys'])!=set(PREDICATES) or len(set(m['public_keys'].values()))!=len(PREDICATES) or set(self.policy.required)!=set(PREDICATES): raise Rejected('manifest/coverage')
        self.keys={p:public_key(v) for p,v in m['public_keys'].items()}
        self.key=public_key(judgment_public)
        if len(set([judgment_public,c['admin'],*m['public_keys'].values()]))!=6: raise Rejected('key reuse')
        self.pin=digest('judgment-config-v1',c)
        self.genesis=load(canonical(genesis)); schema(self.genesis,'config seq budget last clock')
        integer(self.genesis['clock'],0,2**63-1)
        same(self.genesis,dict(config=self.pin,seq=0,budget=c['capacity'],last='0'*64,clock=self.genesis['clock']))
        self.identity=digest('verification-context-v1',dict(config=self.pin,genesis=self.genesis,judgment=judgment_public))
    def response(self,request,envelope):
        """Verify transport response against a caller-generated fresh nonce.
        The caller must manage nonce uniqueness and transport; no freshness lease.
        """
        hexid(request['nonce']); body=verified(self.key,RESPONSE,envelope)
        schema(body,'nonce request result')
        same(body['nonce'],request['nonce']); same(body['request'],digest('judgment-request-v1',request))
        return body['result']
    def collect(self, transaction_ids, transport):
        """Collect via a read-only caller transport; caller supplies ordered transaction IDs.
        No enumeration endpoint exists in v0.9. Reject mixed snapshots and omitted events.
        """
        if type(transaction_ids) not in (list,tuple) or len(transaction_ids)>MAX_EVENTS: raise Rejected('transaction list')
        def query(op, **kw):
            req=dict(op=op,nonce=secrets.token_hex(32),**kw)
            env=transport(req)
            if len(canonical(env))>MAX_BUNDLE: raise Rejected('response limit')
            return self.response(req,env)
        head=query('head'); events=[]; size=0
        for tx in transaction_ids:
            hexid(tx)
            ev=dict(receipt=query('receipt',tx=tx),evidence=query('evidence',tx=tx))
            same(ev['receipt']['body']['tx'],tx)
            size+=len(canonical(ev))
            if size>MAX_BUNDLE: raise Rejected('collection limit')
            events.append(ev)
        same(query('head'),head)
        raw=canonical(dict(head=head,events=events)); self.replay(raw)
        return raw
    def replay(self,raw):
        try: return self._replay(load(raw))
        except Rejected: raise
        except (KeyError,TypeError,ValueError,RecursionError,OverflowError,AttributeError) as e: raise Rejected('malformed history') from e
    def _replay(self,bundle):
        schema(bundle,'head events'); events=bundle['events']
        if type(events) is not list or len(events)>MAX_EVENTS: raise Rejected('event limit')
        c=self.config; h=self.genesis.copy(); heads=[h.copy()]; txs=set(); challenges=set()
        for event in events:
            schema(event,'receipt evidence'); env=event['receipt']; ev=event['evidence']
            b=schema(verified(self.key,RECEIPT,env),'config seq previous tx action budget status evidence clock')
            schema(ev,'approval snapshot reports'); tx=hexid(b['tx'])
            if tx in txs: raise Rejected('transaction replay')
            txs.add(tx); a=parse_action(canonical(b['action'])); act=asdict(a); ah=digest('action-v1',act); ch=digest('contract-v1',c['contract'])
            p=schema(verified(self.admin,APPROVAL,ev['approval']),'deployment config head tx action issued expires')
            start=integer(p['issued'],0,2**63-1); deadline=integer(p['expires'],0,2**63-1)
            s=ev['snapshot']; now=integer(s['now'],0,2**63-1); end=integer(b['clock'],0,2**63-1)
            if not h['clock']<=now<=end<deadline or not start<=now or deadline-start>60_000_000_000: raise Rejected('historical time window')
            same(p,dict(deployment=c['deployment'],config=self.pin,head=digest('judgment-head-v1',h),tx=tx,action=ah,issued=start,expires=deadline))
            # Derive admission independently, not by invoking Judgment.execute or trusting snapshot.
            rule=[a.principal,a.effect,a.resource]; policy=c['policy']; contract=c['contract']
            checks=dict(source=True,semantic=contract['accepted'] is True and not set(contract['required'])&set(contract['forbidden']),authority=a.principal==c['principal'] and rule in policy['permits'] and rule not in policy['denies'] and a.cost<=policy['max_cost'] and a.resource in contract['scope'] and a.effect not in contract['forbidden'],integrity=True,approval=True,budget=a.cost<=h['budget'])
            if not all(checks.values()): raise Rejected('historical admission denied')
            same(s,dict(action=act,contract=contract,policy=policy,principal=c['principal'],approval=dict(action_digest=ah,contract_digest=ch,deadline=deadline),budget=h['budget'],healthy=True,registered=list(PREDICATES),deployment=c['deployment'],state=h['seq'],now=now))
            binding=dict(protocol='ac-ref-v1',deployment=c['deployment'],attempt=tx,epoch=policy['epoch'],action=ah,contract=ch,policy=digest('policy-v1',policy),state=h['seq'],evidence=digest('evidence-v1',checks),issued=now,deadline=deadline)
            reports=ev['reports']
            if type(reports) is not list or len(reports)!=len(PREDICATES): raise Rejected('report coverage')
            for predicate,report in zip(PREDICATES,reports):
                r=verified(self.keys[predicate],REPORT,report); challenge=hexid(r['challenge'])
                if challenge in challenges: raise Rejected('challenge replay')
                challenges.add(challenge)
                same(r,dict(kind='evaluate',predicate=predicate,session=c['deployment'],manifest=c['manifest_pin'],challenge=challenge,binding=binding,outcome='PASS'))
            same(b,dict(config=self.pin,seq=h['seq']+1,previous=h['last'],tx=tx,action=act,budget=h['budget']-a.cost,status='EXECUTED_UNVERIFIED',evidence=digest('judgment-evidence-v1',ev),clock=end))
            h=dict(config=self.pin,seq=b['seq'],budget=b['budget'],last=digest('judgment-receipt-v1',env),clock=end); heads.append(h.copy())
        same(bundle['head'],h)
        return heads

class Witness:
    """Independent checkpoint owner. No remote service or OS sandbox supplied.
    Trust requires separate storage, key, provisioning, and rollback protection.
    """
    def __init__(self,path,key,verifier):
        self.path=Path(path).resolve(); self.key=key; self.verifier=verifier
        if key.public_key().public_bytes_raw() in [k.public_bytes_raw() for k in [verifier.key,verifier.admin,*verifier.keys.values()]]: raise Rejected('witness key reuse')
    @classmethod
    def create(cls,path,key,verifier):
        w=cls(path,key,verifier); fd=os.open(w.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        with closing(w.db()) as db:
            db.execute('CREATE TABLE checkpoint (id INTEGER PRIMARY KEY CHECK(id=1), envelope BLOB NOT NULL)')
            db.execute('INSERT INTO checkpoint VALUES (1,?)',(canonical(w.envelope(verifier.genesis)),)); db.commit()
        return w
    def db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        db.execute('PRAGMA synchronous=FULL'); return db
    def envelope(self,head):
        return signed(self.key,CHECKPOINT,dict(context=self.verifier.identity,head=head,status='HISTORY_VERIFIED',authorization=False))
    def advance(self,raw):
        heads=self.verifier.replay(raw)
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT envelope FROM checkpoint WHERE id=1').fetchone()
            if not row: raise Rejected('missing witness checkpoint')
            old=load(row[0]); b=verified(self.key.public_key(),CHECKPOINT,old)
            schema(b,'context head status authorization'); same(b['context'],self.verifier.identity); same(b['status'],'HISTORY_VERIFIED'); same(b['authorization'],False)
            prior=b['head']; n=integer(prior['seq'],0,MAX_EVENTS)
            if n>=len(heads): raise Rejected('history rollback')
            same(prior,heads[n]) # rejects same-length forks and longer forks
            env=self.envelope(heads[-1]); db.execute('UPDATE checkpoint SET envelope=? WHERE id=1',(canonical(env),)); db.commit()
            return env
