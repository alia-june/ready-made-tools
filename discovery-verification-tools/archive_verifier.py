#!/usr/bin/env python3
"""R13: read-only verifier of the v0.4 stored ZIP commitment profile.
No project imports, extraction, network, execution, or authority grant.
"""
import argparse
import hashlib
import io
import json
import math
import os
import re
import stat
import struct
import sys
import zlib

MAX_DATA = 384 * 1024 * 1024
MAX_ARCHIVE = 400 * 1024 * 1024
MAX_FILE = 8 * 1024 * 1024
MAX_JOURNAL = 64 * 1024 * 1024
MAX_ENTRIES = 10002
MAX_PATH_NODES = 10003
MAX_RECORDS = 50000
HEX = re.compile(r'[0-9a-f]{64}\Z')

class Rejected(ValueError): pass

def require(ok, msg):
    if not ok: raise Rejected(msg)

def sha(b): return hashlib.sha256(b).hexdigest()
def pin(p):
    require(isinstance(p,str) and HEX.fullmatch(p), 'external SHA-256 pin required')
    return p

def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d, 'duplicate JSON key'); d[k]=v
    return d

def nonfinite(s): raise Rejected('nonfinite JSON number')
def finite(s):
    v=float(s); require(math.isfinite(v), 'nonfinite JSON number'); return v

def decode(b):
    return json.loads(bytes(b).decode('utf-8'),object_pairs_hook=unique,parse_constant=nonfinite,parse_float=finite)

def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')

def fields(o, keys):
    require(type(o) is dict and set(o)==set(keys.split()), 'unexpected object fields')

