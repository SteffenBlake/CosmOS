#!/usr/bin/env python3
"""Install a packaged Cosmo kernel into the labelled Linux boot slot."""
import fcntl
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

SUPPORT = Path('/usr/lib/cosmos/kernel')
BLOCK_SIZE_IOCTL = 0x80081272


def require_linux_boot_slot():
    compatible = Path('/sys/firmware/devicetree/base/compatible').read_bytes().split(b'\0')
    if b'planet,cosmocom' not in compatible:
        raise SystemExit('Kernel boot installation requires a Cosmo Communicator.')
    target = Path('/dev/disk/by-partlabel/DEBIAN_KDE').resolve(strict=True)
    if not stat.S_ISBLK(target.stat().st_mode):
        raise SystemExit('DEBIAN_KDE must identify a block device.')
    properties = dict(
        line.split('=', 1)
        for line in (Path('/sys/class/block') / target.name / 'uevent').read_text().splitlines()
        if '=' in line
    )
    if properties.get('PARTNAME') != 'DEBIAN_KDE' or properties.get('PARTN') not in ('41', '42'):
        raise SystemExit('DEBIAN_KDE does not identify a supported Linux boot slot.')
    return target


def save_boot_backup(contents):
    backup = Path('/var/lib/cosmos/boot-backup.img')
    backup.parent.mkdir(parents=True, exist_ok=True)
    temporary = backup.with_suffix('.tmp')
    with temporary.open('wb') as saved:
        temporary.chmod(0o600)
        saved.write(contents)
        saved.flush()
        os.fsync(saved.fileno())
    temporary.replace(backup)
    return backup


def write_and_verify_boot_bytes(device, contents):
    device.seek(0)
    remaining = memoryview(contents)
    while remaining:
        written = device.write(remaining[:1048576])
        if not written:
            raise OSError('Boot device stopped accepting writes.')
        remaining = remaining[written:]
    os.fsync(device.fileno())
    device.seek(0)
    if hashlib.sha256(device.read(len(contents))).digest() != hashlib.sha256(contents).digest():
        raise OSError('Boot image readback differs from the package.')


def replace_boot_image_with_rollback(device, payload, previous, backup):
    try:
        write_and_verify_boot_bytes(device, payload)
    except OSError as error:
        try:
            write_and_verify_boot_bytes(device, previous)
        except OSError:
            raise SystemExit(f'Boot write and restoration failed; recovery backup: {backup}') from error
        raise SystemExit(f'Boot write failed; previous image restored: {error}') from error


def back_up_and_replace_boot_image(image, target):
    payload = image.read_bytes()
    expected_digest = hashlib.sha256(payload).digest()
    with target.open('r+b', buffering=0) as device:
        capacity = int.from_bytes(fcntl.ioctl(device.fileno(), BLOCK_SIZE_IOCTL, bytes(8)), sys.byteorder)
        if len(payload) > capacity:
            raise SystemExit('Kernel boot image exceeds the selected partition.')
        current = device.read(capacity)
        if len(current) != capacity:
            raise SystemExit('Cannot read the complete boot slot for backup.')
        if hashlib.sha256(current[:len(payload)]).digest() == expected_digest:
            print('CosmOS boot image already matches.')
            return
        backup = save_boot_backup(current)
        replace_boot_image_with_rollback(device, payload, current, backup)
    print('CosmOS kernel installed. Reboot to use it.')


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Usage: install-boot.py KERNEL_RELEASE')
    if Path('/etc/cosmos/image-build').exists():
        print('Kernel installed in image root filesystem.')
        return
    release = sys.argv[1]
    if Path(release).name != release or release in ('.', '..'):
        raise SystemExit('Invalid kernel release.')
    target = require_linux_boot_slot()
    lock_path = Path('/run/lock/cosmos-kernel.lock')
    with lock_path.open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        install_kernel(release, target)


def install_kernel(release, target):
    with tempfile.TemporaryDirectory(prefix='cosmos-kernel-') as temporary:
        directory = Path(temporary)
        image = directory / 'boot.img'
        subprocess.run(
            [
                sys.executable, str(SUPPORT / 'build-boot.py'),
                '--kernel', f'/boot/vmlinuz-{release}',
                '--dtb', f'/boot/dtbs/{release}/mt6771-planet-cosmocom.dtb',
                '--initramfs', f'/boot/initrd.img-{release}', '--output', str(image),
            ],
            check=True,
        )
        back_up_and_replace_boot_image(image, target)


if __name__ == '__main__':
    main()
