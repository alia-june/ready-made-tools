"""Fail-closed local supervisor; not an independent security boundary."""
import argparse,hashlib,json,pathlib,subprocess,sys,os
P=pathlib.Path(__file__).resolve().parent
EXPECTED_NAME_DIGEST='884332460dab83f6f2c1d53c1f8c7b4e86b4447a118f75022f07efc8576e102b'
COUNTS=dict(passed=4107,total=4107,states=656,normal_states=82,transitions=12464,crash_cuts=1224,rollback_checks=1152,stale_intent_countermodels=72)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def parse(raw):
    if len(raw)>2_000_000:raise ValueError('oversized report')
    return json.loads(raw,object_pairs_hook=unique)
def accepted(code,r):
    if type(code) is not int or code!=0 or type(r) is not dict:return False
    c=r.get('checks')
    return (type(c) is dict and len(c)==4107 and all(v is True for v in c.values()) and hashlib.sha256('\n'.join(sorted(c)).encode()).hexdigest()==EXPECTED_NAME_DIGEST and all(type(r.get(k)) is int and r[k]==v for k,v in COUNTS.items()) and r.get('scope')=='R20_FIXED_CATALOG_SYNTHETIC_ONLY' and r.get('production_gate')=='LOCKED' and r.get('graph_closed') is True and r.get('mismatches')==[])
def invoke(*args,opt=False):
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONOPTIMIZE','PYTHONPATH','PYTHONHOME')}
    try:
        q=subprocess.run([sys.executable,'-I','-B',*(['-O'] if opt else []),str(P/'harness_r20.py'),*args],cwd=P,env=env,capture_output=True,timeout=120)
        return q.returncode,parse(q.stdout)
    except (subprocess.TimeoutExpired,ValueError,UnicodeError):return -1,None
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--self-test',action='store_true');a=ap.parse_args()
    code,r=invoke();ok=accepted(code,r); controls={}
    if a.self_test and ok:
        for mutant in ('early_ack','skip_head','uncrash'):
            c,m=invoke('--mutant',mutant);controls[mutant]=c==1 and type(m) is dict and m['passed']<m['total'] and not accepted(c,m)
        c,m=invoke('--limit','10');controls['cap']=c==1 and type(m) is dict and m['graph_closed'] is False and not accepted(c,m)
        c,m=invoke(opt=True);controls['optimized']=not accepted(c,m)
        controls['empty']=not accepted(0,{})
        controls['bad_exit']=not accepted(1,r)
        controls['non_bool']=not accepted(0,dict(r,checks=dict(r['checks'],initial=1)))
        checks=dict(r['checks']);checks.pop('initial');checks['forged']=True
        controls['substituted_name']=not accepted(0,dict(r,checks=checks))
        controls['wrong_count_type']=not accepted(0,dict(r,states=656.0))
        try:parse(b'{"x":true,"x":false}');controls['duplicate_key']=False
        except ValueError:controls['duplicate_key']=True
    result=dict(accepted=ok and (not a.self_test or len(controls)==11 and all(controls.values())),report=r,controls=controls)
    print(json.dumps(result,sort_keys=True,indent=2));sys.exit(0 if result['accepted'] else 1)
if __name__=='__main__':main()