def path(name):
    require(isinstance(name,str) and name and len(name.encode('utf-8'))<=4096 and name.count('/')<128, 'bad path')
    for p in name.split('/'):
        require(p not in ('','.','..') and len(p.encode('utf-8'))<=255 and not p.endswith((' ','.')) and not any(c in '\\:<>"|?*' or ord(c)<32 or ord(c)==127 for c in p) and not re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',p,re.I),'unsafe path')
    return name

def read_archive(filename):
    require(hasattr(os,'O_NOFOLLOW') and hasattr(os,'O_NONBLOCK'), 'POSIX no-follow read required')
    fd=os.open(filename,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno()); require(stat.S_ISREG(a.st_mode) and 22<=a.st_size<=MAX_ARCHIVE,'archive type or size')
        b=f.read(a.st_size+1); z=os.fstat(f.fileno())
        require(len(b)==a.st_size and (a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_size,z.st_mtime_ns,z.st_ctime_ns),'archive changed during read')
    return b

def unpack(fmt,b,offset,limit):
    require(0<=offset<=limit-struct.calcsize(fmt),'truncated ZIP structure')
    return struct.unpack_from(fmt,b,offset)

def parse_zip(raw):
    # Intentionally independent of zipfile: only the exact stored, single-disk,
    # no-descriptor/no-extra/no-comment profile emitted by v0.4 is accepted.
    b=memoryview(raw); end=len(b)-22
    sig,disk,cd_disk,nd,n,cd_size,cd_start,comment=unpack('<4s4H2IH',b,end,len(b))
    require(sig==b'PK\x05\x06' and disk==cd_disk==comment==0 and nd==n and 2<=n<=MAX_ENTRIES and cd_start+cd_size==end,'invalid ZIP end record')
    out={}; folded={}; c=cd_start; local=0; total=0
    for _ in range(n):
        sig,made,need,flag,method,tm,dt,crc,comp,size,nl,xl,cl,disk,internal,external,offset=unpack('<4s6H3I5H2I',b,c,end)
        require(sig==b'PK\x01\x02' and made==0x314 and need==20 and flag in (0,0x800) and method==tm==0 and dt==33 and comp==size and xl==cl==disk==internal==0 and external==0o100600<<16 and offset==local,'central directory outside commitment profile')
        require(c+46+nl<=end,'truncated central name'); namebytes=bytes(b[c+46:c+46+nl]); c+=46+nl
        name=path(namebytes.decode('utf-8' if flag else 'ascii'))
        require((flag==0)==name.isascii(),'noncanonical filename encoding')
        parts=name.split('/')
        for i in range(1,len(parts)+1):
            p='/'.join(parts[:i]); k=p.casefold(); is_file=i==len(parts)
            if k in folded:
                old,old_file=folded[k]; require(old==p and not old_file and not is_file,'duplicate or colliding ZIP path')
            else: folded[k]=(p,is_file)
        require(len(folded)<=MAX_PATH_NODES,'directory entry ceiling')
        s,ver,fl,me,t,d,cr,co,sz,ln,ex=unpack('<4s5H3I2H',b,local,cd_start)
        require((s,ver,fl,me,t,d,cr,co,sz,ln,ex)==(b'PK\x03\x04',need,flag,method,tm,dt,crc,comp,size,nl,0),'local and central ZIP headers disagree')
        start=local+30+nl; require(start+size<=cd_start and bytes(b[local+30:start])==namebytes,'ZIP member bounds/name mismatch')
        require(size<=(MAX_JOURNAL if name=='corpus/journal.jsonl' else MAX_FILE),'member exceeds bound')
        content=b[start:start+size]; require(zlib.crc32(content)==crc,'ZIP member CRC mismatch')
        out[name]=content; local=start+size
        if name.startswith('corpus/'): total+=size
        require(total<=MAX_DATA,'corpus byte ceiling')
    require(c==end and local==cd_start,'unaccounted ZIP bytes')
    return out

def verify_journal(files,owner,history,tip):
    raw=bytes(files['journal.jsonl']); require(raw.endswith(b'\n'),'interrupted journal')
    prev='SENTINEL_GENESIS'; writes=set(); end=False; events=[]
    for i,line in enumerate(io.BytesIO(raw),1):
        require(i<=MAX_RECORDS and len(line)<=MAX_FILE+1 and not end,'journal limit or record after END')
        w=decode(line); fields(w,'record sha256'); r=w['record']; fields(r,'seq previous kind data')
        require(type(r['seq']) is int and r['seq']==i and r['previous']==prev and w['sha256']==sha(canonical(r)),'journal sequence/digest mismatch')
        prev=w['sha256']; k=r['kind']; d=r['data']; require(type(d) is dict,'invalid journal data')
        if i==1:
            require(k=='BEGIN' and d['owner']==owner and d['history_sha256']==history and d['authority']=='NONE_CONFERRED','invalid BEGIN binding')
        elif k=='WRITE':
            fields(d,'path bytes sha256'); p=path(d['path']); require(p in files and p!='journal.jsonl' and p not in writes,'unbound or duplicate WRITE')
            require(type(d['bytes']) is int and d['bytes']==len(files[p]) and d['sha256']==sha(files[p]),'journal file measurement mismatch'); writes.add(p)
        elif k=='EVENT':
            require(d['level'] in ('PASS','INFO'),'unsuccessful event in success journal'); events.append(d)
        elif k=='END':
            require(d['status']=='TENTATIVE_VALIDATED' and d['promotion_allowed'] is False,'non-success END'); end=True
        else: raise Rejected('invalid journal kind')
    require(end and prev==tip and writes==set(files)-{'journal.jsonl'},'incomplete journal or external tip mismatch')
    a=decode(files['assurance.json']); v=decode(files['validation.json']); require(a['schema']=='discovery-assured-acquisition/1' and a['owner']==owner and a['history_sha256']==history and a['status']=='TENTATIVE_VALIDATED' and a['authority']=='NONE_CONFERRED' and a['promotion_allowed'] is False and a['final_inventory_match'] is True and a['validation']=='PASS' and a['findings']==events,'assurance receipt mismatch')
    require(v['schema']=='discovery-validation/1' and v['owner']==owner and v['status']=='PASS' and v['authority']=='NONE_CONFERRED' and all(f['level'] in ('PASS','INFO') for f in v['findings']),'validation receipt mismatch')
    hist=decode(files['history-baseline.raw.json']); require(sha(files['history-baseline.raw.json'])==history and canonical(hist)==canonical(decode(files['history.json'])) and type(hist['files']) is list and bool(hist['files']),'historical baseline mismatch')
    seen=set()
    for r in hist['files']:
        p=path(r['path']); require(p not in seen and sha(files['site/'+p])==pin(r['sha256']),'history preservation mismatch'); seen.add(p)
    def inventory(doc, initial):
        require(doc['owner']==owner and (not initial or doc['complete'] is True) and type(doc['repositories']) is list,'incomplete inventory')
        rows={}
        for r in doc['repositories']:
            name=r['repository']; require(re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+',name) and name.split('/')[0].lower()==owner.lower() and name.split('/')[1] not in ('.','..') and name.lower() not in rows and re.fullmatch(r'[0-9a-f]{40}',r['head']) and r['visibility']=='public','invalid inventory identity')
            rows[name.lower()]=(name,path(r['default_branch']),r['head'],r['visibility'])
        return rows
    before=inventory(decode(files['inventory.json']),True); after=inventory(decode(files['final-inventory.json']),False); require(before==after and before.get((owner+'/'+owner+'.github.io').lower(),('', '', 'SENTINEL_UNRESOLVED',''))[2]==a['site_head'],'inventory or site HEAD mismatch')
    return len(writes)

def verify(filename, *, owner, destination, history_pin, tip, record_pin, archive_pin=None):
    require(re.fullmatch(r'[A-Za-z0-9-]+',owner),'invalid owner')
    require(isinstance(destination,str) and os.path.isabs(destination) and os.path.normpath(destination)==destination and destination.endswith('.zip'),'invalid expected original destination')
    for p in (history_pin,tip,record_pin):pin(p)
    raw=read_archive(filename); actual=sha(raw)
    if archive_pin is not None: require(actual==pin(archive_pin),'external archive digest mismatch')
    members=parse_zip(raw); manifest=decode(members['manifest.json']); fields(manifest,'schema files')
    require(manifest['schema']=='discovery.corpus-manifest/0.1' and type(manifest['files']) is list,'invalid manifest')
    require(bytes(members['manifest.json'])==canonical(manifest)+b'\n','noncanonical manifest')
    record=decode(members['commitment-record.json']); expected={'schema':'discovery.local-archive-commitment/0.1','action':'COMMIT_LOCAL_EVIDENCE_ARCHIVE','owner':owner,'history_sha256':history_pin,'journal_tip':tip,'manifest_sha256':sha(members['manifest.json']),'destination':destination,'execution_authority':'NONE_CONFERRED'}
    require(sha(members['commitment-record.json'])==record_pin and record==expected,'commitment record binding mismatch')
    files={}; names=[]
    for row in manifest['files']:
        fields(row,'path bytes sha256'); name=path(row['path']); require(name not in files,'duplicate manifest path'); data=members['corpus/'+name]
        require(type(row['bytes']) is int and row['bytes']==len(data) and pin(row['sha256'])==sha(data),'manifest member mismatch'); files[name]=data; names.append(name)
    require(names==sorted(names) and list(members)==['manifest.json','commitment-record.json']+['corpus/'+p for p in names],'archive coverage/order mismatch')
    count=verify_journal(files,owner,history_pin,tip)
    return {'schema':'discovery.disparate-archive-verification/0.1','status':'ARCHIVE_CONSISTENT','archive_sha256':actual,'archive_bytes':len(raw),'external_archive_pin_checked':archive_pin is not None,'record_sha256':record_pin,'history_sha256':history_pin,'journal_tip':tip,'owner':owner,'original_destination':destination,'corpus_files':len(files),'journaled_files':count,'discovery_predicates_reexecuted':False,'independent_witness_authenticated':False,'authority':'NONE_CONFERRED','production_clearance':False}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('archive');p.add_argument('--owner',required=True);p.add_argument('--destination',required=True);p.add_argument('--history-sha256',required=True);p.add_argument('--expected-tip',required=True);p.add_argument('--record-sha256',required=True);p.add_argument('--archive-sha256');a=p.parse_args()
    try:r=verify(a.archive,owner=a.owner,destination=a.destination,history_pin=a.history_sha256,tip=a.expected_tip,record_pin=a.record_sha256,archive_pin=a.archive_sha256)
    except OSError as e:
        print(json.dumps({'status':'UNRESOLVED','error':str(e),'authority':'NONE_CONFERRED'}));return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,struct.error) as e:
        print(json.dumps({'status':'FAIL','error':str(e),'authority':'NONE_CONFERRED'}));return 1
    print(json.dumps(r,indent=2));return 0
if __name__=='__main__':sys.exit(main())
