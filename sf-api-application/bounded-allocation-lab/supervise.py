"""Pinned report and real source mutants; no sandbox or independent assurance."""
import hashlib,json,subprocess,sys,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
PIN='c381b364a1ad4629bb3ca50d57e20dad5c450dbd7b630a7b95d5a5d372f93ab2'
def accepted(code,raw):
    return type(code) is int and code==0 and type(raw) is bytes and len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==PIN
def invoke(root,opt=False):
    try:
        p=subprocess.run([sys.executable,'-I','-B',*(['-O'] if opt else []),str(root/'harness.py')],cwd=root,capture_output=True,timeout=45)
        return p.returncode,p.stdout
    except subprocess.TimeoutExpired: return -1,b''
MUTATIONS={
    'inflate_budget':('self.free-=p; self.claims[a]=p','self.claims[a]=p','schedule/'),
    'erase_observations':('self.retired.add(p); return','self.retired.add(p); self.seen.clear(); return','schedule/'),
    'erase_hold':('self.retired.add(p); return','self.retired.add(p); self.reasons.clear(); return','schedule/'),
    'ignore_duplicate':("if self.seen[key]==p: return 'DUPLICATE'","if self.seen[key]==p: return 'REJECTED'",'schedule/'),
    'erase_marker':('self.reasons.add(cmd.payload.kind.value.upper())','pass','budget/'),
    'accept_stale':("return 'STALE_OR_FOREIGN'",'pass','ingress/'),
    'grant_authority':('authority: bool=False\n    effects','authority: bool=True\n    effects','schedule/'),
    'resurrect_claim':('a in self.claims or a in self.retired or','a in self.claims or','claims/'),
}
def mutate(name,old,new,prefix):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for f in ('allocation.py','composition.py','mechanisms.py','harness.py'):shutil.copyfile(P/f,root/f)
        src=(root/'allocation.py').read_text()
        if src.count(old)!=1:return False,0
        (root/'allocation.py').write_text(src.replace(old,new))
        code,raw=invoke(root)
        try:failed=json.loads(raw)['failed']
        except (ValueError,KeyError,TypeError):failed=[]
        return code==1 and not accepted(code,raw) and type(failed) is list and any(type(x) is str and x.startswith(prefix) for x in failed),len(failed)
def main():
    code,raw=invoke(P);ok=accepted(code,raw); controls={};counts={}
    if ok and '--self-test' in sys.argv:
        for name,(old,new,prefix) in MUTATIONS.items(): controls[name],counts[name]=mutate(name,old,new,prefix)
        oc,orr=invoke(P,True);controls['optimized_equivalence']=accepted(oc,orr) and orr==raw
        controls.update(empty=not accepted(0,b''),wrong_exit=not accepted(1,raw),wrong_exit_type=not accepted(False,raw),truncated=not accepted(0,raw[:-1]),oversize=not accepted(0,b' '*65537),timeout_status=not accepted(-1,b''),changed_inventory=not accepted(0,raw.replace(b'f5c229cf464f36bc8784b00dbdb7bc7534f0653f396233cd7d4c0e75ff449d60',b'0000000000000000000000000000000000000000000000000000000000000000')),inflated_passes=not accepted(0,raw.replace(b'10054',b'10055')))
    result=ok and ('--self-test' not in sys.argv or len(controls)==17 and all(controls.values()))
    print(json.dumps(dict(accepted=result,controls=controls,mutation_failures=counts,report=json.loads(raw) if ok else None),indent=2,sort_keys=True));sys.exit(0 if result else 1)
if __name__=='__main__':main()
