"""PUB-A lexical B/C/E derivative. Original D random draws preserved; D not executed."""
import ast
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import sys
import types

BASE = Path(__file__).resolve().parents[2] / 'intake-005/lexical-primitives/lexicon_core'
PINS = {'normalize':'11b73f6001d1ed73bb2938ac02dd9c5d12bc52ee','collisions':'7572c74fffe3ec3ea743f0217d1c1723b24320a5','morphology':'591f418bc386b0ba0f7d883f96d5903cd7816bee','synthesis':'bdbebeb9e1874684102b23c379f1769d5e77a500'}
EXPECTED = {'normalize':{'__future__','re'},'collisions':{'__future__','dataclasses','typing','.normalize'},'morphology':{'__future__','collections','typing'},'synthesis':{'__future__','dataclasses','typing','.normalize'}}
# Verify every input before loading any candidate. Reviewed direct-file closure only.
parsed, identities = {}, {}
for name,pin in PINS.items():
    with (BASE / (name+'.py')).open('rb') as f:
        data = f.read(16385)
    if len(data)>16384 or hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=pin:
        raise SystemExit('HOLD: SOURCE_IDENTITY '+name)
    tree=ast.parse(data)
    imports={'.'*n.level+(n.module or '') for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
    if imports!=EXPECTED[name]:
        raise SystemExit('HOLD: IMPORT_PROFILE '+name)
    parsed[name]=tree
    identities[name]={'git_blob':pin,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
pkg=types.ModuleType('fixed_lexical_pilot'); pkg.__path__=[]; sys.modules[pkg.__name__]=pkg
mods={}
for name,tree in parsed.items():
    m=types.ModuleType(pkg.__name__+'.'+name); m.__package__=pkg.__name__; sys.modules[m.__name__]=m
    exec(compile(tree,name+'.py','exec'),m.__dict__); mods[name]=m
rng=random.Random(0x005B2026)
counts={}; failures=[]; observations={}
def check(cid,group,label,got,want):
    c=counts.setdefault(cid,{}).setdefault(group,{'checks':0,'passed':0}); c['checks']+=1
    if got==want: c['passed']+=1
    elif len(failures)<100: failures.append({'candidate':cid,'group':group,'id':label,'got':repr(got),'expected':repr(want)})
def raises(fn):
    try: fn(); return 'NO_ERROR'
    except (ValueError,TypeError) as e: return type(e).__name__
def shape(groups): return [(g.term,list(g.records),list(g.sources),g.collision) for g in groups]
def reference_groups(rows):
    norm=lambda s:' '.join(str(s).casefold().split())
    terms=sorted({norm(r.get('term','')) for r in rows}-{''})
    return [(t,rs,list(dict.fromkeys(str(r.get('source','unknown')) for r in rs)),len(rs)>1) for t in terms for rs in [[r for r in rows if norm(r.get('term',''))==t]]]
B=mods['collisions'].group_records
rows=[{'term':' A ','source':'x'},{'term':'a','source':'y'},{'term':'','source':'z'},{'term':'ß'},{'term':'SS'}]
check('005-B','rigid','group and skipped blank',shape(B(rows)),[('a',rows[:2],['x','y'],True),('ss',rows[3:],['unknown'],True)])
check('005-B','rigid','custom key',B([{'word':'FOO'}],term_key='word')[0].term,'foo')
for i in range(512):
    rows=[{'term':rng.choice(['a',' A ','b','ß','SS',' ','é','é']),'source':rng.choice(['x','y','z']),'id':j} for j in range(rng.randrange(33))]
    before=deepcopy(rows); got=shape(B(iter(rows)))
    check('005-B','differential',str(i),got,reference_groups(rows))
    check('005-B','metamorphic',str(i),rows,before)
r={'term':'x','source':'a'}; g=B([r])[0]; r['source']='b'; observations['005-B']={'blank_rows_omitted':True,'record_alias_retained':g.records[0]['source']=='b','sources_snapshot':list(g.sources),'none_term':B([{'term':None}])[0].term}
M=mods['morphology']; labels={'N':'noun','PL':'plural','V':'verb','PST':'past','1':'first person','X.Y':'x y','n':'n'}
check('005-C','rigid','parse order duplicates',M.parse_features(' N| PL;;N '),('N','PL','N'))
check('005-C','rigid','describe unknown',M.describe_features('N|X.Y|n'),('noun','x y','n'))
check('005-C','rigid','iterable',M.parse_features([' N ','','PL']),('N','PL'))
for i in range(512):
    parts=[rng.choice(list(labels)+['',' ']) for _ in range(rng.randrange(20))]; wire=''.join((';' if j%2 else '|')+p for j,p in enumerate(parts)); want=tuple(p.strip() for p in parts if p.strip())
    check('005-C','differential',f'parse-{i}',M.parse_features(wire),want)
    check('005-C','differential',f'desc-{i}',M.describe_features(wire),tuple(labels[p] for p in want))
    rows=[{'lemma':rng.choice([' a ','A','a','b',' ']),'form':j} for j in range(rng.randrange(20))]
    keys=sorted({r['lemma'].strip() for r in rows}-{''}); expected={k:tuple(r for r in rows if r['lemma'].strip()==k) for k in keys}
    check('005-C','differential',f'group-{i}',list(M.group_forms(rows).items()),list(expected.items()))
observations['005-C']={'case_sensitive_lemma_keys':list(M.group_forms([{'lemma':'A'},{'lemma':'a'}])),'none_lemma':list(M.group_forms([{'lemma':None}]))}
# Consume identical RNG draws for the excluded 005-D graph cases; no graph execution.
for i in range(512):
    adj={str(j):[(str(rng.randrange(12)),rng.choice(['r','s'])) for _ in range(rng.randrange(9))] for j in range(12)}
    depth,per,total=rng.randrange(1,6),rng.randrange(1,5),rng.randrange(1,14)
S=mods['synthesis'].synthesize
# Independently scored synthetic token records: no stopwords or suffixes in this vocabulary.
vocab=['alpha','bravo','charlie','delta','echo','foxtrot','golf','hotel','india','juliet']
for i in range(512):
    definitions=[rng.sample(vocab,rng.randrange(1,7)) for _ in range(rng.randrange(1,13))]; ctx=set(rng.sample(vocab,rng.randrange(5))); weights=[rng.randrange(-2,7) for _ in definitions]
    rows=[{'source':'synthetic','reference':str(j),'definition':' '.join(words),'weight':weights[j]} for j,words in enumerate(definitions)]
    want=[]
    for j,words in enumerate(definitions):
        agreement=sum(min(4,len(set(words)&set(other))) for k,other in enumerate(definitions) if k!=j); match=len(set(words)&ctx)
        want.append((str(j),weights[j]*10+min(12,agreement)+7*match,agreement,match))
    want.sort(key=lambda x:(-x[1],x[0])); cue_counts=Counter(word for j,*_ in want[:12] for word in definitions[int(j)])
    cues=tuple(sorted((w for w,c in cue_counts.items() if c>1),key=lambda w:(-cue_counts[w],w))[:8]); result=S('subject',rows,' '.join(sorted(ctx)))
    check('005-E','differential',f'rank-{i}',[(x.reference,x.score,x.agreement,x.context_match) for x in result.ranked],want)
    check('005-E','differential',f'cues-{i}',result.cues,cues)
    check('005-E','invariant',f'preserved-{i}',[x.reference for x in result.candidates],[str(j) for j in range(len(rows))])
check('005-E','rigid','empty proposal',S('x',[]).proposal,'No lexical candidate is attached for this spelling.')
check('005-E','rigid','default weights',[x.weight for x in S('x',[{'source':s,'definition':'alpha'} for s in ['Open English WordNet','Wiktionary','GCIDE','other']]).candidates],[5,3,2,1])
check('005-E','rigid','invalid weight',raises(lambda:S('x',[{'definition':'alpha','weight':'bad'}])),'ValueError')
row={'source':'synthetic','reference':'1','definition':'alpha bravo'}
check('005-E','boundary','duplicate agreement',S('x',[row,row]).ranked[0].agreement,2)
observations['005-E']={'duplicate_rows_increase_agreement':True,'float_weight_coercion':S('x',[{**row,'weight':2.9}]).candidates[0].weight,'ranking_not_truth':True}
# Negative control witnesses are explicit wrong expectations; not source mutants.
for cid,actual,wrong in [('005-B',len(B([{'term':'x'},{'term':'X'}])[0].records),1),('005-C',M.parse_features('N;N'),('N',)),('005-E',S('x',[row,row]).ranked[0].agreement,0)]:
    check(cid,'negative_control','detect wrong model',actual!=wrong,True)
summary={k:{'checks':sum(g['checks'] for g in v.values()),'passed':sum(g['passed'] for g in v.values())} for k,v in counts.items()}
checks=sum(v['checks'] for v in summary.values()); passed=sum(v['passed'] for v in summary.values())
print(json.dumps({'schema':'pub-a.lexical-bce/1','python':sys.version.split()[0],'seed':'0x005B2026','source_identities':identities,'counts':counts,'summary':summary,'checks':checks,'passed':passed,'failures':failures,'observations':observations,'promotion':'HOLD'},indent=2))
raise SystemExit(0 if checks==passed else 1)
