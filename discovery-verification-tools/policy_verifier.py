#!/usr/bin/env python3
"""Independent discovery predicates over an in-memory evidence mapping.
No project imports, network, extraction, execution or authorization.
"""
import hashlib
import json
import math
import re
from urllib.parse import urlsplit, unquote

LIMIT=8192
MAX_FILE=8*1024*1024
MAX_NODES=50000
SHA1=re.compile(r'[0-9a-f]{40}\Z')
SHA256=re.compile(r'[0-9a-f]{64}\Z')
REPO=re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+\Z')

class Refusal(ValueError): pass
class Missing(ValueError): pass

def need(condition, message):
    if not condition: raise Refusal(message)

def path(value):
    need(isinstance(value,str) and 0<len(value)<=4096 and not any(c in value for c in '\\\x00:') and all(p not in ('','.','..') for p in value.split('/')),'unsafe path')
    return value

def digest(data): return hashlib.sha256(data).hexdigest()

def decode(data):
    def pairs(items):
        result={}
        for k,v in items:
            need(k not in result,'duplicate JSON key'); result[k]=v
        return result
    def finite(v):
        n=float(v); need(math.isfinite(n),'nonfinite JSON'); return n
    def constant(v): raise Refusal('nonfinite JSON')
    obj=json.loads(bytes(data).decode('utf-8'),object_pairs_hook=pairs,parse_float=finite,parse_constant=constant)
    need(type(obj) is dict,'expected JSON object'); return obj

def rows(value):
    need(type(value) is list and all(type(x) is dict for x in value),'invalid row collection'); return value

def hexval(v,pattern): return isinstance(v,str) and pattern.fullmatch(v) is not None

