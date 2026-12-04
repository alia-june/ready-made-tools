#!/usr/bin/env python3
"""Compose structural archive verification and independent policy evaluation.
Read-only; no extraction. Re-read is bound to the digest of the verified snapshot.
"""
import argparse
import json
import sys
import struct
import archive_verifier as archive
from policy_verifier import evaluate

def verify(filename, **pins):
    structural=archive.verify(filename,**pins)
    raw=archive.read_archive(filename)
    archive.require(archive.sha(raw)==structural['archive_sha256'],'archive changed between instruments')
    members=archive.parse_zip(raw)
    files={name[7:]:data for name,data in members.items() if name.startswith('corpus/')}
    policy=evaluate(files,pins['owner'])
    claimed=archive.decode(files['validation.json'])
    count_match=type(claimed.get('source_count')) is int and claimed['source_count']==policy['source_count']
    agreement=policy['status']==claimed['status'] and count_match
    return {'schema':'discovery.composed-verification/0.1','status':'POLICY_CONSISTENT' if agreement and policy['status']=='PASS' else 'UNRESOLVED' if policy['status']=='UNRESOLVED' else 'FAIL','archive_sha256':structural['archive_sha256'],'archive':structural,'policy':policy,'original_claim_agrees':agreement,'source_count_agrees':count_match,'discovery_predicates_reexecuted':True,'independent_witness_authenticated':False,'authority':'NONE_CONFERRED','production_clearance':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--owner',required=True);p.add_argument('--destination',required=True);p.add_argument('--history-sha256',required=True);p.add_argument('--expected-tip',required=True);p.add_argument('--record-sha256',required=True);p.add_argument('--archive-sha256');a=p.parse_args()
    try:r=verify(a.archive,owner=a.owner,destination=a.destination,history_pin=a.history_sha256,tip=a.expected_tip,record_pin=a.record_sha256,archive_pin=a.archive_sha256)
    except OSError as e:r={'status':'UNRESOLVED','error':str(e),'authority':'NONE_CONFERRED'}
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,struct.error) as e:r={'status':'FAIL','error':str(e),'authority':'NONE_CONFERRED'}
    print(json.dumps(r,indent=2));return {'POLICY_CONSISTENT':0,'FAIL':1,'UNRESOLVED':2}[r['status']]
if __name__=='__main__':sys.exit(main())
