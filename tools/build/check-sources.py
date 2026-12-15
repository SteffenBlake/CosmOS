#!/usr/bin/env python3
"""Check repository source and provisioning syntax."""
import ast
import json
from pathlib import Path
import subprocess


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def check_source_syntax(root):
    python_sources = [
        *root.glob('tools/*.py'),
        *root.glob('tools/build/*.py'),
        *root.glob('ansible/library/*.py'),
        *root.glob('packaging/kernel/*.py'),
        *root.glob('ansible/callback_plugins/*.py'),
        *[
            path for path in (root / 'bin').iterdir()
            if path.is_file() and path.read_bytes().startswith(b'#!/usr/bin/env python3')
        ],
    ]
    for path in python_sources:
        ast.parse(path.read_text(), filename=str(path))
    for path in [*root.glob('bin/*'), *root.glob('tools/build/*'), *root.glob('installer/*.sh')]:
        if path.is_file() and path.read_bytes().startswith((b'#!/usr/bin/env bash', b'#!/system/bin/sh')):
            run('bash', '-n', str(path))
    run('sh', '-n', str(root / 'system/init'))


def check_json_files(root):
    json_inputs = [
        root / 'sources.lock.json',
        root / 'global.json',
        root / 'src/Setup/packages.lock.json',
    ]
    for path in json_inputs:
        json.loads(path.read_text())


def check_ansible_syntax(root):
    for playbook in ('ansible/provision.yml', 'ansible/image.yml'):
        run(
            'docker', 'run', '--rm', '-v', f'{root}:/work:ro', '-w', '/work', 'cosmos-build',
            'ansible-playbook', '-i', 'localhost,', '-c', 'local', '--syntax-check', playbook,
        )


def main():
    root = Path(__file__).resolve().parents[2]
    check_source_syntax(root)
    check_json_files(root)
    check_ansible_syntax(root)
    print('Shell, Python, JSON and Ansible syntax checks passed.')


if __name__ == '__main__':
    main()