class Policy:
    def __init__(self, files, owner):
        need(isinstance(owner,str) and re.fullmatch(r'[A-Za-z0-9-]+',owner),'invalid owner')
        self.files=files; self.owner=owner; self.host=owner.lower()+'.github.io'; self.findings=[]; self.visited=set(); self.nodes=0; self.sources=0
    def mark(self, code, subject, ok=True, unresolved=False):
        self.findings.append({'code':code,'subject':subject,'level':'UNRESOLVED' if unresolved else 'PASS' if ok else 'FAIL'})
    def read(self,p):
        path(p)
        if p not in self.files: raise Missing(p)
        b=self.files[p]; need(isinstance(b,(bytes,memoryview)) and len(b)<=MAX_FILE,'invalid or oversized evidence: '+p); return b
    def doc(self,p): return decode(self.read(p))
    def url(self,u,host):
        need(isinstance(u,str) and not any(ord(c)<33 or ord(c)==127 for c in u),'invalid URL')
        v=urlsplit(u); need(v.scheme=='https' and v.netloc.lower()==host and not v.query and not v.fragment and v.path.startswith('/') and not v.path.startswith('//'),'URL scope')
        return path(unquote(v.path[1:],errors='strict'))
    def site(self,u): return 'site/'+self.url(u,self.host)
    def pointer(self,p):
        k=self.site(p['url']); need(k not in self.visited,'duplicate or cyclic navigation reference'); self.visited.add(k)
        b=self.read(k); need(type(p['bytes']) is int and p['bytes']==len(b)<=LIMIT and hexval(p['sha256'],SHA256) and digest(b)==p['sha256'],'pointer integrity or size: '+k)
        self.mark('POINTER',k); return decode(b)
    def identity(self,obj,schema,**fields):
        need(obj.get('schema')==schema and obj.get('mode')=='REFERENCE_ONLY' and all(obj.get(k)==v for k,v in fields.items()),'navigation identity/mode')
    def pages(self,obj):
        p=rows(obj['pages']); need(p and all(type(r.get('page')) is int and r['page']==i for i,r in enumerate(p,1)),'page sequence'); return p
    def repo(self,n):
        need(isinstance(n,str) and REPO.fullmatch(n) and n.split('/')[0].lower()==self.owner.lower() and n.split('/')[1] not in ('.','..'),'invalid repository identity'); return n.lower()
    def index(self,data,key):
        result={}
        for row in rows(data):
            n=self.repo(row['repository']); need(n not in result and hexval(row[key],SHA1),'duplicate or invalid repository pin'); result[n]=row
        return result
    def entries(self,node):
        out={}; stack=[(node,0)]
        while stack:
            part,depth=stack.pop(); self.nodes+=1
            need(depth<=128 and self.nodes<=MAX_NODES,'navigation work ceiling')
            for entry in rows(part.get('entries',[])):
                self.nodes+=1; need(self.nodes<=MAX_NODES,'navigation work ceiling'); p=path(entry['path']); need(p not in out,'duplicate source path'); out[p]=entry
            stack.extend((a,depth+1) for a in rows(part.get('areas',[])))
        return out
    def source(self,repo,rev,p,e):
        self.sources+=1; key=f'{repo}/{rev}/{p}'
        need(self.url(e['raw_text_url'],'raw.githubusercontent.com')==key,'source URL mismatch')
        try: b=self.read('sources/'+key)
        except Missing: self.mark('SOURCE_MISSING',key,unresolved=True); return
        if type(e.get('source_bytes')) is not int or not hexval(e.get('source_sha256'),SHA256): self.mark('SOURCE_PIN_MISSING',key,unresolved=True); return
        self.mark('SOURCE_INTEGRITY',key,len(b)==e['source_bytes'] and digest(b)==e['source_sha256'])
    def mapping(self,row):
        repo,rev=row['repository'],row['revision']; m=self.pointer(row['map']); kind=m.get('schema'); result={}
        if kind=='repository-navigation-map/1':
            self.identity(m,kind,repository=repo,revision=rev); result=self.entries(m)
        else:
            self.identity(m,'repository-navigation-compact/1',repository=repo,revision=rev,max_navigation_bytes=LIMIT)
            for p in self.pages(m):
                a=self.pointer(p); self.identity(a,'repository-navigation-page/1',repository=repo,revision=rev,page=p['page']); e=self.entries(a); need(not result.keys()&e.keys(),'duplicate source across pages'); result.update(e)
        for p,e in result.items(): self.source(repo,rev,p,e)
        return result
    def catalogs(self):
        door=self.doc('site/machine-doorway.json'); nav=self.doc('site/repository-navigation.json'); cat=self.doc('site/research-index.json')
        need(door.get('owner')==self.owner and door.get('mode')=='REFERENCE_ONLY' and door.get('automatic_ingestion') is False and door.get('authority')=='NONE_CONFERRED','doorway authority')
        need(nav.get('owner')==cat.get('owner')==self.owner,'catalog owner')
        full=self.index(nav['repositories'],'revision'); research=self.index(cat['repositories'],'source_commit')
        need(full.keys()==research.keys() and type(nav.get('repository_count')) is int and nav['repository_count']==len(full),'catalog coverage/count')
        root=self.pointer(door['compact_navigation']); self.identity(root,'account-compact-navigation/1',owner=self.owner,max_navigation_bytes=LIMIT)
        compact={}
        for p in self.pages(root):
            a=self.pointer(p); self.identity(a,'account-compact-navigation-page/1',owner=self.owner,page=p['page']); current=self.index(a['repositories'],'revision'); need(not compact.keys()&current.keys(),'duplicate compact repository'); compact.update(current)
        need(compact.keys()==full.keys() and type(root.get('repository_count')) is int and root['repository_count']==len(compact),'compact coverage/count')
        for k,row in compact.items():
            repo,rev=row['repository'],row['revision']; need(full[k]['revision']==research[k]['source_commit']==rev,'catalog revision mismatch: '+repo)
            entries=self.mapping(row); m=self.doc(self.site(full[k]['map_url'])); need(m.get('repository')==repo and m.get('revision')==rev and m.get('mode')=='REFERENCE_ONLY','full map identity')
            other=self.entries(m); need(entries.keys()==other.keys(),'full map path coverage')
            # Additional conservative predicate: integrity fields must agree across both maps.
            for p,e in entries.items():
                need(all(e.get(field)==other[p].get(field) for field in ('raw_text_url','source_bytes','source_sha256')),'full/compact source integrity disagreement')
            need(all(path(e['path']) in entries for e in rows(research[k]['entries'])),'research entry coverage')
            self.mark('CATALOG_RECONCILED',repo)
        return compact
    def inventory(self,compact):
        inv=self.doc('inventory.json'); need(inv.get('owner')==self.owner and inv.get('complete') is True,'incomplete inventory'); actual=self.index(inv['repositories'],'head'); included=set()
        for k,r in actual.items():
            repo,rev=r['repository'],r['head']; need(r.get('visibility')=='public','nonpublic inventory')
            if r.get('excluded') is True:
                need(isinstance(r.get('reason'),str) and r['reason'].strip(),'unexplained exclusion')
            else:
                included.add(k); need(k in compact,'missing repository')
                if k!=self.owner.lower()+'/'+self.host: self.mark('HEAD',repo,compact[k]['revision']==rev)
            try: text=bytes(self.read(f'sources/{repo}/{rev}/README.md')).decode('utf-8')
            except Missing: self.mark('HEAD_README_MISSING',repo,unresolved=True); continue
            # Lexical route detection only, not rendered link traversal.
            links=re.findall(r'https://[^\s<>\)\]"\']+',text)
            self.mark('README_RETURN',repo,any(urlsplit(u).scheme=='https' and urlsplit(u).netloc.lower()==self.host for u in links))
        need(included==compact.keys(),'inventory coverage')
    def history(self):
        seen=set(); records=rows(self.doc('history.json')['files'])
        if not records: self.mark('HISTORY_EMPTY',self.owner,unresolved=True)
        for r in records:
            p=path(r['path']); need(p not in seen and hexval(r['sha256'],SHA256),'invalid history row'); seen.add(p); self.mark('HISTORY',p,digest(self.read('site/'+p))==r['sha256'])
    def http(self):
        records={}
        for r in rows(self.doc('http.json')['responses']):
            p=self.site(r['url']); need(p not in records,'duplicate HTTP route'); records[p]=r
        required={'site/'+p for p in ('robots.txt','sitemap.xml','machine-doorway.json','research-index.json','repository-navigation.json','index.html','research.html','machine.html')}|self.visited
        for p in sorted(required):
            if p not in records: self.mark('HTTP_ROUTE_MISSING',p,unresolved=True); continue
            try: body=self.read('http/'+p[5:]); site=self.read(p)
            except Missing: self.mark('HTTP_BODY_MISSING',p,unresolved=True); continue
            self.mark('HTTP_CAPTURE_MATCH',p,type(records[p].get('status')) is int and records[p]['status']==200 and body==site)
    def run(self):
        try:
            compact=self.catalogs(); self.inventory(compact); self.history(); self.http()
        except Missing as e: self.mark('EVIDENCE_MISSING',str(e),unresolved=True)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError) as e: self.mark('POLICY_REFUSAL',str(e),False)
        levels={f['level'] for f in self.findings}; return {'schema':'discovery.disparate-policy/0.1','owner':self.owner,'status':'FAIL' if 'FAIL' in levels else 'UNRESOLVED' if 'UNRESOLVED' in levels else 'PASS','source_count':self.sources,'findings':self.findings,'authority':'NONE_CONFERRED','independent_witness_authenticated':False,'production_clearance':False}

def evaluate(files,owner): return Policy(files,owner).run()
