#!/usr/bin/env python3
"""Inspect the FAT32 installer and Linux payloads."""
import hashlib
import re
from pathlib import Path
import struct
import subprocess
import sys
from typing import NamedTuple

INSTALLER_DIRECTORY = '::/cosmo-customos-installer/'


class BootHeader(NamedTuple):
    kernel_bytes: int
    kernel_address: int
    ramdisk_bytes: int
    ramdisk_address: int
    second_stage_bytes: int
    second_stage_address: int
    tags_address: int
    page_bytes: int
    version: int
    os_version: int


class PayloadEntry(NamedTuple):
    sha256: str
    name: str


class PayloadSummary(NamedTuple):
    size_bytes: int
    header_bytes: bytes
    sha256: str


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def inspect_partition(image):
    with image.open('rb') as source:
        mbr = source.read(512)
    require(mbr[510:512] == b'\x55\xaa', 'Missing MBR signature')
    require(mbr[450] in (0x0b, 0x0c), 'First partition is not FAT32')
    start_sector, sectors = struct.unpack_from('<II', mbr, 454)
    offset = start_sector * 512
    require(start_sector >= 2048 and sectors > 0, 'Invalid partition bounds')
    require(offset + sectors * 512 <= image.stat().st_size, 'Partition extends past image')
    return offset


def inspect_fat32_volume(image, offset):
    with image.open('rb') as source:
        source.seek(offset)
        boot_sector = source.read(512)
    require(
        boot_sector[82:90] == b'FAT32   ' and boot_sector[510:512] == b'\x55\xaa',
        'Partition does not contain a FAT32 volume',
    )


def payload_command(mtools_image, name):
    return ['mtype', '-i', mtools_image, INSTALLER_DIRECTORY + name]


def read_installer_file(mtools_image, name):
    return subprocess.run(payload_command(mtools_image, name), check=True, capture_output=True).stdout


def verify_installer_files(mtools_image):
    for name in ('list_installers.sh', 'install.sh', 'filesystem.sh', 'e2fsck', 'resize2fs', 'busybox', 'device.conf'):
        require(bool(read_installer_file(mtools_image, name)), f'Missing installer file: {name}')


def read_installer_metadata(mtools_image):
    lines = read_installer_file(mtools_image, 'device.conf').decode().splitlines()
    return dict(line.split('=', 1) for line in lines)


def parse_payload_entry(line):
    fields = line.split()
    require(len(fields) == 2, 'Malformed payload checksum entry')
    sha256, name = fields
    require(re.fullmatch(r'[0-9a-f]{64}', sha256), f'Invalid SHA-256 for {name}')
    require('/' not in name and '..' not in name, 'Unsafe payload name')
    return PayloadEntry(sha256, name)


def read_payload_manifest(mtools_image):
    lines = read_installer_file(mtools_image, 'payloads.sha256').decode().splitlines()
    entries = [parse_payload_entry(line) for line in lines]
    require(bool(entries), 'No payload checksums')
    require(entries[0].name == 'cosmos-boot.img', 'Missing boot payload checksum')
    require(
        [entry.name for entry in entries[1:3]] == ['e2fsck', 'resize2fs'],
        'Missing bundled filesystem tool checksums',
    )
    parts = [entry.name for entry in entries[3:]]
    require(
        parts == [f'rootfs.part.{index:03d}' for index in range(len(parts))] and len(parts) > 0,
        'Rootfs parts are missing or not in consecutive order',
    )
    return entries


def inspect_boot_header(first_bytes, payload_size):
    require(first_bytes[:8] == b'ANDROID!', 'Not an Android boot image')
    header = BootHeader(*struct.unpack_from('<10I', first_bytes, 8))
    require(
        header.kernel_address == 0x40080000
        and header.ramdisk_address == 0x55000000
        and header.tags_address == 0x54000000,
        'Boot image load addresses differ from Cosmo LK requirements',
    )
    require(
        header.page_bytes == 2048 and header.version == 1,
        'Boot header must be v1 with 2048-byte pages',
    )
    require(
        header.ramdisk_bytes <= 16 * 1024 * 1024 and payload_size <= 32 * 1024 * 1024,
        'Boot payload exceeds LK limits',
    )


def iter_payload_blocks(mtools_image, name):
    with subprocess.Popen(payload_command(mtools_image, name), stdout=subprocess.PIPE) as process:
        while block := process.stdout.read(1024 * 1024):
            yield block
        require(process.wait() == 0, f'Cannot read {name}')


def summarize_payload_blocks(blocks):
    digest = hashlib.sha256()
    size_bytes = 0
    header_bytes = bytearray()
    for block in blocks:
        digest.update(block)
        size_bytes += len(block)
        if len(header_bytes) < 2048:
            header_bytes.extend(block[:2048 - len(header_bytes)])
    return PayloadSummary(size_bytes, bytes(header_bytes), digest.hexdigest())


def iter_blocks_updating_root_hash(blocks, root_hash):
    """Update the supplied combined-rootfs digest while forwarding the stream."""
    for block in blocks:
        root_hash.update(block)
        yield block


def inspect_payload(mtools_image, name, expected_hash, combined_root_hash):
    require('/' not in name and '..' not in name, 'Unsafe payload name')
    blocks = iter_payload_blocks(mtools_image, name)
    if combined_root_hash is not None:
        blocks = iter_blocks_updating_root_hash(blocks, combined_root_hash)
    summary = summarize_payload_blocks(blocks)
    require(summary.sha256 == expected_hash, f'Checksum mismatch: {name}')
    require(summary.size_bytes < 2**32, f'Payload exceeds FAT32 file limit: {name}')
    return summary


def inspect_payloads(mtools_image, config):
    root_hash = hashlib.sha256()
    root_size_bytes = 0
    for expected_hash, name in read_payload_manifest(mtools_image):
        is_root_part = name.startswith('rootfs.part.')
        combined_hash = root_hash if is_root_part else None
        summary = inspect_payload(mtools_image, name, expected_hash, combined_hash)
        if is_root_part:
            root_size_bytes += summary.size_bytes
        if name == 'cosmos-boot.img':
            inspect_boot_header(summary.header_bytes, summary.size_bytes)
        if name == 'rootfs.part.000':
            require(summary.header_bytes[1080:1082] == b'\x53\xef', 'Rootfs is not an ext4 filesystem')
    require(root_hash.hexdigest() == config['ROOTFS_SHA256'], 'Combined rootfs checksum mismatch')
    require(
        root_size_bytes == int(config['ROOTFS_MIB']) * 1048576,
        'Rootfs size does not match installer metadata',
    )
    return root_size_bytes


def inspect_image(image):
    offset = inspect_partition(image)
    inspect_fat32_volume(image, offset)
    mtools_image = f'{image}@@{offset}'
    verify_installer_files(mtools_image)
    config = read_installer_metadata(mtools_image)
    root_size_bytes = inspect_payloads(mtools_image, config)
    print(f'Validated FAT32 installer, boot header, payload hashes and {root_size_bytes // 1048576} MiB ext4 rootfs.')


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Pass the uncompressed SD-card .img path to validate its contents.')
    inspect_image(Path(sys.argv[1]))


if __name__ == '__main__':
    main()
