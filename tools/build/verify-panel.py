#!/usr/bin/env python3
"""Verify that the port contains only the active, pinned vendor init sequence."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import urllib.request


def cache_vendor_panel_source(root, vendor):
    cache = root / 'build' / f'vendor-panel-{vendor["panel_source_sha256"]}.c'
    cache.parent.mkdir(exist_ok=True)
    if not cache.exists():
        url = vendor['url'].replace('https://github.com/', 'https://raw.githubusercontent.com/')
        source_url = '/'.join((url, vendor['commit'], vendor['panel_source']))
        with urllib.request.urlopen(source_url, timeout=30) as response:
            source = response.read()
        cache.write_bytes(source)
    return cache


def read_verified_vendor_panel_source(cache, expected_sha256):
    source_bytes = cache.read_bytes()
    if hashlib.sha256(source_bytes).hexdigest() != expected_sha256:
        raise SystemExit('Vendor source checksum mismatch')
    return source_bytes.decode()


def preprocess_initialization_table(source):
    match = re.search(r'static struct LCM_setting_table init_setting\[\] = \{(.*?)\n\};', source, re.S)
    if not match:
        raise SystemExit('Vendor init table not found')
    active = subprocess.run(
        ['cc', '-E', '-P', '-x', 'c', '-'],
        input=match[1],
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    return active


def parse_initialization_entries(active):
    entries = []
    pattern = r'\{\s*(0x[0-9a-fA-F]+|REGFLAG_\w+)\s*,\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*\{([^}]*)\}\s*\}'
    for panel_command, parameter_count_text, parameter_text in re.findall(pattern, active):
        parameter_count = int(parameter_count_text, 0)
        parameter_values = [int(value.strip(), 0) for value in parameter_text.split(',') if value.strip()]
        if panel_command == 'REGFLAG_DELAY':
            entries.append(f'DELAY({parameter_count}),')
        elif panel_command == 'REGFLAG_END_OF_TABLE':
            pass
        elif panel_command.startswith('0x') and parameter_count == len(parameter_values):
            entries.append('CMD(' + panel_command.lower() + ''.join(', 0x%02x' % x for x in parameter_values) + '),')
        else:
            raise SystemExit(f'Unexpected vendor table entry: {panel_command}')
    return entries


def main():
    root = Path(__file__).resolve().parents[2]
    vendor = json.loads((root / 'sources.lock.json').read_text())['vendor']
    source_path = cache_vendor_panel_source(root, vendor)
    source = read_verified_vendor_panel_source(source_path, vendor['panel_source_sha256'])
    entries = parse_initialization_entries(preprocess_initialization_table(source))
    actual = [
        line.strip()
        for line in (root / 'hardware/nt36672-init.h').read_text().splitlines()
        if line.strip().startswith(('CMD(', 'DELAY('))
    ]
    if entries != actual:
        raise SystemExit('Ported panel sequence differs from the active vendor sequence')
    print(f'Panel init sequence verified against pinned vendor source: {len(entries)} commands/delays.')


if __name__ == '__main__':
    main()
