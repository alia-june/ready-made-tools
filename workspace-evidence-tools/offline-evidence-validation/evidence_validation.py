"""Offline functions extracted from DWSK harness_support.py; no execution or I/O."""
from __future__ import annotations
import json
import re


class HarnessError(RuntimeError):
    def __init__(self,code,message,details=None):
        super().__init__(message)
        self.code=code
        self.details=details or {}


def check(condition,code='INVALID_RESULT',message='Harness validation failed'):
    if not condition: raise HarnessError(code,message)


def run_id(value):
    check(type(value) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',value) is not None,
          'INVALID_RUN_ID','Run ID must contain only ASCII letters, digits, hyphen or underscore')
    return value


def strict_json(text,code='INVALID_RESULT'):
    def pairs(items):
        value={}
        for key,item in items:
            check(key not in value,code,'Duplicate JSON field')
            value[key]=item
        return value
    def constant(value): raise HarnessError(code,'Non-finite JSON constant')
    try: return json.loads(text,object_pairs_hook=pairs,parse_constant=constant)
    except (ValueError,TypeError,UnicodeError) as exc: raise HarnessError(code,'Malformed JSON evidence') from exc


def integer(value,expected=None,code='INVALID_RESULT'):
    check(type(value) is int and value>=0,code,'Counter must be a nonnegative integer, excluding bool')
    if expected is not None: check(value==expected,code,'Unexpected counter value')
    return value


def runtime_report(value):
    check(type(value) is dict,'INVALID_RESULT','Runtime report must be an object')
    check(value.get('ok') is True,'INVALID_RESULT','Runtime verification did not report Boolean true')
    integer(value.get('event_count'));integer(value.get('record_count'))
    check(type(value.get('logical_digest')) is str and re.fullmatch('[0-9a-f]{64}',value['logical_digest']) is not None,
          'INVALID_RESULT','Invalid logical digest')
    return value


def snapshot_report(value,valid=True):
    check(type(value) is dict,'INVALID_RESULT','Snapshot report must be an object')
    check(type(value.get('manifest_digest_matches_quorum')) is bool,'INVALID_RESULT','Manifest-match flag must be Boolean')
    if valid:
        check(value['manifest_digest_matches_quorum'] is True,'INVALID_RESULT','Manifest does not match quorum')
        check(type(value.get('quorum_kinds')) is list and len(value['quorum_kinds'])==3 and
              set(value['quorum_kinds'])=={'sqlite','jsonl','xml'},'INVALID_RESULT','Invalid representation set')
        check(type(value.get('quorum_digest')) is str and re.fullmatch('[0-9a-f]{64}',value['quorum_digest']) is not None,
              'INVALID_RESULT','Invalid quorum digest')
    else:
        check('quorum_digest' in value,'INVALID_RESULT','Snapshot report is missing quorum_digest')
        check(value['quorum_digest'] is None and value['manifest_digest_matches_quorum'] is False,
              'INVALID_RESULT','Damaged snapshot unexpectedly has quorum')
    return value


def units(text,expected,success=True):
    text=text.replace('\r\n','\n').replace('\r','\n')
    text=re.sub(r'\x1b\[[0-9;]*m','',text)
    totals=re.findall(r'^Ran ([0-9]+) tests?(?: in [^\r\n]+)?\s*$',text,re.M)
    outcomes=re.findall(r'^(OK(?: \([^\r\n]*\))?|FAILED(?: \([^\r\n]*\))?)\s*$',text,re.M)
    rows=re.findall(r'^test[^\r\n]*? \.\.\. (ok|FAIL|ERROR|skipped[^\r\n]*|expected failure|unexpected success)\s*$',text,re.M)
    check(len(totals)==1 and len(outcomes)==1,'INVALID_RESULT','Missing or contradictory unit summary')
    integer(int(totals[0]),expected)
    check(len(rows)==expected,'INVALID_RESULT','Unit status rows do not match executed total')
    counts={'executed':expected,'passed':rows.count('ok'),'failures':rows.count('FAIL'),
            'errors':rows.count('ERROR'),'skipped':sum(r.startswith('skipped') for r in rows),
            'expected_failures':rows.count('expected failure'),'unexpected_successes':rows.count('unexpected success')}
    good=counts['passed']==expected and outcomes[0]=='OK'
    if success: check(good,'INVALID_RESULT','Unit results contain failure, error, skip or contradictory status')
    return {**counts,'success':good}


def self_checks(text):
    text=text.replace('\r\n','\n').replace('\r','\n')
    totals=re.findall(r'^([0-9]+)/([0-9]+) checks passed\s*$',text,re.M)
    passed=re.findall(r'^PASS\s+[^\r\n]+$',text,re.M)
    failed=re.findall(r'^FAIL(?:\s|$)',text,re.M)
    check(len(totals)==1 and tuple(map(int,totals[0]))==(7,7) and len(passed)==7 and not failed,
          'INVALID_RESULT','Self-check transcript is incomplete or contradictory')
    return {'executed':7,'passed':7,'failures':0,'errors':0,'skipped':0,'success':True}


def probe(value):
    code='INVALID_EVIDENCE'
    required={'processes','published_generations','all_three_formats_valid','runtime_logical_state_unchanged',
              'latest_references_complete_generation','temporary_files_remaining'}
    check(type(value) is dict and set(value)==required,code,'Probe fields are missing or unrecognized')
    integer(value['processes'],4,code);integer(value['published_generations'],12,code);integer(value['temporary_files_remaining'],0,code)
    for key in ('all_three_formats_valid','runtime_logical_state_unchanged','latest_references_complete_generation'):
        check(value[key] is True,code,'Probe failed: '+key)
    return value


def status_for(error):
    return 'INCOMPLETE' if error.code in {'WORKER_TIMEOUT','CLEANUP_INCOMPLETE'} else 'ERROR' if error.code in {'IO_ERROR','CONTAINMENT_ERROR','CAPTURE_ERROR','RUN_CONFLICT'} else 'FAIL'
