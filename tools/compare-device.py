#!/usr/bin/env python3
"""Compare the generated kernel device tree with a connected phone's Android boot data."""
import os
from pathlib import Path
import subprocess

from phone import DEVICE_ARTIFACTS, acquire_boot_metadata, select_phone


def main():
    selected_device = os.environ.get('DEVICE', '')
    if selected_device:
        os.environ['ANDROID_SERIAL'] = selected_device
    serial = select_phone()
    acquire_boot_metadata(serial)
    repository = Path(__file__).resolve().parents[1]
    subprocess.run(
        [
            'docker', 'run', '--rm', '--user', f'{os.getuid()}:{os.getgid()}',
            '-v', f'{repository}:/work:ro', '-w', '/work', 'cosmos-build',
            'python3', 'upstream/pennyos/tools/check-lk-dtb.py',
            'out/kernel/mt6771-planet-cosmocom.dtb',
            str(DEVICE_ARTIFACTS / 'dtbo.img'), str(DEVICE_ARTIFACTS / 'live.dts'),
        ],
        check=True,
    )


if __name__ == '__main__':
    main()
