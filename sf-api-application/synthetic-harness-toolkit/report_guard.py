"""Strict local report comparison. Trusted programs only; not a sandbox."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

MAX_REPORT = 2_000_000

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result

def parse_report(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_REPORT:
        raise ValueError('report size/type')
    def reject_constant(value):
        raise ValueError('nonfinite value')
    report = json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject_constant)
    if type(report) is not dict or set(report) != {'checks', 'total', 'passed', 'complete'}:
        raise ValueError('report schema')
    checks = report['checks']
    if type(checks) is not dict or not checks or not all(type(k) is str and k and type(v) is bool for k,v in checks.items()):
        raise ValueError('check schema')
    if any(type(report[k]) is not int for k in ('total','passed')) or type(report['complete']) is not bool:
        raise ValueError('metric type')
    if report['total'] != len(checks) or report['passed'] != sum(checks.values()):
        raise ValueError('metric mismatch')
    return report

def accept(code, raw, expected):
    if type(code) is not int or code != 0 or type(expected) is not tuple or not expected or any(type(k) is not str or not k for k in expected) or len(set(expected)) != len(expected):
        return False
    try:
        report = parse_report(raw)
    except (ValueError, UnicodeError, RecursionError):
        return False
    return report['complete'] is True and set(report['checks']) == set(expected) and all(report['checks'].values())

def invoke(script, expected, timeout=30, optimized=False):
    """A timeout is not process isolation; only use on reviewed trusted code."""
    script = Path(script).resolve(strict=True)
    try:
        result = subprocess.run([sys.executable,'-I','-B',*(['-O'] if optimized else []),str(script)], cwd=script.parent, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return False, None
    if not accept(result.returncode, result.stdout, expected):
        return False, None
    return True, hashlib.sha256(result.stdout).hexdigest()
