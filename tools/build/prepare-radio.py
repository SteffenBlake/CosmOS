#!/usr/bin/env python3
"""Import the pinned vendor radio sources and apply PennyOS's mainline port."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/work')
VENDOR_CHECKOUT = ROOT / 'build/vendor-radio'
RADIO_BUILD_DIRECTORY = ROOT / 'build/radio'
PATCH = ROOT / 'upstream/pennyos/kernel/connectivity/pennyos-conn.patch'


def git(directory, *arguments):
    subprocess.run(['git', '-C', str(directory), *arguments], check=True)


def calculate_source_signature(vendor_commit, patches):
    patch_digest = hashlib.sha256()
    for patch in patches:
        patch_digest.update(patch.name.encode())
        patch_digest.update(patch.read_bytes())
    return vendor_commit + ':' + patch_digest.hexdigest()


def prepare_vendor_checkout(vendor, paths):
    if not (VENDOR_CHECKOUT / '.git').exists():
        subprocess.run(
            [
                'git', 'clone', '--filter=blob:none', '--sparse', '--no-checkout',
                vendor['url'], str(VENDOR_CHECKOUT),
            ],
            check=True,
        )
    git(VENDOR_CHECKOUT, 'sparse-checkout', 'set', *('drivers/misc/mediatek/' + path for path in paths))
    git(VENDOR_CHECKOUT, 'checkout', '--detach', vendor['commit'])


def stage_patched_radio_sources(paths, patches):
    # This directory contains only imported build inputs and compiler outputs.
    if RADIO_BUILD_DIRECTORY.exists():
        shutil.rmtree(RADIO_BUILD_DIRECTORY)
    RADIO_BUILD_DIRECTORY.mkdir()
    for path in paths:
        destination = path if path in ('connectivity', 'btif') else 'vendor-include/' + path
        shutil.copytree(VENDOR_CHECKOUT / 'drivers/misc/mediatek' / path, RADIO_BUILD_DIRECTORY / destination)
    for path in ('gen2', 'gen4', 'gen4m', 'gen4-mt7668'):
        shutil.rmtree(RADIO_BUILD_DIRECTORY / 'connectivity/wlan/core' / path, ignore_errors=True)
    shutil.rmtree(RADIO_BUILD_DIRECTORY / 'connectivity/bt/mt76xx', ignore_errors=True)
    git(RADIO_BUILD_DIRECTORY, 'init', '-q')
    for patch in patches:
        git(RADIO_BUILD_DIRECTORY, 'apply', '--whitespace=nowarn', str(patch))


def main():
    vendor = json.loads((ROOT / 'sources.lock.json').read_text())['vendor']
    patches = [PATCH, *sorted((ROOT / 'hardware/radio').glob('*.patch'))]
    signature = calculate_source_signature(vendor['commit'], patches)
    stamp = RADIO_BUILD_DIRECTORY / '.cosmos-source'
    if stamp.exists() and stamp.read_text() == signature:
        return
    paths = ['connectivity', 'btif', 'include', 'base/power/include', 'emi']
    prepare_vendor_checkout(vendor, paths)
    stage_patched_radio_sources(paths, patches)
    stamp.write_text(signature)


if __name__ == '__main__':
    main()
