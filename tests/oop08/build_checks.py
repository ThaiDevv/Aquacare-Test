"""Run OOP-08 build/contract checks in a disposable copy; never edit the source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from datetime import datetime


def now():
    return datetime.now().astimezone().isoformat()


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True)
    parser.add_argument('--sha', required=True)
    parser.add_argument('--evidence', required=True)
    args = parser.parse_args()
    source, out = Path(args.source).resolve(), Path(args.evidence).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='aquacare-oop08-'))
    for directory in ['web', 'contracts']:
        shutil.copytree(source / directory, work / directory,
                        ignore=shutil.ignore_patterns('node_modules', 'dist', '.git', '.env.local'))
    web = work / 'web'
    (web / '.env.local').write_text('VITE_KONG_BASE_URL=http://localhost:8000\n')
    summary = {'sha': args.sha, 'source': str(source), 'work': str(work), 'started': now(), 'commands': []}

    def command(name, argv, expected=0):
        started = now()
        result = subprocess.run(argv, cwd=web, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (out / f'{name}.log').write_text(f'Started: {started}\nCommand: {argv!r}\n' + result.stdout + f'\nExit code: {result.returncode}\nFinished: {now()}\n')
        record = {'name': name, 'started': started, 'finished': now(), 'exit_code': result.returncode}
        summary['commands'].append(record)
        (out / 'build-results.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False))
        print(json.dumps(record), flush=True)
        if expected == 0 and result.returncode != 0:
            raise RuntimeError(f'{name} failed; see log')
        return result

    command('00-npm-ci', ['npm', 'ci'])
    jar = source / 'web/node_modules/@openapitools/openapi-generator-cli/versions/7.14.0.jar'
    if jar.exists():
        destination = web / 'node_modules/@openapitools/openapi-generator-cli/versions/7.14.0.jar'
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(jar, destination)
    command('00-gen-api', ['npm', 'run', 'gen:api'])
    summary['strict'] = bool(re.search(r'"strict"\s*:\s*true', (web / 'tsconfig.app.json').read_text()))
    summary['api_classes'] = sorted(p.stem for p in (web / 'src/api/generated/apis').glob('*Api.ts'))
    command('01-typecheck', ['npm', 'run', 'typecheck'])
    command('01-build', ['npm', 'run', 'build'])
    schema = work / 'contracts/openapi.yaml'
    original = schema.read_bytes()
    generated = web / 'src/api/generated'
    baseline_hashes = hashes(generated)
    fixture = web / 'src/qa-oop14-typecheck.ts'
    fixture.write_text("import type { PondCreate } from './api/generated';\nexport const pondName: PondCreate['pondName'] = 'Ao QA';\n")
    command('05-baseline', ['npm', 'run', 'build'])
    try:
        text = original.decode()
        changed, count = re.subn(r'(    PondCreate:\n.*?pondName: \{ type: )string( \})', r'\1integer\2', text, count=1, flags=re.S)
        if count != 1:
            raise RuntimeError('Cannot find exactly one PondCreate.pondName')
        schema.write_text(changed)
        command('05-gen-integer', ['npm', 'run', 'gen:api'])
        negative = command('05-negative-build', ['npm', 'run', 'build'], expected='failure')
        summary['negative_expected_error'] = negative.returncode != 0 and bool(re.search(r'qa-oop14-typecheck.ts.*TS2322', negative.stdout)) and "Type 'string' is not assignable to type 'number'" in negative.stdout
    finally:
        schema.write_bytes(original)
        command('05-gen-restored', ['npm', 'run', 'gen:api'])
        command('05-restored-build', ['npm', 'run', 'build'])
        fixture.unlink(missing_ok=True)
    summary['schema_restored'] = schema.read_bytes() == original
    summary['generated_restored'] = hashes(generated) == baseline_hashes
    summary['generated_hashes'] = baseline_hashes
    summary['finished'] = now()
    summary['passed'] = all([summary['strict'], len(summary['api_classes']) == 7, summary['negative_expected_error'], summary['schema_restored'], summary['generated_restored']])
    (out / 'build-results.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    (out / 'work-path.txt').write_text(str(work))
    if not summary['passed']:
        raise SystemExit('Build/contract criteria failed; inspect build-results.json')


if __name__ == '__main__':
    main()
