"""Trusted XML-observer executor checks; no model calls or benchmark score changes."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.container_executor import run_member_in_container  # noqa: E402
from differential_feedback.container_plan import ContainerPlan  # noqa: E402
from differential_feedback.xml_runtime import split_xml_observations  # noqa: E402
from differential_feedback.run_records import _audited_execution  # noqa: E402

IMPLEMENTATION_FILES = ('scripts/smoke_xml_oracles.py', 'src/differential_feedback/xml_runtime.py',
    'src/differential_feedback/container_executor.py', 'src/differential_feedback/container_transport.py',
    'src/differential_feedback/container_plan.py', 'src/differential_feedback/bounded_process.py',
    'src/differential_feedback/junit.py', 'src/differential_feedback/models.py',
    'src/differential_feedback/run_records.py')


WRAPPER = '<testsuites><testsuite hostname="private-host-value" timestamp="private-time-value"/></testsuites>'
DIRECT = '<testsuite hostname="private-host-value" timestamp="private-time-value"/>'


def xml_source(text, assertion):
    return ('import xml.etree.ElementTree as ET\n\ndef test_xml(tmp_path):\n'
            '    path = tmp_path / "report.xml"\n'
            f'    path.write_text({text!r})\n'
            '    root = ET.parse(path).getroot()\n'
            f'    {assertion}\n')


CASES = (
    ('wrapper_pass', xml_source(WRAPPER, 'assert root.tag == "testsuites"'), 'passed', 'testsuites', []),
    ('direct_suite_pass', xml_source(DIRECT, 'assert root.attrib["hostname"] == "private-host-value"'),
     'passed', 'testsuite', ['hostname', 'timestamp']),
    ('wrapper_attribute_error', xml_source(WRAPPER, 'assert root.attrib["hostname"]'), 'failed', 'testsuites', []),
    ('parse_error', xml_source('<broken', 'assert root is not None'), 'failed', None, []),
    ('no_xml', 'def test_plain():\n    assert True\n', 'passed', None, []),
    ('nested_pytest_report',
     'import subprocess\nimport sys\nimport xml.etree.ElementTree as ET\n\n'
     'def test_report(tmp_path):\n'
     '    inner = tmp_path / "test_inner.py"\n'
     '    inner.write_text("def test_inner():\\n    assert True\\n")\n'
     '    path = tmp_path / "report.xml"\n'
     '    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "--junitxml=" + str(path), str(inner)], capture_output=True, text=True)\n'
     '    assert result.returncode == 0\n'
     '    root = ET.parse(path).getroot()\n'
     '    assert root.attrib["hostname"]\n', 'failed', 'testsuites', []),
)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       default=lambda item: item.value) + '\n').encode('utf-8')


def publish(path, value):
    raw = encoded(value)
    if path.is_symlink():
        raise ValueError('linked observation output')
    if path.exists():
        if path.stat().st_size > 1_000_000 or path.read_bytes() != raw:
            raise ValueError('existing observation output differs')
        return
    with path.open('xb') as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())


def smoke(*, execute=False):
    approved = load_approved_issue(ROOT / 'config/approved_issues.json', 'pytest-dev__pytest-5692')
    files = IMPLEMENTATION_FILES
    inputs = {'version': 1, 'purpose': 'trusted executor validation, not generated-test evaluation',
              'approved_issue': asdict(approved), 'cases': CASES,
              'implementation_sha256': {file: sha256((ROOT / file).read_bytes()).hexdigest() for file in files}}
    digest = sha256(encoded(inputs)).hexdigest()
    output = ROOT / 'runs/validation' / ('v13-xml-' + digest[:16])
    preview = {'api_requests_sent': 0, 'image_pull_or_build': False, 'inputs_sha256': digest,
               'output_directory': str(output), 'cases': len(CASES), 'maximum_containers': len(CASES) * 2}
    if not execute:
        return {**preview, 'new_container_executions': 0}
    for directory in (ROOT / 'runs', ROOT / 'runs/validation', output):
        if directory.is_symlink() or directory.parent.resolve(strict=True) != directory.parent:
            raise ValueError('linked observation directory')
        directory.mkdir(exist_ok=True)
    lock = output / 'smoke.lock'
    owner = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(owner, f'pid={os.getpid()}\n'.encode('ascii'))
        publish(output / 'inputs.json', inputs)
        rows = []; new_containers = 0; record_hashes = {}
        for case_id, source, expected, tag, attributes in CASES:
            records = {}
            for profile in ('v5', 'v13'):
                path = output / f'{case_id}-{profile}.json'
                if path.is_symlink():
                    raise ValueError('linked observation record')
                if path.exists():
                    if path.stat().st_size > 100_000:
                        raise ValueError('oversized observation record')
                    record = json.loads(path.read_text(encoding='utf-8'))
                    if record['source_sha256'] != sha256(source.encode()).hexdigest() or record['profile'] != profile:
                        raise ValueError('observation record differs from fixture')
                else:
                    if any(sha256((ROOT / file).read_bytes()).hexdigest() != value
                           for file, value in inputs['implementation_sha256'].items()):
                        raise ValueError('observer implementation changed during smoke')
                    observed = run_member_in_container(ContainerPlan(approved.image_id), source,
                                                       approved.base_commit, 'target', evidence_profile=profile)
                    new_containers += 1
                    record = {'source_sha256': sha256(source.encode()).hexdigest(), 'profile': profile,
                              'execution': json.loads(encoded(asdict(observed)))}
                    publish(path, record)
                records[profile] = record['execution']
                _audited_execution(records[profile], 'target')
                record_hashes[path.name] = sha256(path.read_bytes()).hexdigest()
            before, after = records['v5'], records['v13']
            _, observations = split_xml_observations(after.get('runner_output_tail', ''))
            valid = (before['outcome'] == after['outcome'] == expected and before['exit_code'] == after['exit_code']
                     and after['exit_code'] == (0 if expected == 'passed' else 1))
            if tag is None:
                valid = valid and observations == []
            else:
                line = next(i for i, text in enumerate(source.splitlines(), 1) if '.getroot()' in text)
                valid = valid and len(observations) == 1 and observations[0]['root_tag'] == tag \
                    and observations[0]['source_line'] == line and observations[0]['root_attribute_names'] == attributes
                if tag == 'testsuites':
                    valid = valid and observations[0]['child_tags'] == ['testsuite']
            if 'private-host-value' in json.dumps(observations):
                valid = False
            row = {'case': case_id, 'verified': bool(valid), 'legacy_outcome': before['outcome'],
                   'observed_outcome': after['outcome'], 'xml_observations': observations}
            rows.append(row); print(json.dumps(row), flush=True)
        if any(sha256((ROOT / file).read_bytes()).hexdigest() != value
               for file, value in inputs['implementation_sha256'].items()):
            raise ValueError('observer implementation changed during smoke')
        summary = {**preview, 'checks_passed': all(row['verified'] for row in rows), 'results': rows,
                   'record_sha256': record_hashes}
        publish(output / 'summary.json', summary)
        return {**summary, 'new_container_executions': new_containers}
    finally:
        os.close(owner); lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    try:
        result = smoke(execute=args.execute)
        print(json.dumps(result, indent=2))
        return int(args.execute and not result['checks_passed'])
    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
        parser.error(f'XML executor check stopped: {exc}; no model request was made')


if __name__ == '__main__':
    raise SystemExit(main())
