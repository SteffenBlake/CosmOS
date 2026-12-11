#!/usr/bin/env python3
"""Format or write explicitly selected removable installation media on the host."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def run(*args):
    return subprocess.run(args, check=True)


def disk_and_descendants(device):
    yield device
    for child in device.get('children', []):
        yield from disk_and_descendants(child)


def node_allows_installation(node):
    """Allow unmounted nodes or media-directory mounts; reject active swap."""
    if node['fstype'] == 'swap':
        return False
    return all(
        not mount or mount.startswith(('/media/', '/run/media/', '/mnt/'))
        for mount in node.get('mountpoints', [])
    )


def disk_allows_installation(disk):
    return all(node_allows_installation(node) for node in disk_and_descendants(disk))


def eligible_removable_disks():
    result = subprocess.check_output(
        [
            'lsblk', '--json', '--bytes', '--paths', '--output',
            'PATH,TYPE,SIZE,MODEL,SERIAL,MAJ:MIN,TRAN,RM,RO,FSTYPE,MOUNTPOINTS',
        ],
        text=True,
    )
    choices = []
    for disk in json.loads(result)['blockdevices']:
        if disk['type'] != 'disk' or disk['ro']:
            continue
        if not (disk['rm'] or disk['tran'] == 'usb'):
            continue
        if disk_allows_installation(disk):
            choices.append(disk)
    return choices


def disk_sequence(target):
    path = Path('/sys/class/block') / Path(target).name / 'diskseq'
    if not path.is_file():
        raise SystemExit('Cannot determine card insertion identity; stopped.')
    return path.read_text().strip()


def resolve_disk(target):
    disk = next((item for item in eligible_removable_disks() if item['path'] == target), None)
    if disk is None:
        raise SystemExit('Drive is absent, read-only, or contains system mounts/swap.')
    return disk


def unmount_disk_filesystems(disk):
    current = resolve_disk(disk['path'])
    for node in reversed(list(disk_and_descendants(current))):
        if any(node.get('mountpoints', [])):
            run('umount', node['path'])


def require_formatting_tools():
    missing = [command for command in ('parted', 'partprobe', 'mkfs.fat') if shutil.which(command) is None]
    if missing:
        message = 'Missing formatting tools: ' + ', '.join(missing)
        message += '. Install parted and dosfstools before formatting.'
        raise SystemExit(message)


def format_card(disk):
    unmount_disk_filesystems(disk)
    target = disk['path']
    run('parted', '--script', target, 'mklabel', 'msdos', 'mkpart', 'primary', 'fat32', '1MiB', '100%')
    run('partprobe', target)
    if shutil.which('udevadm'):
        run('udevadm', 'settle')
    partition = target + ('p1' if target[-1].isdigit() else '1')
    if not Path(partition).is_block_device():
        raise SystemExit(f'Partition {partition} has not appeared; formatting stopped.')
    run('mkfs.fat', '-F', '32', '-n', 'COSMOS', partition)
    run('sync')
    print(f'Ready: {partition}, FAT32, label COSMOS.')


def image_size_bytes(image):
    if not image.is_file():
        raise SystemExit(f'Missing image: {image}. Run make build first.')
    return image.stat().st_size


def burn_card(disk, image):
    size = image_size_bytes(image)
    if size > int(disk['size']):
        raise SystemExit('The installation image is larger than the selected card.')
    unmount_disk_filesystems(disk)
    print(f"Writing {image} to {disk['path']}...", flush=True)
    with image.open('rb') as source, open(disk['path'], 'wb') as destination:
        shutil.copyfileobj(source, destination, length=8 * 1024 * 1024)
        destination.flush()
        os.fsync(destination.fileno())
    run('partprobe', disk['path'])
    run('sync')
    print('Installation card ready. Eject it before removing it.')


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['format', 'burn'])
    parser.add_argument('--device')
    parser.add_argument('--version', default='dev')
    parser.add_argument('--disk-sequence')
    return parser.parse_args()


def main():
    args = parse_arguments()
    if os.geteuid() != 0:
        raise SystemExit('Card operations require sudo. Use sudo make format-card or sudo make burn-card.')
    if not re.fullmatch(r'[A-Za-z0-9._-]+', args.version):
        raise SystemExit('Invalid VERSION.')
    if not args.device:
        raise SystemExit('Specify DEVICE=/dev/… for a card connected to the computer.')
    disk = resolve_disk(args.device)
    if args.disk_sequence and disk_sequence(args.device) != args.disk_sequence:
        raise SystemExit('Selected card reader changed; stopped before writing.')
    if args.action == 'format':
        require_formatting_tools()
        format_card(disk)
    else:
        burn_card(disk, Path(f'out/CosmOS-{args.version}-arm64.img'))


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit('\nCancelled.')
    except subprocess.CalledProcessError as error:
        raise SystemExit(f'Command failed; stopped: {error.cmd}')
