"""PUB-A canonical-only derivative of fixed pilot. Candidate pin; no math imports."""
import ast
import hashlib
import json
from pathlib import Path
import random
import sys
import types
import unicodedata

ROOT=Path(__file__).resolve().parents[2]
PINS={'fixed_canonical':('intake-001/canonical-json/canonical.py','f8fe8361771aeac377d6b328bcb781140bc5dd09',{'__future__','hashlib','json','unicodedata','typing'})}
parsed={};identities={}
for name,(path,pin,expected) in PINS.items():
    with (ROOT/path).open('rb') as f:raw=f.read(16385)
    if len(raw)>16384 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(raw);imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=expected:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree;identities[name]={'path':path,'git_blob':pin,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
for name,tree in parsed.items():
    m=types.ModuleType(name);m.__package__=name.rpartition('.')[0];sys.modules[name]=m
    exec(compile(tree,PINS[name][0],'exec'),m.__dict__)
C=sys.modules['fixed_canonical']
counts={};failures=[];observations={}
def check(cid,group,id,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    else:failures.append({'candidate':cid,'group':group,'id':id,'got':repr(got)[:250],'expected':repr(want)[:250]})
def outcome(fn):
    try:fn();return 'ACCEPT'
    except Exception as e:return type(e).__name__
rng=random.Random(0x006A2026)
def ref_json(v):
    if v is None:return 'null'
    if type(v) is bool:return 'true' if v else 'false'
    if type(v) is int:return str(v)
    if type(v) is str:return json.dumps(unicodedata.normalize('NFC',v),ensure_ascii=False)
    if type(v) is list:return '['+','.join(map(ref_json,v))+']'
    items=sorted((unicodedata.normalize('NFC',k),x) for k,x in v.items())
    return '{'+','.join(ref_json(k)+':'+ref_json(x) for k,x in items)+'}'
for i in range(512):
    v={'z':[rng.randint(-(2**63),2**63-1),None,True,'e\u0301'], 'a':{'x':rng.randrange(100),'β':'🙂\n\t'},'e\u0301':False}
    expected=ref_json(v).encode();actual=C.bytes_(v)
    check('001-B','differential',str(i),actual,expected)
    check('001-B','digest',str(i),C.sha256(v),hashlib.sha256(expected).hexdigest())
    check('001-B','metamorphic',str(i),C.bytes_(C.loads(C.dumps(v))),actual)
for id,v in [('low',-2**63-1),('high',2**63),('float',1.0),('nan',float('nan')),('key', {1:'x'}),('NFC collision',{'é':1,'e\u0301':2})]:
    check('001-B','rigid',id,outcome(lambda:C.bytes_(v)),'CanonicalizationError')
for id,wire in [('duplicate','{"a":1,"a":2}'),('escaped duplicate','{"a":1,"\\u0061":2}'),('nested duplicate','{"x":{"b":1,"b":2}}')]:
    check('001-B','strict_wire',id,outcome(lambda:C.loads(wire)),'CanonicalizationError')
check('001-B','strict_wire','surrogate controlled rejection',outcome(lambda:C.bytes_('\ud800')),'CanonicalizationError')
observations['001-B']={'strict_wire_expectation':'reject duplicates before loss and report controlled scalar error; matches prior HOLD probe','reference_limits':'shared stdlib string escaping and NFC; not independent Unicode implementation'}
summary={k:{'checks':sum(x['checks'] for x in v.values()),'passed':sum(x['passed'] for x in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values());passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'pub-a.canonical-only/1','python':sys.version.split()[0],'seed':'0x006A2026','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2,ensure_ascii=True))
raise SystemExit(0 if checks==passed else 1)
