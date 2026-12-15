#!/usr/bin/env python3
"""Update a build prerequisite when its input contents, paths, or permissions change."""
import argparse
import hashlib
import json
from pathlib import Path

from package_files import file_identity


def describe_inputs(paths):
    inputs = {}
    for root in paths:
        if not root.exists() and not root.is_symlink():
            raise SystemExit(f'Build input is missing: {root}')
        entries = [root, *sorted(root.rglob('*'))] if root.is_dir() else [root]
        for path in entries:
            identity = file_identity(path)
            if identity is not None:
                inputs[str(path)] = identity
    return inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('paths', type=Path, nargs='*')
    parser.add_argument('--value', action='append', default=[])
    args = parser.parse_args()
    inputs = {'files': describe_inputs(args.paths), 'values': args.value}
    fingerprint = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest() + '\n'
    if args.output.is_file() and args.output.read_text() == fingerprint:
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix('.tmp')
    temporary.write_text(fingerprint)
    temporary.replace(args.output)


if __name__ == '__main__':
    main()
