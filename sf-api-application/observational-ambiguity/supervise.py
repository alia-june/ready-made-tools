"""Local report supervisor, not a hostile-code security boundary."""
import argparse,hashlib,json,pathlib,subprocess,sys
P=pathlib.Path(__file__).resolve().parent
DIGEST='732107514dabac3eff3b41885f121f362f92fafe30d937bd761a1a4581ec6891'
METRICS={'erasable_latches':{'classes':9976,'closed':True,'edges':52605,'max_hypotheses':112,'statuses':{'AMBIGUOUS':8634,'UNCERTAIN':1342}},'retained_latches':{'classes':9976,'closed':True,'edges':23380,'max_hypotheses':28,'statuses':{'AMBIGUOUS':4608,'FAULTED_OBSERVATION':573,'MODEL_CONSISTENT_ONLY':1,'PENDING':768,'UNCERTAIN':4026}}}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def parse(raw):
    if len(raw)>1_000_000:raise ValueError('oversized report')
    return json.loads(raw,object_pairs_hook=unique)
def same(x,y):
    if type(x) is not type(y):return False
    if type(y) is dict:return x.keys()==y.keys() and all(same(x[k],v) for k,v in y.items())
    return x==y
def accepted(code,r):
    if type(code) is not int or code!=0 or type(r) is not dict:return False
    checks=r.get('checks')
    return (type(checks) is dict and len(checks)==37 and all(x is True for x in checks.values()) and hashlib.sha256('\n'.join(sorted(checks)).encode()).hexdigest()==DIGEST and same({k:v for k,v in r.items() if k!='checks'},dict(passed=37,total=37,worlds=328,scope='R21_FIXED_CATALOG_FAULT_ENVELOPES_ONLY',production_gate='LOCKED',metrics=METRICS)))
def invoke(*args,opt=False):
    try:
        q=subprocess.run([sys.executable,'-I','-B',*(['-O'] if opt else []),str(P/'harness_r21.py'),*args],cwd=P,capture_output=True,timeout=60)
        return q.returncode,parse(q.stdout)
    except (ValueError,UnicodeError,subprocess.TimeoutExpired):return -1,None
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--self-test',action='store_true');args=ap.parse_args();code,r=invoke();ok=accepted(code,r);controls={}
    if args.self_test and ok:
        for m in ('choose_latest','grant_budget'):
            c,x=invoke('--mutant',m);controls[m]=c==1 and type(x) is dict and x['passed']<x['total'] and not accepted(c,x)
        c,x=invoke('--limit','1');controls['cap']=c==1 and type(x) is dict and not x['metrics']['retained_latches']['closed'] and not accepted(c,x)
        c,x=invoke(opt=True);controls['optimized']=not accepted(c,x)
        controls['empty']=not accepted(0,{})
        controls['bad_exit']=not accepted(1,r)
        checks=dict(r['checks']);k=next(iter(checks));checks[k]=1;controls['non_boolean']=not accepted(0,dict(r,checks=checks));checks.pop(k);checks['substituted']=True;controls['substituted_name']=not accepted(0,dict(r,checks=checks))
        controls['wrong_metric_type']=not accepted(0,dict(r,worlds=328.0))
        try:parse(b'{"x":true,"x":false}');controls['duplicate_key']=False
        except ValueError:controls['duplicate_key']=True
    out=dict(accepted=ok and (not args.self_test or len(controls)==10 and all(controls.values())),report=r,controls=controls);print(json.dumps(out,sort_keys=True,indent=2));sys.exit(0 if out['accepted'] else 1)
if __name__=='__main__':main()
