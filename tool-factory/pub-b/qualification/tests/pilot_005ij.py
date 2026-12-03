"""Fixed alias/history fixture pilot; synthetic catalogs/providers, no file dispatch."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import types

BASE=Path(__file__).resolve().parents[2]/'intake-005/file-cli'
PINS={'command_aliases':'635614a985441cf6319450f0062d5e058bb0aa5f','semantic_layers':'8118c4a11b301465df45c9d26b7517ac4201f103'}
EXPECTED={'command_aliases':{'__future__','dataclasses','hashlib','json','pathlib','re','typing'},'semantic_layers':{'__future__','dataclasses','typing','command_aliases'}}
identities={};trees={};mods={}
for name,pin in PINS.items():
    with (BASE/(name+'.py')).open('rb') as f:data=f.read(16385)
    if len(data)>16384 or hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=pin:raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(data);imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=EXPECTED[name]:raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    trees[name]=tree;identities[name]={'git_blob':pin,'sha256':hashlib.sha256(data).hexdigest()}
for name,tree in trees.items():
    m=types.ModuleType(name);m.__file__=str(BASE/(name+'.py'));sys.modules[name]=m
    exec(compile(tree,m.__file__,'exec'),m.__dict__);mods[name]=m
A=mods['command_aliases'];J=mods['semantic_layers']
CAP={'help':(),'list_files':('path',),'read_file':('path',),'find_files':('name','path'),'search_text':('term','path'),'define_word':('word',),'word_relations':('word',)}
counts={};failures=[]
def check(cid,group,label,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0});c['checks']+=1
    if got==want:c['passed']+=1
    elif len(failures)<100:failures.append({'candidate':cid,'group':group,'id':label,'got':repr(got)[:300],'expected':repr(want)[:300]})
def error(fn):
    try:fn();return 'NO_ERROR'
    except (ValueError,UnicodeError) as e:return type(e).__name__
def rule(id,phrase,mode,cap,score,args):return dict(id=id,phrase=phrase,mode=mode,capability=cap,score=score,arguments=args)
records=[rule('help','help','exact','help',100,{}),rule('read','read','path','read_file',90,{'path':'.'}),rule('list','list','path','list_files',80,{'path':'.'}),rule('find','find','term','find_files',80,{'path':'.'}),rule('word','define','word','define_word',70,{}),rule('open_file','open','generic_path','read_file',50,{'path':'.'}),rule('open_dir','open','generic_path','list_files',50,{'path':'.'})]
with tempfile.TemporaryDirectory(prefix='alias-fixture-') as td:
    p=Path(td)/'catalog.json'
    def load(rows):
        p.write_text(json.dumps({'schema_version':'omni-alias/0.1','rules':rows}),encoding='utf-8');return A.load_alias_catalog(p,capabilities=CAP)
    rules=load(records)
    check('005-I','rigid','rules',len(rules),7)
    check('005-I','rigid','digest stable',A.rules_digest(rules),A.rules_digest(load(deepcopy(records))))
    for id,change in [('bool score',{'score':True}),('unknown cap',{'capability':'unregistered'}),('unknown mode',{'mode':'arbitrary'}),('extra fields',{'extra':1}),('invalid id',{'id':'BAD'}),('empty phrase',{'phrase':''}),('wrong args',{'arguments':{'path':'x'}})]:
        check('005-I','negative',id,error(lambda:load([{**records[0],**change}])),'ValueError')
    check('005-I','negative','duplicates',error(lambda:load([records[0],records[0]])),'ValueError')
    check('005-I','negative','empty rules',error(lambda:load([])),'ValueError')
    p.write_bytes(b'{"schema_version":"omni-alias/0.1","schema_version":"omni-alias/0.1","rules":[]}');check('005-I','negative','raw duplicate',error(lambda:A.load_alias_catalog(p,capabilities=CAP)),'ValueError')
    p.write_bytes(b' '*65537);check('005-I','negative','size',error(lambda:A.load_alias_catalog(p,capabilities=CAP)),'ValueError')
    for s,cap,args in [('HELP','help',{}),('read "a b.txt"','read_file',{'path':'a b.txt'}),('find "x in y" in "folder name"','find_files',{'name':'x in y','path':'folder name'}),('define cat','define_word',{'word':'cat'})]:
        o=A.resolve_aliases(s,rules);check('005-I','rigid',s,(o.status,o.winner.capability,o.winner.arguments),('parsed',cap,args))
    for s in ['','unknown','read "','read x\x00','read x\ny','define '+'x'*201,'find x in','x'*1025]:check('005-I','negative',s[:25],A.resolve_aliases(s,rules).status,'unparsed')
    o=A.resolve_aliases('open x.txt',rules,path_kind=lambda p:'file');check('005-I','rigid','ambiguity survives scores',(o.status,o.winner,[c.score for c in o.candidates]),('collision',None,[90,30]))
    # This is a declared contract failure: casefold match must preserve operand.
    urules=load([rule('unicode','strasse','path','read_file',90,{'path':'.'})]);o=A.resolve_aliases('Straße xyz',urules)
    unicode_operand=o.winner.arguments['path'] if o.winner else None
    check('005-I','contract','casefold prefix preserves operand',unicode_operand,'xyz')
    rng=random.Random(0x00512026)
    for i in range(512):
        s='p'+str(rng.randrange(100000));o=A.resolve_aliases(' ReAd "'+s+'" ',rules)
        check('005-I','differential',str(i),(o.status,o.winner.capability,o.winner.arguments,o.winner.score),('parsed','read_file',{'path':s},90))
        check('005-I','metamorphic',str(i),A.resolve_aliases('read '+s,tuple(reversed(rules))),A.resolve_aliases('read '+s,rules))
# Only local constant provider fixtures, no external invocation.
h=J.SessionHistory();args={'path':'x'};h.record_choice('  OPEN X ', 'read_file',args);args['path']='other'
check('005-J','rigid','input detached',h.prior_choice('open x'),('read_file',{'path':'x'}))
check('005-J','rigid','suggestion',h.suggest('open x')[0].score,50)
prior=h.prior_choice('open x');prior[1]['path']='changed'
check('005-J','contract','prior choice detached',h.prior_choice('open x'),('read_file',{'path':'x'}))
for i in range(512):
    h.record_choice('s'+str(i),'read_file',{'path':str(i)})
    check('005-J','invariant','history bound '+str(i),len(h.choices)<=100,True)
    check('005-J','differential','latest '+str(i),h.prior_choice(' S'+str(i)+' '),('read_file',{'path':str(i)}))
check('005-J','rigid','eviction',h.prior_choice('s411'),None)
check('005-J','rigid','oldest kept',h.prior_choice('s412'),('read_file',{'path':'412'}))
row={'capability':'read_file','arguments':{'path':'synthetic'},'source':'https://example.invalid/fixture'}
def validate(rows,layer='web'):return J.validate_provider_proposals('fixture',lambda s:rows,layer=layer,capabilities=CAP)
for layer,score in [('web',35),('llm',20)]:
    result=validate([row,deepcopy(row)],layer);check('005-J','rigid','dedup '+layer,(len(result),result[0].score,'unverified_proposal' in result[0].evidence),(1,score,True))
for id,rows in [('not list',{}),('nine records',[row]*9),('unknown capability',[{**row,'capability':'other'}]),('extra field',[{**row,'extra':1}]),('bad args',[{**row,'arguments':{'path':'\n'}}]),('bad source',[{**row,'source':'http://example.invalid'}]),('oversize args',[{**row,'arguments':{'path':'a'*1025}}])]:check('005-J','negative',id,error(lambda:validate(rows)),'ValueError')
for i in range(512):
    r={**row,'arguments':{'path':str(i)}};out=validate([r,deepcopy(r)]);r['arguments']['path']='modified'
    check('005-J','differential','proposal '+str(i),(len(out),out[0].arguments,out[0].score),(1,{'path':str(i)},35))
checks=sum(g['checks'] for v in counts.values() for g in v.values());passed=sum(g['passed'] for v in counts.values() for g in v.values())
print(json.dumps({'schema':'qfactory.fixed-alias-history/1','source_identities':identities,'python':sys.version.split()[0],'seed':'0x00512026','counts':counts,'checks':checks,'passed':passed,'failures':failures,'observations':{'casefold_operand':unicode_operand,'actual_catalog':'NOT_TESTED','external_provider':'NOT_INVOKED','file_dispatch':'NOT_INVOKED'},'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
