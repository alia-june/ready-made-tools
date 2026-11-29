"""Fixed text-only recipe checks. Fresh example code under the root MIT license.

Runs only the shipped text packages in disposable copies. Does not execute
generated Python, import image tooling, install dependencies or dispatch actions.
"""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


BRIEF = 'Draft a release note; do not publish it.'
REVISED_BRIEF = 'Draft a release note; do not send it.'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[1]
    env = {k: v for k, v in os.environ.items() if k.upper() not in ('PYTHONPATH', 'PYTHONHOME')}
    recipes = []
    with tempfile.TemporaryDirectory(prefix='text-recipes-') as scratch:
        root = Path(scratch)
        for package in ('code-lexigraph', 'nlp-offline-interpreter'):
            require((repo / package).is_dir(), 'Run from a checkout containing both text kits.')
            shutil.copytree(repo / package, root / package)

        def run(package, arguments, expected=0):
            child_env = env.copy()
            if package == 'nlp-offline-interpreter':
                child_env['PYTHONPATH'] = str(root / package / 'src')
            result = subprocess.run(
                [sys.executable, '-B', '-S', *arguments],
                cwd=root / package, env=child_env, capture_output=True,
                text=True, encoding='utf-8', timeout=10,
            )
            require(result.returncode == expected, 'Unexpected exit: ' + str(result.returncode))
            return result

        def no_authority(value):
            require(value['authority_effect'] == 'NONE', 'Unexpected authority effect')
            require(value['execution_allowed'] is False, 'Unexpected execution permission')

        def basic(text):
            result = json.loads(run('nlp-offline-interpreter', ['-m', 'nlp_offline_interpreter', '--basic', text]).stdout)
            no_authority(result)
            candidate = result['candidates'][0]
            require(candidate['operation'] == 'text.analyze', 'Unexpected basic operation')
            for token in candidate['arguments']['tokens']:
                require(text[token['start']:token['end']] == token['text'], 'Token/span mismatch')
            require(result['source_sha256'] == digest(text.encode('utf-8')), 'Source hash mismatch')
            return result

        original, revised = basic(BRIEF), basic(REVISED_BRIEF)
        require(original['source_sha256'] != revised['source_sha256'], 'Changed brief lost its identity')
        recipes.append({'recipe': '01-inspect-a-brief', 'status': 'PASS',
                        'token_count': original['candidates'][0]['arguments']['token_count'],
                        'source_length': len(BRIEF), 'changed_text_has_different_hash': True,
                        'interpretation': 'Surface analysis only; no inferred publication permission'})

        code = (
            "from nlp_offline_interpreter.core import Interpreter, canonical_json; "
            "print(canonical_json(Interpreter(()).interpret('Draft a release note; do not publish it.', "
            "metadata={'authority_context': {'operator': 'approved'}})))"
        )
        unresolved = json.loads(run('nlp-offline-interpreter', ['-c', code]).stdout)
        no_authority(unresolved)
        require(unresolved['status'] == 'unparsed' and unresolved['candidates'] == [], 'Unsupported request became a candidate')
        require(bool(unresolved['unresolved']), 'Uncertainty disappeared')
        require(unresolved['metadata']['authority_context']['operator'] == 'approved', 'Metadata was not preserved')
        recipes.append({'recipe': '02-preserve-uncertainty', 'status': 'PASS',
                        'result_status': unresolved['status'], 'candidate_count': 0,
                        'claimed_approval_is_opaque_metadata': True})

        integration = json.loads(run('nlp-offline-interpreter', ['-m', 'nlp_offline_interpreter', '--check-integration'], 4).stdout)
        no_authority(integration)
        require(integration['available'] is False, 'Standalone environment has unexpected integration')
        require(set(integration['missing_modules']) == {'lexicon_core.tasks', 'omni_cli', 'wordnet_lexicon'}, 'Unexpected missing-module set')
        normal = run('nlp-offline-interpreter', ['-m', 'nlp_offline_interpreter', BRIEF], 4)
        no_authority(json.loads(normal.stderr))
        require(json.loads(normal.stderr)['status'] == 'unavailable' and not normal.stdout.strip(), 'Unexpected suite response channel')
        recipes.append({'recipe': '03-analysis-versus-integration', 'status': 'PASS',
                        'basic_exit': 0, 'integration_exit': 4, 'suite_exit': 4,
                        'integration_channel': 'stdout', 'suite_error_channel': 'stderr'})

        package = root / 'code-lexigraph'
        bundle = json.loads((package / 'examples/minimal.bundle.json').read_text(encoding='utf-8'))
        constructed = json.loads(run('code-lexigraph', ['-m', 'code_lexigraph', 'examples/minimal.bundle.json']).stdout)
        ast.parse(constructed['python'])
        nodes = {n['id'] for n in bundle['graph']['nodes']}
        require(constructed['trace'] == [dict(link, generated=constructed['spans'][link['blueprint']]) for link in bundle['construction_links']], 'Trace differs from declarations')
        for entry in constructed['trace']:
            require(entry['code'] in nodes and set(entry['meanings']) <= nodes, 'Trace references unknown record')
            require(1 <= entry['generated']['start'] <= entry['generated']['end'] <= len(constructed['python'].splitlines()), 'Invalid generated range')
            require(entry['blueprint'] in constructed['inverse'][entry['code']], 'Inverse trace missing')
        require(not (package / 'example.py').exists(), 'Inspection unexpectedly created output')
        recipes.append({'recipe': '04-trace-a-design', 'status': 'PASS',
                        'profile': bundle['profile'], 'trace': constructed['trace'],
                        'generated_source_executed': False})

        pending = copy.deepcopy(bundle)
        pending['bindings']['survivor']['status'] = 'unresolved'
        (package / 'pending.bundle.json').write_text(json.dumps(pending), encoding='utf-8')
        refused = run('code-lexigraph', ['-m', 'code_lexigraph', 'pending.bundle.json', '--out', 'pending-output'], 2)
        require('unresolved binding: survivor' in refused.stderr, 'Unexpected refusal reason')
        require(not (package / 'pending-output').exists(), 'Refused construction created output')
        existing = package / 'existing-output'; existing.mkdir()
        for name in ('example.py', 'CONTRACT.md', 'TRACE.json'):
            (existing / name).write_bytes(('synthetic existing ' + name).encode('utf-8'))
        before = {p.name: digest(p.read_bytes()) for p in existing.iterdir()}
        run('code-lexigraph', ['-m', 'code_lexigraph', 'examples/minimal.bundle.json', '--out', 'existing-output'], 2)
        after = {p.name: digest(p.read_bytes()) for p in existing.iterdir()}
        require(before == after, 'Existing output bytes changed')
        recipes.append({'recipe': '05-refuse-missing-decisions', 'status': 'PASS',
                        'unresolved_exit': 2, 'existing_output_exit': 2,
                        'existing_files_preserved': len(before), 'new_output_on_refusal': False})

    print(json.dumps({'status': 'PASS', 'recipes_passed': len(recipes), 'recipes': recipes,
                      'python': sys.version.split()[0], 'platform': sys.platform,
                      'scope': 'Synthetic text/JSON; fixed commands in temporary package copies; no image tools or generated-code execution'}, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({'status': 'FAILED', 'error_type': type(exc).__name__, 'detail': str(exc)}))
        raise SystemExit(1)
